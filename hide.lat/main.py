import argparse
import base64
import json
import re
from pathlib import Path
ID = '[A-Za-z_][A-Za-z_0-9]*'
LSTR = '"(?:\\\\.|[^"\\\\])*"'

def find(pattern, text, label, flags=0):
    m = re.search(pattern, text, flags)
    if not m:
        raise ValueError('Missing ' + label)
    return m

def lua_bytes(s):
    s = s[1:-1]
    result = bytearray()
    i = 0
    escapes = {'a': 7, 'b': 8, 'f': 12, 'n': 10, 'r': 13, 't': 9, 'v': 11, '\\': 92, '"': 34, "'": 39}
    while i < len(s):
        if s[i] != '\\':
            result.extend(s[i].encode('utf-8'))
            i += 1
            continue
        i += 1
        if i >= len(s):
            raise ValueError('Bad Lua string')
        if s[i].isdigit():
            m = re.match('\\d{1,3}', s[i:])
            value = int(m.group())
            if value > 255:
                raise ValueError('Invalid Lua byte escape')
            result.append(value)
            i += len(m.group())
        elif s[i] == 'x':
            result.append(int(s[i + 1:i + 3], 16))
            i += 3
        else:
            result.append(escapes.get(s[i], ord(s[i])))
            i += 1
    return bytes(result)

def unmask_strings(text):
    name = find('local function\\s+(' + ID + ')\\([^\\n]+\\)\\s*\\nlocal\\s+' + ID + '=""\\s*\\nlocal\\s+' + ID + '=#', text, 'string decoder').group(1)
    pattern = re.compile('\\b' + re.escape(name) + '\\((' + LSTR + '),\\s*(' + LSTR + ')\\)')
    strings = []
    for m in pattern.finditer(text):
        data, key = (lua_bytes(m.group(1)), lua_bytes(m.group(2)))
        if key:
            strings.append(bytes(((x - key[i % len(key)]) % 256 for i, x in enumerate(data))))
    return strings

def parameters(src):
    vals = re.findall('local\\s+(' + ID + ')="([A-Za-z0-9+/=]+)"', src)
    alphabets = [v for _, v in vals if len(v) == 64 and len(set(v)) == 64]
    payloads = [v for _, v in vals if len(v) > 100 and len(set(v)) > 40]
    if not alphabets or not payloads:
        raise ValueError('Missing payload')
    alphabet = alphabets[0]
    enc = max(payloads, key=len)
    raw = base64.b64decode(enc.translate(str.maketrans(alphabet, 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/')), validate=True)
    size = int(find('if\\s+#' + ID + '~=(\\d+).*?VM integrity check failed', src, 'payload size').group(1))
    if len(raw) != size:
        raise ValueError('Invalid payload size')
    start = find('local\\s+(' + ID + ')=\\((\\d+)\\)\\+(' + ID + ')\\s*\\nlocal\\s+(' + ID + ')=(\\d+)\\s*\\nlocal\\s+' + ID + '=0\\s*\\nreturn function', src, 'cipher setup')
    state, seed, env, feedback = (start.group(1), int(start.group(2)), start.group(3), int(start.group(5)))
    expr = find('local\\s+' + re.escape(env) + '=([^\\n]+)', src, 'environment key').group(1)
    number = int(find('\\("(\\d+)"\\)\\*(\\d+)', expr, 'numeric environment term').group(1)) * int(find('\\("(\\d+)"\\)\\*(\\d+)', expr, 'numeric environment term').group(2))
    sm = find('\\("#"((?:,0)*)\\)\\*(\\d+)', expr, 'argument-count term')
    number += sm.group(1).count(',0') * int(sm.group(2))
    cm = find('\\((\\d+),(\\d+)\\)=="([^\\"]*)" and (\\d+) or (\\d+)', expr, 'character check')
    number += int(cm.group(4) if bytes([int(cm.group(1)), int(cm.group(2))]).decode('latin1') == cm.group(3) else cm.group(5))
    bm = find('\\("([^"\\\\])"\\)(?!\\*)', expr, 'byte check')
    number += ord(bm.group(1))
    clean = expr
    bare = []
    for tok in re.findall(ID, clean):
        if tok not in ('and', 'or') and re.search('(?<![\\w])' + re.escape(tok) + '(?![\\w(])', clean):
            bare.append(tok)
    options = []
    for tok in bare:
        mm = re.search('local\\s+' + re.escape(tok) + '=(\\d+)\\s*\\nif .*?\\breturn\\s+(\\d+)\\s+end\\s+return\\s+(\\d+)', src, re.S)
        if mm:
            options = [int(x) for x in mm.groups()]
            break
    if not options:
        raise ValueError('Missing key')
    lm = find(re.escape(state) + '=\\(' + re.escape(state) + '\\*(\\d+)\\+(\\d+)\\)%4294967296', src, 'cipher LCG')
    fm = find(re.escape(start.group(4)) + '=\\(' + re.escape(start.group(4)) + '\\*(\\d+)\\+' + ID + '\\+1\\)%251', src, 'cipher feedback')
    stride = int(find('\\((' + ID + ')-1\\)\\*(\\d+)\\)%256', src, 'cipher stride').group(2))
    check = find('if\\s+' + ID + '~=(\\d+)\\s+or\\s+' + ID + '~=(\\d+)\\s+then[^\\n]*VM integrity check failed', src, 'checksums')
    checks = tuple(map(int, check.groups()))
    for debug in set(options):
        envkey = number + debug
        stateval = seed + envkey & 4294967295
        f = feedback
        dec = bytearray()
        a = 1
        b = 0
        for i, c in enumerate(raw):
            stateval = stateval * int(lm.group(1)) + int(lm.group(2)) & 4294967295
            x = (c - (stateval // 65536 + f + i * stride) % 256) % 256
            f = (f * int(fm.group(1)) + c + 1) % 251
            dec.append(x)
            a = (a * 257 + x + 1) % 4294967291
            b = (b * 65599 + x + 1) % 4294967279
        if (a, b) == checks:
            break
    else:
        raise ValueError('Invalid checksum')
    salt = int(find(re.escape(env) + '\\+(\\d+)\\+' + ID + '\\)%65536', src, 'constant salt').group(1))
    listing = find('\\{(' + ID + ')\\(\\),(' + ID + ')\\(\\),(' + ID + ')\\(\\),(' + ID + ')\\(\\)\\}\\s*\\nfor\\s+' + ID + '=1,4\\s+do', src, 'instruction layout')
    readers = listing.groups()
    unique = list(dict.fromkeys(readers))
    if len(unique) != 2 or readers.count(unique[0]) != 2 or readers.count(unique[1]) != 2:
        raise ValueError('Invalid instruction layout')
    widths = {}
    for name in unique:
        body = find('local function\\s+' + re.escape(name) + '\\(\\)\\s*\\n(.*?)\\nend', src, 'integer reader', re.S).group(1)
        widths[name] = 4 if '16777216' in body else 2 if '*256' in body else 0
        if not widths[name]:
            raise ValueError('Invalid reader')
    masksec = find('local\\s+(' + ID + ')=\\(' + ID + '\\[8\\]\\+' + ID + '\\*65599\\)%4294967296(.*?)local\\s+' + ID + '=' + ID + '\\[', src, 'instruction mask', re.S).group(2)
    fields = re.findall('local\\s+(' + ID + ')=\\(' + ID + '\\[(\\d+)\\]-' + ID + '\\)%(65536|4294967296)', masksec)
    if len(fields) != 4:
        raise ValueError('Invalid instruction mask')
    return (bytes(dec), envkey, salt, [widths[n] for n in readers], [(int(i) - 1, int(mod)) for _, i, mod in fields])

class Reader:

    def __init__(self, data):
        self.data = data
        self.pos = 0

    def take(self, n):
        if n < 0 or self.pos + n > len(self.data):
            raise ValueError('Truncated payload')
        x = self.data[self.pos:self.pos + n]
        self.pos += n
        return x

    def u8(self):
        return self.take(1)[0]

    def u16(self):
        return int.from_bytes(self.take(2), 'little')

    def u32(self):
        return int.from_bytes(self.take(4), 'little')

    def string(self):
        return self.take(self.u32())

def decode(src):
    data, key, salt, widths, fields = parameters(src)
    r = Reader(data)
    opmap = {r.u16(): r.u16() for _ in range(r.u16())}

    def proto(path, depth=0):
        if depth > 200:
            raise ValueError('Too many nested functions')
        argc = r.u8()
        vararg = r.u8()
        seed = r.u32()
        h = seed % 65536
        const = [(r.u16(), r.string()) for _ in range(r.u16())]
        n = r.u32()
        if n > (len(data) - r.pos) // 12:
            raise ValueError('Invalid instruction count')
        ins = []
        for _ in range(n):
            row = [int.from_bytes(r.take(w), 'little') for w in widths]
            ins.append(row)
            for i, x in enumerate(row, 1):
                h = (h * 131 + x % 65536 + i) % 65536
        children = [proto(path + '.' + str(i), depth + 1) for i in range(r.u16())]
        up = [(r.u8(), r.u16()) for _ in range(r.u16())]
        ck = (key + salt + h) % 65536
        constants = []
        for ident, encrypted in const:
            s = (ck + ident * 251 + 1) % 65536
            value = bytearray()
            for i, c in enumerate(encrypted, 1):
                s = (s * 40503 + 12345) % 65536
                value.append((c - s // 256 % 256 - i * (ck % 256)) % 256)
            if len(value) < 5 or int.from_bytes(value[1:5], 'little') != len(value) - 5 or value[0] > 4:
                raise ValueError('Invalid constant')
            constants.append({'type': value[0], 'value': bytes(value[5:]).decode('utf-8', 'backslashreplace')})
        code = []
        for pc, row in enumerate(ins, 1):
            s = seed + pc * 65599 & 4294967295
            vals = []
            for idx, mod in fields:
                s = s * 1664525 + 1013904223 & 4294967295
                vals.append((row[idx] - s) % mod)
            op = opmap.get(vals[0])
            code.append({'pc': pc, 'opcode': op, 'encoded_opcode': vals[0], 'A': vals[1], 'B': vals[2], 'C': vals[3]})
        return {'function': path, 'arguments': argc, 'vararg': bool(vararg), 'constants': constants, 'upvalues': up, 'instructions': code, 'children': children}
    result = proto('0')
    if r.pos != len(data):
        raise ValueError('Invalid payload')
    start = find('\\*65599\\)%4294967296', src, 'dispatch loop').start()
    dispatch = src[start:]
    matcher = re.search('\\bif\\s+(' + ID + ')==(\\d+)\\s+then', dispatch)
    handlers = {}
    if matcher:
        variable = matcher.group(1)
        branches = list(re.finditer('\\b(?:if|elseif)\\s+' + re.escape(variable) + '==(\\d+)\\s+then', dispatch[matcher.start():]))
        body = dispatch[matcher.start():]
        for i, branch in enumerate(branches):
            if i + 1 < len(branches):
                handlers[branch.group(1)] = body[branch.end():branches[i + 1].start()].strip()
    return {'made_by': 'MrHavoc', 'format': 'hide.lat VM disassembly', 'environment_key': key, 'opcode_map': opmap, 'opcode_handlers_lua': handlers, 'root': result, 'wrapper_strings': [s.decode('utf-8', 'backslashreplace') for s in unmask_strings(src)]}

def main():
    p = argparse.ArgumentParser(description='VM deobfuscator made by MrHavoc')
    p.add_argument('input')
    p.add_argument('output')
    args = p.parse_args()
    source = Path(args.input).read_text(encoding='utf-8')
    result = decode(source)
    Path(args.output).write_text(json.dumps(result, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
if __name__ == '__main__':
    main()
