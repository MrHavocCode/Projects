import argparse, asyncio, json, os, queue, re, secrets, subprocess, sys, tempfile, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFFILE = HERE / "config.json"


def loadconf():
    d = {"project": "", "proxy": "", "key": "KEYLESS",
         "executor": "Delta", "timeout": 600}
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


def lstr(s):
    out = []
    for ch in s:
        b = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif 32 <= b < 127:
            out.append(ch)
        else:
            out.append("\\%03d" % b)
    return '"' + "".join(out) + '"'


# jnkie loaders pull SCRIPT_KEY outta getgenv, so we plant it before the run
# hwid/executor get spoofed too so the loader doesnt trip on those checks
def prelude(c):
    k = lstr(c.get("key") or "KEYLESS")
    e = lstr(c.get("executor") or "Delta")
    h = lstr(c.get("hwid") or "")
    return (
        "local __k, __e, __h = %s, %s, %s\n"
        "local function __w(k, v) for _, t in { env, G, genv, shared } do rawset(t, k, v) end end\n"
        "__w('SCRIPT_KEY', __k) __w('key', __k)\n"
        "__w('gethwid', function() return __h end)\n"
        "__w('getexecutorname', function() return __e end)\n"
        "__w('identifyexecutor', function() return __e, __e end)\n"
        "__w('getexecutor', function() return __e end)\n" % (k, e, h))


def mitm_loop(harness_text, timeout, deobf):
    # same pipe as the luarmor grabber, envlog forwards every http call live
    sys.path.insert(0, str(deobf))
    import harness as H
    from Luau_Tools.services import luarmor_mitm as M

    with tempfile.TemporaryDirectory(prefix="jgrab_") as td0:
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
                resp = M._forward(p["url"], p["method"], p["body"], p["headers"],
                                  min(120, max(15, timeout // 6)))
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

    # windows luau prints \r\n, the chunk regexes want plain \n
    text = out.decode("utf-8", "replace").replace("\r\n", "\n")
    m = re.search(r"\x00ENVLOG-BEGIN\n(.*?)\x00ENVLOG-END", text, re.S)
    body = m.group(1) if m else text[-8000:]
    chunks = []
    if m:
        chunks, _ = H.take_chunks(body)
    return chunks, reqs, body[-4000:], timed_out


def fetch_delivery(link, key, c):
    # jnkie service does the api call, comes back with loader + extras
    findproj(c)
    from Luau_Tools.services import jnkie
    return asyncio.run(jnkie.fetch(link, key))


def sandbox_run(source, tag, c, deobf, outdir):
    # runs the delivered loader in the fake roblox env so jnkie's cdn pulls
    # actually happen and loadstring dumps whatever the real payload is
    sys.path.insert(0, str(deobf))
    import harness as H
    vm = {
        "executor": c.get("executor") or "Delta",
        "mitm": True, "notrace": True, "mitm_timeout": 180,
        "time_budget": max(30, min(int(c.get("timeout") or 600), 900) - 30),
        "max_stmts": 200000000, "max_block": 50000000,
        "heartbeat": 30, "spin": True, "chunk_min": 256,
        "prelude": prelude(c),
    }
    luau = H.find_luau()
    if not luau:
        return [], [], "no luau"
    ht = H.build_harness(source, vm)
    chunks, reqs, tail, to = mitm_loop(ht, int(c.get("timeout") or 600), deobf)
    saved = []
    if chunks:
        cd = outdir / "chunks"
        cd.mkdir(exist_ok=True)
        for i, (k, s) in enumerate(chunks):
            f = cd / ("%s_%02d.lua" % (tag, i))
            f.write_text(s, encoding="latin-1")
            saved.append(f)
    (outdir / ("%s.mitm.log" % tag)).write_text(tail, encoding="utf-8")
    return saved, reqs, to


def main():
    ap = argparse.ArgumentParser(prog="grab", description="jnkie source grabber")
    ap.add_argument("target", help="jnkie script link or the 64 char id")
    ap.add_argument("--key")
    ap.add_argument("--proxy")
    ap.add_argument("--out")
    ap.add_argument("--timeout", type=int)
    ap.add_argument("--executor")
    ap.add_argument("--hwid")
    ap.add_argument("--no-sandbox", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    c = loadconf()
    if a.executor:
        c["executor"] = a.executor
    if a.timeout:
        c["timeout"] = a.timeout
    if a.key:
        c["key"] = a.key
    if a.hwid:
        c["hwid"] = a.hwid
    elif not c.get("hwid"):
        c["hwid"] = secrets.token_hex(20)
    setproxy(a.proxy or c.get("proxy"))
    try:
        if not a.target:
            sys.exit("need a jnkie link or script id")
        _, deobf = findproj(c)
        outdir = Path(a.out or HERE / "output")
        outdir.mkdir(parents=True, exist_ok=True)
        res = fetch_delivery(a.target.strip(), c.get("key") or "KEYLESS", c)
        sid = res.script_id
        stuff = [("%s.lua" % sid[:12], res.code)] + list(res.extras)
        made = []
        for name, content in stuff:
            f = outdir / name
            f.write_text(content, encoding="utf-8")
            made.append(f)
        if a.verbose:
            print("delivery ->", sid, len(stuff), "file(s)", file=sys.stderr)
        if not a.no_sandbox:
            got, reqs, to = sandbox_run(res.code, sid[:12], c, deobf, outdir)
            if a.verbose:
                print("sandbox chunks:", len(got), "requests:", len(reqs), "timeout:", to, file=sys.stderr)
            made.extend(got)
        (outdir / "last_run.json").write_text(json.dumps(
            {"script_id": sid, "files": [str(f) for f in made]}, indent=2))
        return 0
    except KeyboardInterrupt:
        return 130
    except Exception as e:
        sys.stderr.write("error: %s\n" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
