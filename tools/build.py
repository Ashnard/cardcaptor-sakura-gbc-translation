"""Builds a translated ROM and its BPS patch from your own copy of the original ROM.

    python tools/build.py es|en [rom.gbc]
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import font
from asm import assemble

SHA1 = '1809154979b289750b572a61da1dc93b1b76360f'
SRC = os.path.join(ROOT, 'src')
FONT_BANK, SCRIPT_BANK = 0x60, 0x61
MAXW, MAXLINES = 126, 3
RAM = dict(PX=0xCA00, WID=0xCA01, ROW=0xCA02, PART=0xCA08, SLOTS=0xCA10, SLOTEND=0x30, SLOTLO=0x10, SLOTHI=0xCA)
LINEBUF, LINEMAX, NAME1, NAME2 = 0xCA40, 96, 0xCAA0, 0xCAC0
LANG = sys.argv[1] if len(sys.argv) > 1 else ''
if LANG not in ('es', 'en'):
    raise SystemExit(__doc__)
TEAMS = {'es': ['equipo rojo', 'equipo blanco'], 'en': ['Red Team', 'White Team']}[LANG]


def off(bank, addr):
    return addr if addr < 0x4000 else bank * 0x4000 + addr - 0x4000


class Rom:
    def __init__(self, data):
        self.orig, self.d, self.log = data, bytearray(data), {}

    def put(self, bank, addr, data, expect=None, free=False):
        o = off(bank, addr)
        old = self.orig[o:o + len(data)]
        if expect is not None and not old.startswith(bytes.fromhex(expect)):
            raise SystemExit(f'{bank:02X}:{addr:04X} expected {expect}, found {old.hex()}')
        if free and any(old):
            raise SystemExit(f'{bank:02X}:{addr:04X} is not free space')
        if addr >= 0x4000 and addr + len(data) > 0x7FFF + (not free):
            raise SystemExit(f'{bank:02X}:{addr:04X} overflows its bank')
        for i in range(o, o + len(data)):
            if i in self.log:
                raise SystemExit(f'overlapping write at {i:06X}')
            self.log[i] = 1
        self.d[o:o + len(data)] = data


GLYPHS = font.load(os.path.join(SRC, 'font.txt'))
CODE = {c: i for i, c in enumerate(GLYPHS)}
assert len(CODE) < 0xE0


def enc(text):
    return bytes(CODE[c] for c in text)


# ---------------------------------------------------------------- script
# shared start of every fortune message
FORTUNE = '{}\n\n<nokey>' + '• <F1>' * 16 + '\n\n{}'
FORTUNE = FORTUNE.format(*{'es': ('Veamos cómo será tu suerte de hoy...', '¡Ya salió el resultado!'),
                           'en': ("Let's take a look at your fortune for today...", 'The results are in!')}[LANG])
TOKEN = re.compile(r'<(\w+)>|\{(\w+)\}|(\|)|( )|([^<{| ]+)')


def load_script():
    msgs, key = {}, None
    for line in open(os.path.join(SRC, f'script_{LANG}.txt'), encoding='utf-8'):
        line = line.rstrip('\n')
        m = re.match(r'\[(\w\w):(\d+)(?: end=(\w+))?\]$', line)
        if m:
            key = (int(m[1], 16), int(m[2]))
            assert key not in msgs, key
            msgs[key] = [m[3] or 'page', []]
        elif key and not line.startswith('#'):
            msgs[key][1].append(line)
    return {k: (e, '\n'.join(t).strip('\n').replace('{SUERTE}', FORTUNE)) for k, (e, t) in msgs.items()}


def layout(page, where):
    """Wrap one page. Returns a list of lines; each line is (bytes, pixel width)."""
    words, cur = [], [b'', 0]          # word = [bytes, width] or '|' or 'tab'
    lines = []

    def flush():
        nonlocal cur
        if cur[0]:
            words.append(cur)
        cur = [b'', 0]

    for tag, var, brk, sp, txt in TOKEN.findall(page.replace('\n', ' ')):
        if tag:
            if tag == 'nokey':
                continue
            if tag.startswith('tab'):
                flush()
                words.append(('tab', int(tag[3:])))
            elif tag.startswith('snd'):
                cur[0] += bytes([0xF9, int(tag[3:], 16)])
            else:
                cur[0] += bytes([{'key': 0xF4, 'F1': 0xF1, 'F2': 0xF2, 'F3': 0xF3, 'F8': 0xF8}[tag]])
        elif var:
            names = {'EQUIPO': (2, TEAMS), 'NOMBRE': (1, NAMES)}[var]
            cur[0] += bytes([0xF0, names[0]])
            cur[1] += max(font.width(GLYPHS, n) for n in names[1])
        elif brk:
            flush()
            words.append('|')
        elif sp:
            flush()
        else:
            try:
                cur[0] += enc(txt)
            except KeyError as e:
                raise SystemExit(f'{where}: no glyph for {e}')
            cur[1] += font.width(GLYPHS, txt)
    flush()

    def wrap(limit):
        out, line, w, started = [], b'', 0, False
        for x in words:
            if x == '|':
                out.append((line, w))
                line, w, started = b'', 0, False
            elif x[0] == 'tab':
                assert w <= x[1] * 8, where
                line, w, started = line + bytes([0xE0 + x[1]]), x[1] * 8, False
            else:
                space = GLYPHS[' '][0] if started and x[1] else 0
                if started and w + space + x[1] > limit:
                    out.append((line, w))
                    line, w, space = b'', 0, 0
                line += (bytes([CODE[' ']]) if space else b'') + x[0]
                w += space + x[1]
                started = started or x[1] > 0
        return out + [(line, w)]

    best = wrap(MAXW)
    for limit in range(MAXW - 1, 40, -1):          # balance: narrowest width with the same line count
        t = wrap(limit)
        if len(t) > len(best) or max(w for _, w in t) > limit:
            break
        best = t
    if len(best) > MAXLINES or max(w for _, w in best) > MAXW:
        raise SystemExit(f'{where}: does not fit ({len(best)} lines, {max(w for _, w in best)} px): {page}')
    if max(len(b) + 24 for b, _ in best) > LINEMAX:
        raise SystemExit(f'{where}: line too long in bytes')
    return best


def encode_message(key, end, text):
    out = b'\xF5'
    pages = re.split(r'\n\s*\n', text)
    for n, page in enumerate(pages):
        out += b'\xF6'.join(b for b, _ in layout(page, f'{key[0]:02X}:{key[1]:03d}'))
        last = n == len(pages) - 1
        if not last:
            out += b'\xF5' if '<nokey>' in page else b'\xF4\xF5'
    return out + {'page': b'\xF4\xF5\xFF', 'key': b'\xF4\xFF', 'none': b'\xFF', 'F3': b'\xF3\xFF'}[end]


def insert_script(rom):
    d = rom.orig
    msgs = load_script()
    word = lambda b, a: d[off(b, a)] | d[off(b, a) + 1] << 8
    groups = [word(0x1D, 0x4000 + 3 * i) for i in range(31)]
    out, where, table = bytearray(), {}, bytearray()
    used = set()
    for g, addr in enumerate(groups):
        if addr not in where:
            ptrs, lo = [], 0xFFFF
            while addr + 2 * len(ptrs) < lo and len(ptrs) < {0x14: 23}.get(g, 99):
                ptrs.append(word(0x1D, addr + 2 * len(ptrs)))
                lo = min(lo, ptrs[-1])
            where[addr] = 0x4000 + len(out)
            base, pos, blob = 0x4000 + len(out) + 2 * len(ptrs), {}, b''
            for i, p in enumerate(ptrs):
                if p not in pos:
                    if (g, i) not in msgs:
                        raise SystemExit(f'missing translation {g:02X}:{i:03d}')
                    used.add((g, i))
                    pos[p] = base + len(blob)
                    blob += encode_message((g, i), *msgs[g, i])
                out += pos[p].to_bytes(2, 'little')
            out += blob
        table += where[addr].to_bytes(2, 'little') + bytes([SCRIPT_BANK])
    if set(msgs) - used:
        raise SystemExit(f'unused messages: {set(msgs) - used}')
    rom.put(SCRIPT_BANK, 0x4000, bytes(out), free=True)
    rom.put(0x1D, 0x4000, bytes(table))
    return len(used), len(out)


# ---------------------------------------------------------------- engine
def insert_engine(rom):
    widths = bytes(GLYPHS[c][0] for c in GLYPHS).ljust(0x100, b'\x03')
    rom.put(FONT_BANK, 0x4000, widths + b''.join(font.packed(g) for g in GLYPHS.values()), free=True)
    code, sym = assemble(open(os.path.join(SRC, 'vwf.asm'), encoding='utf-8').read(), 0x2640,
                         dict(RAM, FONTBANK=FONT_BANK, WIDTHS=0x4000, GLYPHS=0x4100))
    rom.put(0, 0x2640, code, free=True)
    w = lambda a: a.to_bytes(2, 'little')
    rom.put(0, 0x0936, b'\xCD' + w(sym['VwfDraw']), 'cdcf0b')     # draw proportional glyphs
    rom.put(0, 0x093D, b'\x03', '04')                             # each glyph may need 2 queue slots
    rom.put(0, 0x0A25, w(LINEBUF), 'acc0')                        # longer line buffer
    rom.put(0, 0x0B09, w(LINEBUF), 'acc0')
    rom.put(0, 0x08B2, b'\x02', '04')                             # default typing delay
    for bank, a, old, new in ((0, 0x089D, 'd5c0', NAME1), (0, 0x08A0, 'dec0', NAME2), (9, 0x451B, 'd5c0', NAME1),
                              (9, 0x450E, 'dec0', NAME2), (9, 0x589B, 'dec0', NAME2),
                              (0, 0x0A99, 'd5c0', NAME1), (0, 0x0A9B, 'dec0', NAME2)):
        rom.put(bank, a, w(new), old)
    pos, blob, ptr = 0x6700, b'', []
    for n in NAMES + TEAMS:
        ptr.append(pos + len(blob))
        blob += enc(n) + b'\xFF'
    rom.put(9, pos, blob, free=True)
    order = ptr[:15] + [ptr[0]]
    rom.put(9, 0x44D8, b''.join(w(p) for p in order), '97449b44')
    # table is (white, red) in the original order found at 09:5889
    first_white = rom.orig[off(9, 0x5889)] == 0x7F
    rom.put(9, 0x5889, w(ptr[16] if first_white else ptr[15]) + w(ptr[15] if first_white else ptr[16]), '7f588458')


NAMES = [l.strip() for l in open(os.path.join(SRC, f'names_{LANG}.txt'), encoding='utf-8') if l.strip() and l[0] != '#']


def bps(src, dst):
    import zlib

    def num(n):
        o = bytearray()
        while True:
            x = n & 0x7F
            n >>= 7
            if n == 0:
                o.append(0x80 | x)
                return bytes(o)
            o.append(x)
            n -= 1
    out, i = bytearray(b'BPS1' + num(len(src)) + num(len(dst)) + num(0)), 0
    while i < len(dst):
        j = i
        if dst[i] == src[i]:
            while j < len(dst) and dst[j] == src[j]:
                j += 1
            out += num((j - i - 1) << 2)
        else:
            while j < len(dst) and dst[j:j + 4] != src[j:j + 4]:
                j += 1
            out += num((j - i - 1) << 2 | 1) + dst[i:j]
        i = j
    out += zlib.crc32(src).to_bytes(4, 'little') + zlib.crc32(dst).to_bytes(4, 'little')
    return bytes(out + zlib.crc32(out).to_bytes(4, 'little'))


def main():
    path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'rom.gbc')
    data = open(path, 'rb').read()
    if hashlib.sha1(data).hexdigest() != SHA1:
        raise SystemExit('This is not the expected original ROM (SHA-1 ' + SHA1 + ').')
    rom = Rom(data)
    insert_engine(rom)
    n, size = insert_script(rom)
    if os.path.exists(os.path.join(HERE, 'graphics.py')):
        import graphics
        graphics.insert(rom, LANG)
    d = rom.d
    d[0x14E:0x150] = b'\0\0'
    d[0x14E:0x150] = (sum(d) & 0xFFFF).to_bytes(2, 'big')
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    open(os.path.join(ROOT, 'build', f'sakura_{LANG}.gbc'), 'wb').write(d)
    open(os.path.join(ROOT, 'build', f'sakura_{LANG}.bps'), 'wb').write(bps(data, bytes(d)))
    print(f'{LANG}: {n} messages, {size} bytes of script, {len(rom.log)} bytes written')


if __name__ == '__main__':
    main()
