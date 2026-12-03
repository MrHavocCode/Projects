import json
import re
from pathlib import Path

SIGS = [
    ("host_or_name", re.compile(r"luarmor\.net|Luarmor", re.I)),
    ("luraph_runtime1_call", re.compile(r"\bluraph_runtime1\s*\(")),
    ("tutorial_state_fingerprint", re.compile(r"GetTutorialState\(\s*\"nil\s+nil\s+")),
    ("table_keyed_env_marker", re.compile(r"getfenv\(\)\s*\[\s*tbl\w+\s*\]\s*=")),
    ("error_log_writefile", re.compile(r"writefile\(\s*\"luarmor-error-log\.txt\"")),
    ("auth_host_literal", re.compile(r"[a-z]{1,3}\d-roblox-auth\.luarmor\.net")),
    ("bootstrap_gate", re.compile(r"ce_like_loadstring_fn")),
    ("kick_prefix", re.compile(r"Kick\(\s*\"\[Luarmor\]")),
]

DECL = re.compile(r"^\s*local ((?:[A-Za-z_]\w*,\s*){8,}[A-Za-z_]\w*)\s*$", re.M)
A = re.compile(r"luraph_runtime1\s*\(")
B = re.compile(r"\bv84\s*\[\s*(\d+)\s*\]")
GG = re.compile(r"getgenv\(\)\s*\.\s*(\w+)")
HOOK = re.compile(
    r"https?://[^\s\"']+(?:workers\.dev|discord(?:app)?\.com/api/webhooks|webhook\.site)[^\s\"']*"
)
KICK = re.compile(r"Kick\(\s*\"([^\"]{8,120})\"")
ROUTE = re.compile(r"/auth/(init|start|heartbeat)")


def ln(s, pos):
    return s.count("\n", 0, pos) + 1


def check(s):
    hits = [name for name, rx in SIGS if rx.search(s)]
    n = len(hits)
    if n >= 4:
        score = 1.0
    elif n >= 2:
        score = 0.9
    elif n == 1:
        score = 0.5
    else:
        score = 0.0
    return hits, score


def find_start(s):
    a = A.search(s)
    if not a:
        return None
    last = None
    for m in DECL.finditer(s):
        if m.start() >= a.start():
            break
        last = m
    if last:
        return last.start()
    g = GG.search(s, a.end())
    return g.start() if g else None


def scan(path):
    path = Path(path)
    s = path.read_text(encoding="utf-8", errors="replace")
    hits, score = check(s)
    r = {
        "file": str(path),
        "bytes": len(s.encode("utf-8", errors="replace")),
        "lines": s.count("\n") + 1,
        "luarmor_client": score >= 0.9,
        "confidence": score,
        "signature_hits": hits,
    }
    if score < 0.9:
        return r

    start = find_start(s)
    r["payload_start_line"] = ln(s, start) if start is not None else None
    r["loader_lines"] = (r["payload_start_line"] or 1) - 1

    a = A.search(s)
    st = {"present": a is not None, "line": ln(s, a.start()) if a else None}
    if a:
        st["constants_blob"] = bool(
            re.search(r"buffer\.fromstring\(\s*[\"']", s[a.start():a.start() + 20000])
        )
        chunk = s[max(0, a.start() - 2000):a.start() + 400]
        st["seed_table_present"] = bool(re.search(r"\[\d+\]\s*=\s*\d+", chunk))
    r["embedded_vm_stage"] = st

    idx = sorted({int(m.group(1)) for m in B.finditer(s)})
    r["opaque_constant_sites"] = {"count": len(idx), "indexes": idx[:60]}
    r["getgenv_globals"] = sorted({m.group(1) for m in GG.finditer(s)})
    r["auth_routes"] = sorted({m.group(0) for m in ROUTE.finditer(s)})

    bad = []
    for m in HOOK.finditer(s):
        url = m.group(0)
        h = re.match(r"https?://[^/]+", url)
        bad.append({
            "kind": "webhook_url",
            "host": h.group(0) if h else url,
            "path_len": len(url),
        })
    for m in KICK.finditer(s):
        bad.append({"kind": "kick_message", "value": m.group(1)[:100]})
    r["iocs"] = bad

    if a:
        r["stage_map"] = {
            "loader_fingerprint_auth": [1, ln(s, a.start())],
            "payload": [
                ln(s, start) if start else ln(s, a.end()),
                r["lines"],
            ],
        }
    else:
        r["stage_map"] = {}
    return r


def split(path, out, r):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    n = r.get("payload_start_line")
    if n:
        rows = text.splitlines(keepends=True)
        (out / "loader.lua").write_text("".join(rows[:n - 1]), encoding="utf-8")
        (out / "payload.lua").write_text("".join(rows[n - 1:]), encoding="utf-8")
        (out / "opaque.json").write_text(
            json.dumps(r.get("opaque_constant_sites", {}), indent=2), encoding="utf-8"
        )
    return out


def show(r):
    o = []
    v = "LUARMOR CLIENT" if r["luarmor_client"] else "not luarmor"
    o.append("verdict: %s (confidence %.2f)" % (v, r["confidence"]))
    o.append("file:    %s  (%d bytes, %d lines)" % (r["file"], r["bytes"], r["lines"]))
    o.append("signs:   %s" % (", ".join(r["signature_hits"]) or "-"))
    if not r["luarmor_client"]:
        return "\n".join(o)

    n = r.get("payload_start_line")
    o.append("split:   loader 1..%s, payload %s..%s" % ((n or 1) - 1, n, r["lines"]))
    st = r.get("embedded_vm_stage", {})
    o.append("vm:      embedded Luraph stage @ line %s (blob=%s, seeds=%s)"
             % (st.get("line"), st.get("constants_blob"), st.get("seed_table_present")))
    c = r.get("opaque_constant_sites", {})
    o.append("opaque:  %s session-bound v84[...] sites (first: %s)"
             % (c.get("count"), c.get("indexes", [])[:10]))
    o.append("globals: %s" % (", ".join(r.get("getgenv_globals", [])) or "-"))
    o.append("auth:    %s" % (", ".join(r.get("auth_routes", [])) or "-"))
    for i in r.get("iocs", []):
        if i["kind"] == "webhook_url":
            o.append("ioc:     webhook -> %s/... (len %d)" % (i["host"], i["path_len"]))
        else:
            o.append("ioc:     kick msg: %s" % i["value"])
    return "\n".join(o)
