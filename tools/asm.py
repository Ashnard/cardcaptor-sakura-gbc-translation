"""Tiny two-pass SM83 (Game Boy) assembler: only what this patch needs."""
import re

R8 = ['b', 'c', 'd', 'e', 'h', 'l', '[hl]', 'a']
R16 = ['bc', 'de', 'hl', 'sp']
RS = ['bc', 'de', 'hl', 'af']
CC = ['nz', 'z', 'nc', 'c']
ALU = ['add', 'adc', 'sub', 'sbc', 'and', 'xor', 'or', 'cp']
CB = ['rlc', 'rrc', 'rl', 'rr', 'sla', 'sra', 'swap', 'srl']
FIXED = {'nop': 0, 'ret': 0xC9, 'reti': 0xD9, 'di': 0xF3, 'ei': 0xFB, 'cpl': 0x2F, 'scf': 0x37,
         'ccf': 0x3F, 'halt': 0x76, 'rlca': 7, 'rrca': 15, 'rla': 23, 'rra': 31}
IND = {'[bc]': 0, '[de]': 1, '[hl+]': 2, '[hl-]': 3}


def assemble(src, org, symbols=None):
    """Return (bytes, labels). Numbers: $hex or decimal; label+N allowed."""
    labels = dict(symbols or {})
    lines = []
    for raw in src.splitlines():
        t = raw.split(';')[0].strip()
        while True:
            m = re.match(r'([A-Za-z_.][\w.]*):\s*(.*)', t)
            if not m:
                break
            lines.append((':', m.group(1)))
            t = m.group(2)
        if t:
            lines.append(('op', t))

    def val(e, final):
        total = 0
        for sign, tok in re.findall(r'([+-]?)\s*([$\w.]+)', e):
            if tok[0] == '$':
                v = int(tok[1:], 16)
            elif tok.isdigit():
                v = int(tok)
            elif tok in labels:
                v = labels[tok]
            elif final:
                raise ValueError('unknown symbol ' + tok)
            else:
                v = 0
            total += -v if sign == '-' else v
        return total

    def enc(t, pc, final):
        op, _, rest = t.partition(' ')
        a = [x.strip() for x in rest.split(',')] if rest else []
        n = lambda e: val(e, final) & 0xFF
        w = lambda e: [val(e, final) & 0xFF, val(e, final) >> 8 & 0xFF]
        if op == 'db':
            return [n(x) for x in a]
        if op == 'dw':
            return sum((w(x) for x in a), [])
        if op in FIXED and not a:
            return [FIXED[op]]
        if op in ('jp', 'call', 'jr', 'ret'):
            cond = CC.index(a[0]) if a and a[0] in CC and (len(a) > 1 or op == 'ret') else None
            if op == 'ret':
                return [0xC0 | cond << 3]
            if a[-1] == 'hl':
                return [0xE9]
            if op == 'jr':
                d = val(a[-1], final) - (pc + 2)
                if final and not -128 <= d <= 127:
                    raise ValueError('jr out of range: ' + t)
                return [0x18 if cond is None else 0x20 | cond << 3, d & 0xFF]
            base = {'jp': (0xC3, 0xC2), 'call': (0xCD, 0xC4)}[op]
            return [base[0] if cond is None else base[1] | cond << 3] + w(a[-1])
        if op in ('push', 'pop'):
            return [(0xC5 if op == 'push' else 0xC1) | RS.index(a[0]) << 4]
        if op in ('inc', 'dec'):
            if a[0] in R8:
                return [(4 if op == 'inc' else 5) | R8.index(a[0]) << 3]
            return [(3 if op == 'inc' else 11) | R16.index(a[0]) << 4]
        if op in CB:
            return [0xCB, CB.index(op) << 3 | R8.index(a[0])]
        if op in ('bit', 'res', 'set'):
            return [0xCB, {'bit': 0x40, 'res': 0x80, 'set': 0xC0}[op] | int(a[0]) << 3 | R8.index(a[1])]
        if op == 'add' and a[0] == 'hl':
            return [9 | R16.index(a[1]) << 4]
        if op in ALU:
            k, s = ALU.index(op), a[-1]
            return [0x80 | k << 3 | R8.index(s)] if s in R8 else [0xC6 | k << 3, n(s)]
        if op == 'ldh':
            return [0xE0, n(a[0][1:-1])] if a[1] == 'a' else [0xF0, n(a[1][1:-1])]
        if op == 'ld':
            d, s = a
            if d in R8 and s in R8:
                return [0x40 | R8.index(d) << 3 | R8.index(s)]
            if d == 'a' and s in IND:
                return [0x0A | IND[s] << 4]
            if s == 'a' and d in IND:
                return [0x02 | IND[d] << 4]
            if d in R8 and s[0] != '[':
                return [6 | R8.index(d) << 3, n(s)]
            if d in R16:
                return [1 | R16.index(d) << 4] + w(s)
            if d == 'a':
                return [0xFA] + w(s[1:-1])
            if s == 'a':
                return [0xEA] + w(d[1:-1])
        raise ValueError('cannot assemble: ' + t)

    for final in (False, True):
        out, pc = bytearray(), org
        for kind, t in lines:
            if kind == ':':
                labels[t] = pc
                continue
            b = enc(t, pc, final)
            out += bytes(b)
            pc += len(b)
    return bytes(out), labels
