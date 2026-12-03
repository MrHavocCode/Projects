import argparse, asyncio, json, os, queue, re, secrets, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFFILE = HERE / "config.json"


def loadconf():
    d = {"project": "", "proxy": "", "key": "", "executor": "Delta", "timeout": 900}
    if CONFFILE.exists():
        try:
            d.update(json.loads(CONFFILE.read_text(encoding="utf-8")))
        except Exception:
            pass
    d["project"] = os.environ.get("LUAU_TOOLS_PROJECT") or d.get("project") or ""
    return d


def setproxy(p):
    p = (p or "").strip()
    if not p:
        return
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        os.environ[k] = p
    try:
        import aiohttp
        _init = aiohttp.ClientSession.__init__
        def patched(self, *a, **kw):
            kw.setdefault("trust_env", True)
            _init(self, *a, **kw)
        aiohttp.ClientSession.__init__ = patched
    except Exception:
        pass


def findproj(c):
    # project path comes from config.json "project" or LUAU_TOOLS_PROJECT
    p = c.get("project")
    if not p:
        sys.exit("set \"project\" in config.json to your Luau_Tools folder")
    r = Path(p)
    if not (r / "Luau_Tools" / "services").is_dir():
        sys.exit("project path is wrong, no Luau_Tools/services in " + str(r))
    if str(r) not in sys.path:
        sys.path.insert(0, str(r))
    return r, r / "Luau_Tools" / "Deobfuscators" / "EnvLogger" / "deobf"


# the mitm loop, pretty much luarmor_mitm._run_mitm but hands chunks back too
# windows luau prints \r\n which breaks the \n chunk parsing so normalize first
def mitm_loop(harness_text, timeout, deobf):
    sys.path.insert(0, str(deobf))
    import harness as H
    from Luau_Tools.services import luarmor_mitm as M

    with tempfile.TemporaryDirectory(prefix="lgrab_") as td0:
        td = Path(td0)
        hp = td / "harness.luau"
        hp.write_text(harness_text, encoding="latin-1")
        proc = subprocess.Popen([H.find_luau(), "--codegen", str(hp)], cwd=str(td),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        qu = queue.Queue()
        def reader():
            try:
                while True:
                    b = proc.stdout.read1(65536)
                    if not b:
                        break
                    qu.put(b)
            except Exception:
                pass
            qu.put(None)
        threading.Thread(target=reader, daemon=True).start()
        out = bytearray()
        pending, sent, buf = {}, set(), b""
        deadline = time.time() + timeout
        timed_out = False
        reqs = []

        def flush():
            for n, p in list(pending.items()):
                if n in sent:
                    continue
                resp = M._forward(p["url"], p["method"], p["body"], p["headers"], 120)
                src = M.build_response_module(resp["body"], resp["code"], resp["headers"])
                tmp = td / ("resp_%d.luau.tmp" % n)
                tmp.write_text(src, encoding="latin-1")
                os.replace(tmp, td / ("resp_%d.luau" % n))
                sent.add(n)
                reqs.append({"n": n, "url": p["url"], "method": p["method"],
                             "code": resp["code"], "bytes": len(resp["body"])})

        try:
            while True:
                if time.time() > deadline:
                    timed_out = True
                    proc.kill()
                    break
                try:
                    b = qu.get(timeout=0.25)
                except queue.Empty:
                    continue
                if b is None:
                    break
                out += b
                buf += b
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    line = line.rstrip(b"\r")
                    if not line.startswith(b"\x00"):
                        if line.count(b"P") > 4000:
                            flush()
                        continue
                    M._parse_mitm_line(line, pending)
        finally:
            try:
                proc.wait(timeout=10)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        try:
            while True:
                b = qu.get_nowait()
                if b is None:
                    break
                out += b
        except queue.Empty:
            pass

    text = out.decode("utf-8", "replace").replace("\r\n", "\n")
    m = re.search(r"\x00ENVLOG-BEGIN\n(.*?)\x00ENVLOG-END", text, re.S)
    body = m.group(1) if m else ""
    chunks, payload = [], None
    if body:
        chunks, _ = H.take_chunks(body)
        nb = [(k, s) for k, s in chunks if M._BOOT_MARKER not in s]
        if nb:
            payload = nb[-1][1]
        elif chunks:
            payload = chunks[-1][1]
    return payload, chunks, reqs, timed_out


def decode_url(url, key, c, deobf, outdir):
    # the project does the whole live session, we just take what it spits out
    from Luau_Tools.services import luarmor_mitm as M
    r = asyncio.run(M.decode(url, key, timeout=int(c.get("timeout") or 900),
                             hwid=c.get("hwid") or None,
                             executor=c.get("executor") or "Delta"))
    sid = r.script_id or "unknown"
    if r.chunks:
        cd = outdir / "chunks"
        cd.mkdir(exist_ok=True)
        for i, (k, s) in enumerate(r.chunks):
            (cd / ("%s_%02d.lua" % (sid, i))).write_text(s, encoding="latin-1")
    (outdir / ("%s.requests.json" % sid)).write_text(json.dumps({
        "loader_url": r.loader_url, "requests": r.requests,
        "chunks": len(r.chunks or []), "vm_steps": r.vm_steps,
        "elapsed": r.elapsed, "error": r.error}, indent=2))
    if not r.payload:
        raise RuntimeError(r.error or "decode died before the payload showed up")
    f = outdir / ("luarmor_%s.decoded.lua" % sid)
    f.write_text(r.payload, encoding="latin-1")
    return f, sid, r.error


def decode_stub(path, key, c, deobf, outdir):
    # same decode but stub is already a file so skip the url fetch
    import harness as H
    from Luau_Tools.services import luarmor_mitm as M
    stub = Path(path).read_text(encoding="latin-1")
    if "_bsdata0" not in stub:
        raise RuntimeError("that file aint a luarmor v4 stub")
    boot, patched = None, None
    m = M._BOOT_URL_RE.search(stub)
    if m:
        try:
            rq = urllib.request.Request(m.group(0), headers={"User-Agent": "Roblox/WinInet"})
            with urllib.request.urlopen(rq, timeout=30) as resp:
                body = resp.read().decode("latin-1")
                if resp.status == 200 and len(body) > 2000:
                    boot = body
        except Exception:
            boot = None
    chunks = {}
    if boot:
        patched, _ = M._vmc_patch(boot)
        chunks = {H.chunk_key(boot): patched}
    vm = {
        "executor": c.get("executor") or "Delta",
        "mitm": True, "notrace": True, "mitm_timeout": 240,
        "time_budget": max(60, min(int(c.get("timeout") or 900), 1500) - 30),
        "max_stmts": 500000000, "max_block": 100000000,
        "heartbeat": 30, "spin": True,
        "prelude": M._decode_prelude(key, c.get("hwid") or M._FAKE_HWID,
                                     c.get("executor") or "Delta"),
    }
    if boot:
        vm["boot_path"] = True
        vm["boot_file"] = patched
    luau = H.find_luau()
    if not luau:
        raise RuntimeError("luau.exe missing")
    ht = H.build_harness(stub, vm, chunks)
    payload, allc, reqs, to = mitm_loop(ht, int(c.get("timeout") or 900), deobf)
    stem = Path(path).stem
    (outdir / (stem + ".requests.json")).write_text(json.dumps(
        {"requests": reqs, "chunks": len(allc), "timed_out": to}, indent=2))
    for i, (k, s) in enumerate(allc):
        (outdir / ("%s.chunk%02d.lua" % (stem, i))).write_text(s, encoding="latin-1")
    if not payload:
        raise RuntimeError("no payload chunk captured" + (" (timeout)" if to else ""))
    f = outdir / (stem + ".decoded.lua")
    f.write_text(payload, encoding="latin-1")
    return f, stem, None


def probe_cmd(target, as_json, split):
    sys.path.insert(0, str(HERE))
    from luarmor_crack import probe as P
    r = P.analyze(str(target))
    if as_json:
        print(json.dumps(r, indent=2))
    else:
        print(P.format_report(r))
        if split and r.get("luarmor_client"):
            P.split_payload(str(target), split, r)
            print("split -> %s" % split)
    return 0 if r.get("luarmor_client") else 2


def main():
    ap = argparse.ArgumentParser(prog="grab", description="luarmor source grabber")
    ap.add_argument("target", nargs="?")
    ap.add_argument("--key")
    ap.add_argument("--proxy")
    ap.add_argument("--out")
    ap.add_argument("--timeout", type=int)
    ap.add_argument("--executor")
    ap.add_argument("--hwid")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--split", metavar="DIR")
    a = ap.parse_args()
    c = loadconf()
    if a.executor:
        c["executor"] = a.executor
    if a.hwid:
        c["hwid"] = a.hwid
    if a.timeout:
        c["timeout"] = a.timeout
    if not c.get("hwid"):
        c["hwid"] = secrets.token_hex(24)
    setproxy(a.proxy or c.get("proxy"))
    try:
        if a.probe:
            if not a.target:
                sys.exit("probe needs a file")
            return probe_cmd(a.target, a.json, a.split)
        if not a.target:
            sys.exit("give me a loader url, script id, or a saved stub .lua")
        _, deobf = findproj(c)
        outdir = Path(a.out or HERE / "output")
        outdir.mkdir(parents=True, exist_ok=True)
        key = a.key or c.get("key") or ""
        t = a.target.strip()
        if Path(t).is_file():
            pf, sid, err = decode_stub(t, key, c, deobf, outdir)
        else:
            pf, sid, err = decode_url(t, key, c, deobf, outdir)
        if a.verbose:
            print("payload ->", pf, file=sys.stderr)
        (outdir / "last_run.json").write_text(json.dumps(
            {"script_id": sid, "error": err, "files": [str(pf)]}, indent=2))
        return 0
    except KeyboardInterrupt:
        return 130
    except Exception as e:
        sys.stderr.write("error: %s\n" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
