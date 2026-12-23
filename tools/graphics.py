"""Redraws the lettering that the game stores as tiles.

Every label is drawn from src/font*.txt at build time; nothing from the original
artwork is stored here. Each function reads the original tiles, replaces only the
lettering, and writes the result back (re-packing and moving tilesets if needed).
"""
import collections
import itertools
import os

import font
import logo

HERE = os.path.dirname(os.path.abspath(__file__))
F = font.load(os.path.join(HERE, '..', 'src', 'font.txt'))
T = font.load(os.path.join(HERE, '..', 'src', 'font_titulos.txt'), 13)
EVENTS = ['Rueda la bola', '100 metros', 'Carrera de obstáculos', 'Jalar la cuerda', 'Carrera del pan',
          'Carrera de tres pies', 'Relevos', 'Guerra de gorras', 'Bolas a la canasta', 'Rompe la esfera',
          'Danza de bastón', 'Salto de potro']
NAMES = ['Sakura', 'Tomoyo', 'Meiling', 'Shaoran', 'Chiharu', 'Takashi', 'Rei', 'Rika', 'Naoko', 'Touya',
         'Yukito', 'Fujitaka', 'Sonomi', 'Youko', 'Guardia']


LANG, LABELS = 'es', {}


def _(text):
    """Label in the language being built. Spanish is the key; src/labels_XX.txt has the others."""
    return text if LANG == 'es' else LABELS[text]


def off(bank, addr):
    return bank * 0x4000 + addr - 0x4000


# ---------------------------------------------------------------- lettering
def small(text):
    """8 px high, as in the dialogue."""
    rows = [''] * 8
    for c in text:
        w, g = F[c]
        rows = [r + ''.join(g[y]).ljust(w) for y, r in enumerate(rows)]
    n = max(len(r.rstrip()) for r in rows)
    return [[int(c == '#') for c in r[:n].ljust(n)] for r in rows]


def kerned(text):
    """small(), with letters moved together wherever a blank pixel remains in every row."""
    rows, first = [''] * 8, True
    for c in text:
        w, g = F[c]
        if first:
            rows, first = list(g), False
            continue
        n = max(len(r) for r in rows)
        rows = [r.ljust(n) for r in rows]
        gap = min((n - len(r.rstrip()) + len(x) - len(x.lstrip()) for r, x in zip(rows, g)
                   if r.strip() and x.strip()), default=0)
        shift = 1 - min(gap, 2)
        rows = [(r + ' ' * shift if shift >= 0 else r) for r in rows]
        if shift < 0:
            rows = [r[:shift] + ''.join(a if a == '#' else b for a, b in zip(r[shift:], x)) + x[-shift:]
                    for r, x in zip(rows, [x.ljust(1) for x in g])]
        else:
            rows = [r + x for r, x in zip(rows, g)]
    n = max(len(r.rstrip()) for r in rows)
    return [[int(c == '#') for c in r[:n].ljust(n)] for r in rows]


# Narrower cuts of the label face: columns removed from each letter, so that height, weight and shapes stay the same.
# medium = 1 px counters (letters 5 px wide); slim = also a lighter right-hand stem (4 px wide).
CUTS = {**dict.fromkeys('abdeghnopquyABCDEFGHKLOPQRSUVY0123456789', (3, 3)), **dict.fromkeys('cr', (3,)), 's': (2,)}


def narrow(steps):
    face = dict(T)
    for c, cuts in CUTS.items():
        rows = face[c][1]
        for x in cuts[:steps]:
            rows = [r[:x] + r[x + 1:] for r in rows]
        face[c] = (len(rows[0]) + 1, rows)
    return face


MEDIUM, SLIM = narrow(1), narrow(2)


def title(text, gap=1, face=T):
    """13 px label face (row 0 = top of the capitals)."""
    rows = [[] for _ in range(13)]
    base = {'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u', 'ñ': 'n'}
    for c in text:
        if c == ' ':
            rows = [r + [0] * 4 for r in rows]
            continue
        g = [[int(x == '#') for x in r] for r in face[base.get(c, {'¡': '!', '¿': '?'}.get(c, c))][1]]
        w = len(g[0])
        if c in base:
            g[0:3] = [[0] * w for _ in range(3)]
            if c == 'ñ' and w == 6:
                g[0], g[1] = [0, 1, 1, 0, 1, 0], [1, 0, 1, 1, 0, 0]
            elif w < 4:
                g[0], g[1] = [0, 1], [1, 0]
            else:
                g[0][w // 2:w // 2 + 2], g[1][w // 2 - 1:w // 2 + 1] = [1, 1], [1, 1]
        elif c in '¡¿':
            g = [[0] * w for _ in range(3)] + [r[::-1] for r in g[:10][::-1]]
        rows = [r + x + [0] * gap for r, x in zip(rows, g)]
    return trim(rows)


tight = lambda t: title(t, 0)


def tuck_j(text):
    """small() with each j one pixel closer to the letter before it."""
    a, b = text.split('j')
    return [x + y for x, y in zip(small(a), small('j' + b))]


def compact(text):
    """small() with a 3 px S and a 2 px r, for names that must fit a 32 px portrait."""
    saved = F['S'], F['r']
    F['S'] = (4, ['   ', ' ##', '#  ', ' # ', '  #', '  #', '## ', '   '])
    F['r'] = (3, ['  ', '  ', '  ', '##', '# ', '# ', '# ', '  '])
    try:
        return small(text)
    finally:
        F['S'], F['r'] = saved



def big(text, k=2):
    """Square scaling with corner smoothing (2x -> 16 px high)."""
    g = small(text)
    for _ in range({2: 1, 4: 2}[k]):
        h, w = len(g), len(g[0])
        at = lambda y, x: g[y][x] if 0 <= y < h and 0 <= x < w else 0
        out = [[0] * (2 * w) for _ in range(2 * h)]
        for y in range(h):
            for x in range(w):
                p, a, b, c, d = at(y, x), at(y - 1, x), at(y, x + 1), at(y, x - 1), at(y + 1, x)
                q = [p] * 4
                if c == a != d and a != b:
                    q[0] = a | p
                if a == b != c and b != d:
                    q[1] = b | p
                if d == c != a and c != b:
                    q[2] = c | p
                if b == d != a and d != c:
                    q[3] = d | p
                out[2 * y][2 * x:2 * x + 2] = q[:2]
                out[2 * y + 1][2 * x:2 * x + 2] = q[2:]
        g = out
    return trim(g)


def trim(g):
    n = max((x + 1 for r in g for x, v in enumerate(r) if v), default=0)
    return [r[:n] for r in g]


def fit(text, width, *styles):
    for s in styles:
        g = s(text)
        if len(g[0]) <= width:
            return g
    raise SystemExit(f'label too wide for {width}px ({len(g[0])}px): {text}')


medium = lambda t: title(t, face=MEDIUM)
slim = lambda t: title(t, face=SLIM)
LABEL = (title, medium, slim)


# ---------------------------------------------------------------- tiles
def get_tile(buf, i):
    t = buf[i * 16:i * 16 + 16]
    return [[(t[y * 2] >> (7 - x) & 1) | (t[y * 2 + 1] >> (7 - x) & 1) << 1 for x in range(8)] for y in range(8)]


def pack(px):
    out = bytearray()
    for r in px:
        out += bytes([sum((v & 1) << (7 - x) for x, v in enumerate(r)), sum((v >> 1) << (7 - x) for x, v in enumerate(r))])
    return bytes(out)


def unrle(d, o):
    start, out = o, bytearray()
    while d[o]:
        c, n = d[o] >> 6, d[o] & 63
        o += 1
        if c == 0:
            out += bytes(n)
        elif c == 1:
            out += bytes([d[o]]) * n
            o += 1
        elif c == 2:
            out += d[o:o + n]
            o += n
        else:
            out += d[o:o + 2] * n
            o += 2
    return out, o + 1 - start


def rle(b):
    out, i, lit = bytearray(), 0, bytearray()

    def flush():
        for k in range(0, len(lit), 63):
            out.extend(bytes([0x80 | len(lit[k:k + 63])]) + lit[k:k + 63])
        lit.clear()
    while i < len(b):
        n = 1
        while i + n < len(b) and n < 63 and b[i + n] == b[i]:
            n += 1
        m = 1
        while i + 2 * m + 1 < len(b) and m < 63 and b[i + 2 * m:i + 2 * m + 2] == b[i:i + 2]:
            m += 1
        if n >= 3 or (n == 2 and b[i] == 0):
            flush()
            out.extend([n] if b[i] == 0 else [0x40 | n, b[i]])
            i += n
        elif m >= 2:
            flush()
            out.extend([0xC0 | m]) or out.extend(b[i:i + 2])
            i += 2 * m
        else:
            lit.append(b[i])
            i += 1
    flush()
    return bytes(out) + b'\0'


class Canvas:
    """A rectangle of pixels (colour indexes 0-3)."""

    def __init__(self, w, h, px=None):
        self.w, self.h = w, h
        self.px = px or [[0] * w for _ in range(h)]

    def fill(self, c, x=0, y=0, w=None, h=None):
        for yy in range(y, y + (h or self.h - y)):
            for xx in range(x, x + (w or self.w - x)):
                self.px[yy][xx] = c

    def draw(self, g, ink, x=None, y=0, outline=None, area=None):
        """Draw glyph rows; x=None centres inside area (x0, width)."""
        x0, aw = area or (0, self.w)
        if x is None:
            x = x0 + (aw - len(g[0])) // 2
        pts = [(x + i, y + j) for j, r in enumerate(g) for i, v in enumerate(r) if v]
        ok = lambda a, b: 0 <= a < self.w and 0 <= b < self.h
        if outline is not None:
            for a, b in pts:
                for i in (-1, 0, 1):
                    for j in (-1, 0, 1):
                        if ok(a + i, b + j):
                            self.px[b + j][a + i] = outline
        for a, b in pts:
            if ok(a, b):
                self.px[b][a] = ink

    def tiles(self):
        return [pack([r[x:x + 8] for r in self.px[y:y + 8]]) for y in range(0, self.h, 8) for x in range(0, self.w, 8)]


def common(px):
    return collections.Counter(v for r in px for v in r).most_common(1)[0][0]


# ---------------------------------------------------------------- ROM access
class Gfx:
    def __init__(self, rom):
        self.rom, self.free = rom, {0x62: 0x4000, 0x63: 0x4000, 0x64: 0x4000}
        self.raw = {}
        self.packed = {}            # RLE sets with HUD lettering: key -> (original, edited)

    def write(self, o, data):
        """Raw in-place write (offset based); identical rewrites are allowed."""
        for i, b in enumerate(data):
            if self.raw.get(o + i, b) != b:
                raise SystemExit(f'conflicting graphics write at {o + i:06X}')
            self.raw[o + i] = b

    def alloc(self, data):
        for b, a in self.free.items():
            if a + len(data) < 0x7FF0:
                self.free[b] = a + len(data)
                self.rom.put(b, a, data, free=True)
                return b, a
        raise SystemExit('out of free banks')

    def flush(self):
        for o, b in sorted(self.raw.items()):
            if self.rom.orig[o] != b:
                self.rom.put(o >> 14, (o & 0x3FFF) + (0x4000 if o >> 14 else 0), bytes([b]))

    def strip(self, o, cols, rows=2, stride=16):
        """Read a block of tiles laid out like VRAM."""
        d = self.rom.orig
        t = [[get_tile(d[o + (r * stride + c) * 16:], 0) for c in range(cols)] for r in range(rows)]
        return Canvas(cols * 8, rows * 8, [sum((t[y // 8][c][y % 8] for c in range(cols)), []) for y in range(rows * 8)])

    def put_strip(self, o, cv, cols, rows=2, stride=16):
        for i, t in enumerate(cv.tiles()):
            self.write(o + (i // cols * stride + i % cols) * 16, t)

    def everywhere(self, data, new):
        """Replace every copy of a run of tiles, also when recoloured, in raw or packed HUD sets."""
        colours, n = lambda b: {v for i in range(len(b) // 16) for r in get_tile(b, i) for v in r}, 0
        old = sorted(colours(data) | colours(new))
        for perm in itertools.permutations(range(4), len(old)):
            m = dict(zip(old, perm))
            src, dst = (b''.join(pack([[m[v] for v in r] for r in get_tile(b, i)]) for i in range(len(b) // 16))
                        for b in (data, new))
            p = self.rom.orig.find(src)
            while 0 <= p < 0x168000:
                if p not in self.raw:                     # longer runs are replaced first
                    self.write(p, dst)
                p, n = self.rom.orig.find(src, p + 1), n + 1
            for key, (orig, buf) in self.packed.items():
                p = orig.find(src)
                while p >= 0:
                    if p % 16 == 0 and buf[p:p + len(src)] == src:
                        buf[p:p + len(dst)] = dst
                        n += 1
                    p = orig.find(src, p + 1)
        return n

    def block(self, tiles, cols, text=None, draw=None, bank=0x12, base=0x4000):
        """Relabel a block given as a list of tile numbers (row by row) wherever it appears."""
        o = lambda t: off(bank, base) + t * 16
        d = self.rom.orig if isinstance(bank, int) else None
        rows = len(tiles) // cols
        t = [get_tile(d[o(i):o(i) + 16], 0) for i in tiles]
        cv = Canvas(cols * 8, rows * 8, [sum((t[y // 8 * cols + c][y % 8] for c in range(cols)), []) for y in range(rows * 8)])
        draw(cv)
        new = cv.tiles()
        i = 0
        while i < len(tiles):                          # contiguous runs only
            n = 1
            while i + n < len(tiles) and tiles[i + n] == tiles[i] + n and (i + n) % cols:
                n += 1
            old = d[o(tiles[i]):o(tiles[i]) + n * 16]
            assert self.everywhere(old, b''.join(new[i:i + n]))
            i += n


class Tileset:
    """256 tiles as seen by the background layer (map id -> tile) for one VRAM bank."""

    def __init__(self, gfx, parts):
        # first = -128: the set starts at $8000, its first 128 tiles are sprites (keys 1000+)
        # parts: (first map id, kind, bank, addr, tile count, [call-site operand patches])
        self.g, self.parts, self.t = gfx, [], {}
        for first, kind, b, a, n, site in parts:
            if kind == 'rle':
                buf, size = unrle(gfx.rom.orig, off(b, a))
                buf = buf.ljust(n * 16, b'\0')              # n = minimum size, grows with blank tiles
                n = len(buf) // 16
            else:
                size = n * 16
                buf = bytes(gfx.raw.get(o, gfx.rom.orig[o]) for o in range(off(b, a), off(b, a) + size))
            self.parts.append((first, kind, b, a, n, site, size))
            for i in range(n):
                self.t[self.key(first, i)] = bytes(buf[i * 16:i * 16 + 16])
        self.orig = dict(self.t)

    @staticmethod
    def key(first, i):
        return 1000 + i if first < 0 and i < 128 else (max(first, 0) + i) & 0xFF

    def save(self):
        for first, kind, b, a, n, site, size in self.parts:
            data = b''.join(self.t[self.key(first, i)] for i in range(n))
            if data == b''.join(self.orig[self.key(first, i)] for i in range(n)):
                continue
            if kind == 'raw':
                for i in range(n):
                    t = self.key(first, i)
                    if self.t[t] != self.orig[t]:
                        self.g.write(off(b, a) + i * 16, self.t[t])
                continue
            z = rle(data)
            if len(z) <= size:
                self.g.write(off(b, a), z.ljust(size, b'\0'))
                continue
            nb, na = self.g.alloc(z)
            site(self.g.rom, b, a, nb, na)


def code_site(bank, lo, hi):
    """Patch 'ld hl,addr' and 'ld a,bank' found just before a loader call."""
    def patch(rom, b, a, nb, na):
        d = rom.orig[off(bank, lo) if bank else lo:off(bank, hi) if bank else hi]
        i, j = d.find(bytes([0x21, a & 255, a >> 8])), d.find(bytes([0x3E, b]))
        if i < 0 or j < 0:
            raise SystemExit(f'loader at {bank:02X}:{lo:04X} not recognised')
        rom.put(bank, lo + i + 1, na.to_bytes(2, 'little'))
        rom.put(bank, lo + j + 1, bytes([nb]))
    return patch


def ptr_site(bank, addr):
    def patch(rom, b, a, nb, na):
        rom.put(bank, addr, na.to_bytes(2, 'little') + bytes([nb]), bytes([a & 255, a >> 8, b]).hex())
    return patch


class Labels:
    """Re-letters rectangles of one or more tilemaps that share tilesets.

    All tiles that only the given rectangles use are pooled and handed out again."""

    def __init__(self, gfx, sets, maps, extra_pool=()):
        # maps: name -> (bank, map addr, attribute addr or None, width, height)
        self.g, self.sets, self.maps, self.jobs = gfx, sets, maps, []
        self.m = {k: bytearray(gfx.rom.orig[off(b, a):off(b, a) + w * h]) for k, (b, a, _, w, h) in maps.items()}
        self.at = {k: bytearray(gfx.rom.orig[off(b, t):off(b, t) + w * h]) if t else bytearray(w * h)
                   for k, (b, a, t, w, h) in maps.items()}
        self.extra = list(extra_pool)

    def bank(self, name, i):
        return self.at[name][i] >> 3 & 1

    def canvas(self, name, x, y, w, h):
        W = self.maps[name][3]
        px = [[0] * (w * 8) for _ in range(h * 8)]
        for r in range(h):
            for c in range(w):
                i = (y + r) * W + x + c
                t = get_tile(self.sets[self.bank(name, i)].t.get(self.m[name][i], bytes(16)), 0)
                for yy in range(8):
                    px[r * 8 + yy][c * 8:c * 8 + 8] = t[yy]
        return Canvas(w * 8, h * 8, px)

    def set(self, name, x, y, w, h, cv):
        self.jobs.append((name, x, y, w, h, cv))

    def commit(self):
        inside = collections.defaultdict(set)
        for name, x, y, w, h, _ in self.jobs:
            inside[name] |= {(y + r) * self.maps[name][3] + x + c for r in range(h) for c in range(w)}
        used, pool = set(), set(self.extra)
        for name, m in self.m.items():
            for i, t in enumerate(m):
                (pool if i in inside[name] else used).add((self.bank(name, i), t))
        pool = sorted((p for p in pool - used if p[1] in self.sets[p[0]].t), key=lambda p: (p in self.extra, p))
        have = {}
        for b, s in self.sets.items():
            for t, data in s.t.items():
                if (b, t) in used:          # other tiles may be overwritten while the game runs
                    have.setdefault((b, data), t)
        for name, x, y, w, h, cv in self.jobs:
            for k, data in enumerate(cv.tiles()):
                i = (y + k // w) * self.maps[name][3] + x + k % w
                b = self.bank(name, i)
                hit = next(((q, have[q, data]) for q in (b, 1 - b) if (q, data) in have
                            and (q == b or self.maps[name][2])), None)
                if not hit:
                    hit = next((p for p in pool if p[0] == b), None) or \
                        (next(iter(pool), None) if self.maps[name][2] else None)
                    if not hit:
                        raise SystemExit(f'{name}: ran out of tiles')
                    pool.remove(hit)
                    self.sets[hit[0]].t[hit[1]] = data
                    have[hit[0], data] = hit[1]
                self.m[name][i] = hit[1]
                self.at[name][i] = self.at[name][i] & 0x97 | hit[0] << 3 & 8     # and never mirrored
        for name, (b, a, t, w, h) in self.maps.items():
            self.g.write(off(b, a), self.m[name])
            if t:
                self.g.write(off(b, t), self.at[name])
        for s in {id(s): s for s in self.sets.values()}.values():
            s.save()
        return len(pool)


# ---------------------------------------------------------------- the labels
def recolour(cv, texts):
    """Replace a banner: keep its flat border rows, clear the rest, draw text."""
    bg = common(cv.px)
    ink = common([[v for v in r if v != bg] or [bg] for r in cv.px[2:-2]])
    return bg, ink


HUD_SETS = [(0x18, 0x56BA, ptr_site(0x0A, 0x4CE4)), (0x40, 0x4B73, ptr_site(0x0E, 0x60C2))]


def hud(g):
    for b, a, site in HUD_SETS:
        buf = bytes(unrle(g.rom.orig, off(b, a))[0])
        g.packed[b, a] = (buf, bytearray(buf))
    b12, b32, b34 = off(0x12, 0x4000), off(0x32, 0x5A14), off(0x34, 0x5604)
    for o, text in ((b12 + 0x1000, _('¡Marcas!')), (b12 + 0x1080, _('Listos...')), (b12 + 0x1200, _('¡Fuera!')),
                    (b12 + 0x1280, _('¡Meta!')), (b12 + 0x1400, _('¡Gana /Rojo/!')), (b12 + 0x1480, _('¡Gana /Blanco/!')),
                    (b12 + 0x1E00, _('¡Salida falsa!')), (b12 + 0x1E80, _('¡Tiempo!')), (b32 + 0x1480, _('¡Alto!')),
                    (b32 + 0x1200, _('¡Empate!')), (b32 + 0x1280, _('¡Pausa!'))):
        banner(g, o, text)

    def pause(cv):
        keep = [cv.px[0][:], cv.px[15][:]]
        cv.fill(common(cv.px))
        cv.draw(title(_('¡Pausa!')), 0 if cv.px[8][0] == 3 else 3, y=2)
        cv.px[0], cv.px[15] = keep
    g.block([0x16C, 0x16D, 0x16E, 0x16F, 0x19E, 0x19F, 0x17C, 0x17D, 0x17E, 0x17F, 0x1AE, 0x1AF], 6, draw=pause)

    def tag(text):
        def draw(cv):
            bg = common(cv.px)
            ink = collections.Counter(v for r in cv.px for v in r[:18] if v != bg).most_common(1)[0][0]
            cv.fill(bg, 0, 0, 19)
            cv.draw(fit(text, 16, small, tuck_j), ink, x=1)
        return draw
    g.block([0x1B0, 0x1B1, 0x1B2], 3, draw=tag(_('Bco.')))
    g.block([0x1B3, 0x1B4, 0x1B5], 3, draw=tag(_('Rojo')))
    def ball(cv):                                   # "tama HP" -> Bola
        keep = [cv.px[0][:], cv.px[15][:], [r[0] for r in cv.px]]
        bg = common(cv.px)
        cv.fill(bg)
        cv.draw(title(_('Bola')), 0 if bg == 3 else 3, x=4, y=2)
        cv.px[0], cv.px[15] = keep[:2]
        for r, v in zip(cv.px, keep[2]):
            r[0] = v
    g.block([0x1C9, 0x1CA, 0x1CB, 0x1CC, 0x1D9, 0x1DA, 0x1DB, 0x1DC], 4, draw=ball, bank=0x34, base=0x5604)
    g.block([0x1CB, 0x1DB], 1, draw=lambda cv: cv.fill(common(cv.px), 0, 1, 8, 14), bank=0x32, base=0x5A14)
    names(g)
    for n, name in enumerate(NAMES):                # 1-bit names used by the two ball games
        o = off(5, 0x6ABE) + n * 2
        cv = Canvas(32, 8)
        cv.draw(fit(name, 31, small, compact), 1, x=0)
        p = off(5, g.rom.orig[o] | g.rom.orig[o + 1] << 8)
        g.write(p, b''.join(t[::2] for t in cv.tiles()))
    for b, a, site in HUD_SETS:
        orig, buf = g.packed[b, a]
        nb, na = g.alloc(rle(bytes(buf)))
        site(g.rom, b, a, nb, na)


def banner(g, o, text, cols=8):
    """Two rows of 8 tiles, on screen as one 64x16 plate."""
    d = g.rom.orig
    cv = g.strip(o, cols)
    top, bot = d[o:o + cols * 16], d[o + 256:o + 256 + cols * 16]
    draw_banner(cv, text)
    t = cv.tiles()
    assert g.everywhere(top, b''.join(t[:cols])) and g.everywhere(bot, b''.join(t[cols:]))


def draw_banner(cv, text):
    """Text between slashes takes the team colour (index 1), like the original."""
    bg = common(cv.px)
    frame = [y for y in range(cv.h) if len(set(cv.px[y])) == 1 and cv.px[y][0] != bg]
    ink = 3 if bg == 0 else 0
    keep = {y: cv.px[y][:] for y in frame}
    cv.fill(bg)
    pre, _, rest = text.partition('/')
    team, _, post = rest.partition('/')
    g = fit(pre + team + post, cv.w - 2, *LABEL)
    style = next(f for f in LABEL if f(pre + team + post) == g)
    x, y = (cv.w - len(g[0])) // 2, 2
    cv.draw(g, ink, x=x, y=y)
    if team:                                            # recolour the columns of the team name
        x0 = x + len(style(pre + '!')[0]) - len(style('!')[0])
        x1 = x + len(style(pre + team)[0])
        for r in cv.px:
            r[x0:x1] = [1 if v == ink else v for v in r[x0:x1]]
    for y, r in keep.items():
        cv.px[y] = r


def names(g):
    """Portrait names: 4 tiles each, stored in several banks and colours."""
    for bank, first in ((0x13, 0), (0x1B, 0x80), (0x40, 0), (0x4F, 0x80)):
        for n, name in enumerate(NAMES):
            o = bank * 0x4000 + (first + n * 4) * 16
            relabel_strip(g, o, 4, name)
    d = g.rom.orig                       # default name inside the score bars
    for o in (0x12 * 0x4000 + 0x1B60, 0x12 * 0x4000 + 0x1BB0):
        cv = g.strip(o, 4, 1)
        paint(cv, _('Sakura'), 0)
        g.everywhere(d[o:o + 64], b''.join(cv.tiles()))


def paint(cv, text, x=1, styles=(small, compact)):
    bg = common(cv.px)
    ink = collections.Counter(v for r in cv.px for v in r if v != bg).most_common(1)[0][0]
    cv.fill(bg)
    cv.draw(fit(text, cv.w - 1, *styles), ink, x=x)


def relabel_strip(g, o, cols, text):
    cv = g.strip(o, cols, 1)
    paint(cv, text, 0)
    g.put_strip(o, cv, cols, 1)


def title_cards(g):
    """'Prueba N' cards: 144x24 per event, left half then right half."""
    for n, name in enumerate(EVENTS):
        base = off(0x1E, 0x5260) + n * 0x360
        cv = Canvas(144, 24)
        for half in (0, 1):
            for r in range(3):
                for c in range(9):
                    t = get_tile(g.rom.orig[base + (half * 27 + r * 9 + c) * 16:], 0)
                    for y in range(8):
                        cv.px[r * 8 + y][half * 72 + c * 8:half * 72 + c * 8 + 8] = t[y]
        bg = common(cv.px)
        ink = collections.Counter(v for r in cv.px for v in r if v != bg).most_common(1)[0][0]
        cv.fill(bg)
        cv.draw(fit(name, 142, big, title), ink, y=4)
        t = cv.tiles()
        for r in range(3):
            for c in range(18):
                g.write(base + ((c // 9) * 27 + r * 9 + c % 9) * 16, t[r * 18 + c])


def simple_label(L, name, x, y, w, h, text, styles=LABEL, dy=1, bg=None, ink=None, area=None, align=None,
                 height=None):
    """Clear the lettering of a rectangle down to its background and redraw it."""
    cv = L.canvas(name, x, y, w, h)
    W = L.maps[name][3]
    if L.maps[name][2] and not area:
        cells = [(y + r) * W + x + c for r in range(h) for c in range(w)]
        flat = lambda k: len({cv.px[k // w * 8 + yy][k % w * 8 + xx] for yy in range(8) for xx in range(8)}) == 1
        lettered = [L.at[name][i] & 7 for k, i in enumerate(cells) if not flat(k)]
        pal = collections.Counter(lettered).most_common(1)[0][0]
        same = [k for k, i in enumerate(cells) if L.at[name][i] & 7 == pal]
        px = [cv.px[k // w * 8 + yy][k % w * 8 + xx] for k in same for yy in range(8) for xx in range(8)]
        bg = common([px]) if bg is None else bg
        ink = collections.Counter(v for v in px if v != bg).most_common(1)[0][0] if ink is None else ink
        for i in cells:
            L.at[name][i] = L.at[name][i] & 0xF8 | pal
    if bg is None:
        bg = common(cv.px)
    if ink is None:
        ink = collections.Counter(v for r in cv.px for v in r if v != bg).most_common(1)[0][0]
    ax, aw = area or (0, cv.w)
    cv.fill(bg, ax, 0, aw, height)
    lines = text.split('\n')
    for i, line in enumerate(lines):
        cv.draw(fit(line, aw, *styles), ink, x=align, y=dy + i * 16, area=(ax, aw))
    L.set(name, x, y, w, h, cv)


def rules(g):
    """Header strip of the rule screens."""
    d = g.rom.orig
    word = lambda a: d[off(9, a)] | d[off(9, a) + 1] << 8
    for scene, ev in ((0x20, 0), (0x21, 1), (0x22, 2), (0x23, 2), (0x24, 3), (0x25, 4), (0x26, 5), (0x27, 6), (0x28, 7),
                      (0x29, 8), (0x2A, 9)):
        p = word(0x4712 + scene * 8 + 6)
        tb, ta = d[off(9, p) + 2], word(p)
        mb, ma = d[off(9, p) + 8], word(p + 6)
        yield scene, ev, p, tb, ta, mb, ma


def insert_rules(g):
    done = {}
    for scene, ev, p, tb, ta, mb, ma in rules(g):
        done.setdefault((tb, ta), []).append((ev, p, mb, ma))
    for (tb, ta), uses in done.items():
        def site(rom, b, a, nb, na, uses=uses):
            for _, p, _, _ in uses:
                ptr_site(9, p)(rom, b, a, nb, na)
        ts = Tileset(g, [(0x80, 'rle', tb, ta, 0, site)])
        maps = {f'r{i}': (mb, ma, ma + 220, 20, 11) for i, (_, _, mb, ma) in enumerate(uses)}
        used = {t for _, mb, ma in [u[1:] for u in uses] for t in g.rom.orig[off(mb, ma):off(mb, ma) + 220]}
        blank = [i for i in range(0x90, 0x100) if not any(ts.t.get(i, b'x')) and i not in used]
        L = Labels(g, {0: ts, 1: ts}, maps, [(1, i) for i in blank[-24:]])
        for i, (ev, *_r) in enumerate(uses):
            simple_label(L, f'r{i}', 3, 0, 14, 2, EVENTS[ev], dy=2)
        L.commit()


def menus(g):
    A = lambda m: m + 360
    # game mode
    ts0 = Tileset(g, [(0x80, 'rle', 0x49, 0x6D50, 0, code_site(0x0B, 0x6918, 0x6928))])
    ts1 = Tileset(g, [(0x80, 'rle', 0x49, 0x74EE, 0, code_site(0x0B, 0x6938, 0x694A))])
    L = Labels(g, {0: ts0, 1: ts1}, {'m': (0x49, 0x6760, A(0x6760), 20, 18), 'x': (0x49, 0x6A30, A(0x6A30), 20, 18)})
    simple_label(L, 'm', 0, 0, 20, 3, _('¿Cómo quieres jugar?'), dy=5)
    for y, t in ((4, _('Un jugador')), (7, _('Dos jugadores')), (10, _('Práctica')), (13, _('Extras'))):
        simple_label(L, 'm', 3, y, 14, 2, t, dy=2, align=1)
    simple_label(L, 'x', 0, 0, 20, 3, _('¿Qué extra eliges?'), dy=5)
    for y, t in ((4, _('Fortuna')), (7, _('Postales')), (10, _('Rojo o blanco'))):
        simple_label(L, 'x', 3, y, 14, 2, t, dy=2, align=1, ink=3)
    L.commit()
    # team screens
    ts = Tileset(g, [(0x80, 'raw', 0x1F, 0x6858, 256, None)])
    L = Labels(g, {0: ts, 1: ts}, {'a': (0x1F, 0x6588, None, 20, 18), 'b': (0x1E, 0x4000, None, 20, 18)})
    simple_label(L, 'a', 0, 0, 20, 3, _('¿Ver a los equipos?'), dy=4)
    simple_label(L, 'b', 0, 0, 20, 3, _('¿En qué equipo juegas?'), dy=4)
    for y, t in ((4, _('Ver al rojo')), (8, _('Ver al blanco')), (12, _('Continuar'))):
        simple_label(L, 'a', 5, y, 10, 3, t, dy=5)
    simple_label(L, 'b', 1, 5, 8, 4, _('Rojo'), dy=9)
    simple_label(L, 'b', 11, 5, 8, 4, _('Blanco'), dy=9)
    simple_label(L, 'b', 7, 11, 6, 3, _('Atrás'), dy=5)
    L.commit()


def double(text):
    """The label face at twice the size, smoothed (26 px high)."""
    g = title(text)
    h, w = len(g), len(g[0])
    at = lambda y, x: g[y][x] if 0 <= y < h and 0 <= x < w else 0
    out = [[at(y // 2, x // 2) for x in range(2 * w)] for y in range(2 * h)]
    for y in range(h):
        for x in range(w):
            for dy, dx in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                if not at(y, x) and at(y + dy, x) and at(y, x + dx):
                    out[2 * y + (dy > 0)][2 * x + (dx > 0)] = 1
                if at(y, x) and not (at(y + dy, x) or at(y, x + dx) or at(y + dy, x + dx)):
                    out[2 * y + (dy > 0)][2 * x + (dx > 0)] = 0
    return trim(out)


def event_list(g):
    ts0 = Tileset(g, [(0x80, 'rle', 0x1F, 0x4550, 0, code_site(0x0B, 0x4512, 0x4522))])
    ts1 = Tileset(g, [(0x00, 'rle', 0x1F, 0x521F, 128, code_site(0x0B, 0x4530, 0x4540))])
    slot = lambda n: (0x1F, 0x40A0 + 80 * n, 0x40C8 + 80 * n, 20, 2)
    maps = {n: slot(n) for n in range(15)}
    maps['h'] = (0x1F, 0x4000, 0x4050, 20, 4)
    L = Labels(g, {0: ts0, 1: ts1}, maps, [(1, i) for i in range(32, 128)])
    simple_label(L, 'h', 1, 0, 18, 3, _('¡Elige una prueba!'), dy=5, area=(4, 136), height=21)
    for n, name in enumerate(EVENTS + [_('Atrás')]):
        simple_label(L, n, 1, 0, 18, 2, name, dy=2)
    L.commit()


def score(g):
    ts = Tileset(g, [(0x80, 'rle', 0x1F, 0x5914, 0, code_site(0x0B, 0x52F0, 0x5300))])
    L = Labels(g, {0: ts, 1: ts}, {'w': (0x1F, 0x5734, None, 10, 12), 'r': (0x1F, 0x5824, None, 10, 12)})
    simple_label(L, 'w', 1, 0, 8, 3, _('Blanco'), dy=6)
    simple_label(L, 'r', 1, 0, 8, 3, _('Rojo'), dy=6)
    L.commit()


def exhibition(g):
    ts0 = Tileset(g, [(0x80, 'rle', 0x42, 0x5830, 0, code_site(0x0B, 0x6D67, 0x6D73)),
                      (0x00, 'rle', 0x42, 0x5ADD, 0, code_site(0x0B, 0x6D72, 0x6D7E))])
    ts1 = Tileset(g, [(0x80, 'rle', 0x42, 0x5F3E, 0, code_site(0x0B, 0x6D7D, 0x6D8E))])
    L = Labels(g, {0: ts0, 1: ts1}, {'w': (0x42, 0x5290, 0x53F8, 20, 18), 'r': (0x42, 0x5560, 0x56C8, 20, 18)})
    teams = {'w': ['Sakura Tomoyo Meiling Shaoran Chiharu', 'Takashi Touya Yukito Fujitaka Sonomi'],
             'r': ['Sakura Tomoyo Shaoran Rei Rika', 'Naoko Touya Yukito Youko Guardia']}
    for m, rows in teams.items():
        lines = _('¡El descanso les hizo'), _('recuperar energía!')
        style = next(f for f in LABEL if max(len(f(t)[0]) for t in lines) <= 150)      # leave a margin
        simple_label(L, m, 0, 7, 20, 2, lines[0], (style,), dy=2)
        simple_label(L, m, 0, 9, 20, 2, lines[1], (style,), dy=1)
        for y, names_ in zip((0, 12), rows):
            for k, name in enumerate(names_.split()):
                cv = L.canvas(m, k * 4, y, 4, 1)
                paint(cv, _(name), None)
                L.set(m, k * 4, y, 4, 1, cv)
    L.commit()


def victory(g):
    ts = Tileset(g, [(0x80, 'rle', 0x40, 0x6183, 0, code_site(0x0B, 0x70E5, 0x70F1))])
    L = Labels(g, {0: ts, 1: ts}, {'r': (0x42, 0x6E2A, None, 20, 32), 'w': (0x42, 0x732A, None, 20, 32)})
    for m, team in (('r', _('¡Gana|Rojo!')), ('w', _('¡Gana|Blanco!'))):
        cv = L.canvas(m, 4, 0, 12, 13)
        bg = cv.px[0][0]
        n = collections.Counter(v for r in cv.px for v in r if v != bg).most_common(2)
        ink, edge = max(n)[0], min(n)[0]
        cv.fill(bg)
        for y, t in zip((12, 62), team.split('|')):
            cv.draw(fit(t, 94, double), ink, y=y, outline=edge)
        L.set(m, 4, 0, 12, 13, cv)
    L.commit()


YES_INK = 3


def practice_again(g):
    ts = Tileset(g, [(0x00, 'rle', 0x40, 0x5C1F, 0, code_site(0x0B, 0x73EE, 0x73FA))])
    L = Labels(g, {0: ts, 1: ts}, {'m': (0x40, 0x594F, None, 20, 18)})
    simple_label(L, 'm', 0, 4, 20, 2, _('¿Seguir practicando?'), dy=2)
    simple_label(L, 'm', 8, 9, 4, 2, _('Sí'), dy=2, ink=YES_INK)
    simple_label(L, 'm', 7, 12, 6, 2, _('No'), dy=2, ink=YES_INK)
    L.commit()


STATS = ['Rapidez', 'Salto', 'Fuerza', 'Técnica']


def character_select(g):
    ts0 = Tileset(g, [(0x80, 'raw', 0x1B, 0x4800, 128, None), (0x00, 'raw', 0x1B, 0x5000, 128, None)])
    ts1 = Tileset(g, [(0x80, 'raw', 0x1B, 0x6000, 128, None), (0x00, 'raw', 0x1B, 0x6800, 128, None)])
    L = Labels(g, {0: ts0, 1: ts1}, {'m': (0x1B, 0x7000, 0x7168, 20, 18), 'q': (0x1B, 0x75A0, None, 20, 8)})
    simple_label(L, 'q', 3, 0, 14, 2, _('¿Así está bien?'), dy=2)
    simple_label(L, 'q', 0, 4, 20, 2, _('¿Ver las reglas?'), dy=2)
    for y in (2, 6):
        simple_label(L, 'q', 4, y, 4, 2, _('Sí'), dy=2)
        simple_label(L, 'q', 11, y, 5, 2, _('No'), dy=2)
    for i, t in enumerate(STATS):
        simple_label(L, 'm', 9, 14 + i, 4, 1, t, (small, kerned), dy=0, align=1)
    simple_label(L, 'm', 0, 16, 6, 1, _('Energía'), (small,), dy=0, align=8)
    L.commit()
    for n, name in enumerate(NAMES):     # 72x16 names in the status window
        o = off(0x1C, 0x4000) + n * 18 * 16
        cv = g.strip(o, 9, 2, 9)
        bg = common(cv.px)
        ink = collections.Counter(v for r in cv.px for v in r if v != bg).most_common(1)[0][0]
        cv.fill(bg)
        cv.draw(fit(_('Guardaespaldas') if n == 14 else name, 71, *LABEL), ink, x=1, y=2)
        g.put_strip(o, cv, 9, 2, 9)


def dance(g):
    """Strings of the baton dance and the vaulting box: one 256-tile sheet, two rows of tiles each."""
    seq = lambda *r: [i for a, b in r for i in range(a, b + 1)]
    for tiles, text in ((seq((0x00, 0x06)), _('Ronda')), (seq((0x2B, 0x2F), (0x40, 0x42)), _('¡Mira!')),
                        (seq((0x43, 0x4A)), _('Listos...')), (seq((0x4B, 0x4F), (0x60, 0x63)), _('¡Ahora!')),
                        (seq((0x64, 0x6F)), _('¡Excelente!')), (seq((0x80, 0x88)), _('¡Qué mal!'))):
        n = len(tiles)
        o = off(0x16, 0x4BD0)
        t = [get_tile(g.rom.orig[o + i * 16:], 0) for i in tiles + [i + 16 for i in tiles]]
        cv = Canvas(n * 8, 16, [sum((t[y // 8 * n + c][y % 8] for c in range(n)), []) for y in range(16)])
        bg = common(cv.px)
        ink = collections.Counter(v for r in cv.px for v in r if v != bg).most_common(1)[0][0]
        cv.fill(bg)
        cv.draw(fit(text, n * 8, title), ink, y=2)
        for i, data in zip(tiles + [i + 16 for i in tiles], cv.tiles()):
            g.write(o + i * 16, data)


def team_lists(g):
    ts0 = Tileset(g, [(0x80, 'raw', 0x46, 0x6000, 32, None), (0x40, 'raw', 0x46, 0x6200, 55, None)])
    ts1 = Tileset(g, [(0x80, 'raw', 0x46, 0x6570, 224, None)])
    A = lambda m: (0x46, m, m + 360, 20, 18)
    L = Labels(g, {0: ts0, 1: ts1}, {'r': A(0x7430), 'w': A(0x7700), 'p': A(0x79D0)})
    both = 'Sakura Tomoyo Touya Yukito Shaoran'
    for m, team, right in (('r', _('Equipo rojo'), 'Meiling Chiharu Takashi Fujitaka Sonomi'),
                           ('w', _('Equipo blanco'), 'Rei Rika Naoko Youko Guardaespaldas')):
        simple_label(L, m, 0, 0, 20, 3, team, dy=4, area=(0, 160), height=24)
        for x, w, dx, col in ((1, 8, 0, both), (9, 11, 4, right)):
            for i, name in enumerate(col.split()):
                simple_label(L, m, x, 4 + 2 * i, w, 2, _(name), (title, medium), dy=2, align=dx)
        simple_label(L, m, 7, 15, 6, 2, _('Atrás'), dy=2)
    for i, t in enumerate([_('Energía')] + STATS):
        simple_label(L, 'p', 8, 5 + 2 * i, 6, 1, t, (small,), dy=0, align=0)
    L.commit()


def event_number(g):
    """'Prueba N' above the event cards, and the exhibition heading."""
    d = g.rom.orig
    o = off(0x1E, 0x45A0)
    ref = Canvas(16, 16, [sum((get_tile(d[o + (0x60 + r * 16 + c) * 16:], 0)[y] for c in (0, 1)), []) for r in (0, 1) for y in range(8)])
    bg = common(ref.px)
    ink = 3 if bg == 0 else 0
    cv = Canvas(48, 16)
    cv.fill(bg)
    cv.draw(title(_('Prueba')), ink, y=2)
    for k, t in enumerate(cv.tiles()):
        g.write(o + (0x60 + k // 6 * 16 + k % 6) * 16, t)
    for n in range(10):
        cv = Canvas(16, 16)
        cv.fill(bg)
        cv.draw(title(str(n)), ink, x=3, y=2)
        for k, t in enumerate(cv.tiles()):
            g.write(o + (n % 8 * 2 + n // 8 * 32 + k // 2 * 16 + k % 2) * 16, t)
    for r in (0, 1):
        g.write(off(0x1E, 0x42F8) + r * 20 + 6, bytes([0x60 + i + r * 16 for i in range(6)] + [r * 16, r * 16 + 1]))
        g.rom.put(0x0B, (0x4B0A, 0x4B13)[r], bytes([0x4C + r * 0x20, 0x98]), '4898' if r == 0 else '6898')
    o = off(0x1F, 0x6388)
    cv = Canvas(112, 16)
    cv.fill(common([sum(get_tile(d[o + i * 16:], 0), []) for i in range(28)]))
    cv.draw(title(_('Exhibición')), ink, x=12, y=2)      # the row starts at column 3
    t = cv.tiles()
    for c in range(14):
        g.write(o + c * 32, t[c] + t[14 + c])


def congratulations(g):
    """8x16 sprites; the set goes to a free bank when the new packing is larger."""
    ts = Tileset(g, [(0x00, 'rle', 0x42, 0x782A, 0, code_site(0x0B, 0x70F0, 0x70FC))])
    for first, h, text, y in ((0, 32, _('¡Felicidades!'), 6), (64, 16, _('¡Qué lástima!'), 1)):
        cv = Canvas(80, h)
        cv.draw(title(text), 3, y=y, outline=1)
        t = cv.tiles()
        for i, data in enumerate(t):
            row, col = divmod(i, 10)
            ts.t[first + row // 2 * 32 + col * 2 + row % 2] = data
    ts.save()


SUBTITLE = 'Gran día de los deportes'


def spaced(text):
    """kerned() words with clear gaps between them."""
    words = [kerned(w) for w in text.split()]
    return [sum((w[y] + [0] * 4 for w in words), [])[:-4] for y in range(8)]


def title_art(cv, red):
    """Wordmark and subtitle for one title screen (indices: ink, accent, edge, paper)."""
    logo.wordmark(cv, small, LANG, 0, 1, 2, 3, int(red), .93 if red else 1.0)
    rows = fit(_(SUBTITLE), 118 if red else 106, small, spaced)
    if red:
        logo.subtitle(cv, rows, 11, 29, 122, 0, 3)
    else:
        logo.subtitle(cv, rows, 0, 33, 112, 0, 3)


def title_screen(g):
    for m, a0, a1, entry, top, badge, team in (
            (0x6A76, 0x533A, 0x6210, 0x4131, 0, (14, 6, 5, 3), _('Blanco')),
            (0x6726, 0x4000, 0x4F84, 0x4137, 11, (12, 8, 7, 3), _('Rojo'))):
        ts0 = Tileset(g, [(-128, 'rle', 0x47, a0, 0, ptr_site(8, entry))])
        ts1 = Tileset(g, [(0, 'rle', 0x47, a1, 0, ptr_site(8, entry + 3))])
        L = Labels(g, {0: ts0, 1: ts1}, {'m': (0x47, m, m + 360, 20, 18)})
        n = 5 if top else 6
        cv = L.canvas('m', 1, top, 18, n)
        cv.fill(3, 0, 0, cv.w, 40 if top else 34)
        cv.fill(3, 0, 32, cv.w if top else 116, None if top else 14)
        title_art(cv, bool(top))
        L.set('m', 1, top, 18, n, cv)
        for r in range(top, top + (5 if top else 4)):        # the whole logo uses the lettering palette
            for c in range(1, 19):
                L.at['m'][r * 20 + c] = L.at['m'][r * 20 + c] & 0xF8 | 3
        x, y, w, h = badge
        cv = L.canvas('m', x, y, w, h)
        badge_text(cv, team, top)
        L.set('m', x, y, w, h, cv)
        cv = L.canvas('m', 8, 16, 12, 1)                     # copyright line: publisher name in kanji
        bg = common(cv.px)
        ink = collections.Counter(v for r in cv.px for v in r if v != bg).most_common(1)[0][0]
        cv.fill(bg)
        cv.draw(small('Kodansha'), ink, x=8, y=0)
        cv.draw(small('NEP21'), ink, x=65, y=0)
        for x in (2, 59):
            cv.fill(ink, x, 4, 2, 2)
        L.set('m', 8, 16, 12, 1, cv)
        cv = Canvas(64, 16)
        cv.draw(small(_('Presiona')), 1, y=0, outline=2)
        cv.draw(small('START'), 1, y=8, outline=2)
        t = cv.tiles()
        for c in range(8):
            ts0.t[1000 + c * 2], ts0.t[1001 + c * 2] = t[c], t[8 + c]
        L.commit()


def badge_text(cv, team, red):
    if red:
        clean_cap(cv)
        cv.draw(title(team), 3, x=17, y=6, outline=0)
    else:
        cv.fill(3, 0, 0, 40, 22)
        cv.draw(fit(team, 38, title, tight), 0, x=1, y=5)


def clean_cap(cv):
    """Remove the kanji from the red cap, keeping the outline of the original silhouette."""
    outside, todo = set(), [(55, 2)]
    while todo:
        x, y = p = todo.pop()
        if p not in outside and 0 <= x < cv.w and 0 <= y < cv.h and cv.px[y][x]:
            outside.add(p)
            todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    near = lambda x, y, n: any((x + i, y + j) in outside for i in range(-n, n + 1) for j in range(-n, n + 1))
    for y in range(3, 22):
        for x in range(14 if y < 10 else 12 if y < 15 else 13, 54):
            if (x, y) not in outside:
                cv.px[y][x] = 0 if near(x, y, 1) else 1 if x > 30 and near(x, y, 3) else 2
    cv.fill(2, 2, 21, 48, 3)                            # brim, and a scrap of the old logo
    for y, x0, x1 in ((19, 12, 14), (20, 14, 16), (21, 16, 19), (22, 19, 50)):
        cv.fill(0, x0, y, x1 - x0, 1)                   # lower seam of the cap
    cv.fill(3, 21, 23, 33, 1)


def colour_only_notice(g):
    ts = Tileset(g, [(0x80, 'rle', 0x38, 0x42D0, 0, code_site(0x0B, 0x56BE, 0x56CD))])
    L = Labels(g, {0: ts, 1: ts}, {'m': (0x38, 0x4000, None, 20, 18)})
    cv = L.canvas('m', 1, 1, 18, 6)
    bg = cv.px[47][140]
    cv.fill(bg)
    logo.wordmark(cv, small, LANG, 0, 0, bg, bg, 0)
    cv.draw(small(_(SUBTITLE)), 0, y=36)
    L.set('m', 1, 1, 18, 6, cv)
    simple_label(L, 'm', 0, 9, 20, 7, _('Este cartucho es\nsolo para la consola\nGame Boy Color.'), dy=3, ink=0)
    L.commit()


# ---------------------------------------------------------------- fixed-width characters
# The postcard editor stores character codes. The codes keep their value and place on the
# keyboard; only their drawings change: hiragana -> lower case, katakana -> upper case.
KEYS = {'es': ['abcdetuvwx12345', 'fghijyz¿¡!678  ', 'klmnñáéíóú90.,:', "opqrsü'\"  (); -"],
        'en': ['abcdeuvwxy12345', 'fghijz.,!?678  ', "klmno'\"-~/90+%…", 'pqrst():  ♡♪; -']}
SIGNS = {'es': '¿¡', 'en': '"\''}                      # third page, instead of the Japanese quotes


def keyboard(g):
    """code -> character, read from the three keyboard pages of the original."""
    d, codes = g.rom.orig, {}
    for base, up in ((0x6200, False), (0x64D0, True)):
        for r, line in enumerate(KEYS[LANG]):
            cells = [2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18]
            for x, ch in zip(cells, line):
                c = d[off(0x4F, base) + (8 + 2 * r) * 20 + x]
                if d[off(0x4F, base) + 360 + (8 + 2 * r) * 20 + x] & 8 and c != 0x0F:
                    codes[c] = ch.upper() if up else ch
    last = ' '
    for c in range(0x40, 0xE0):           # voiced kana follow their plain form: same drawing
        last = codes.setdefault(c, last)
    codes.update({0x1A + i: chr(65 + i) for i in range(26)})
    codes.update({0x10 + i: str(i) for i in range(10)})
    codes.update({0x00: ' ', 0x34: ';', 0x35: ':', 0x36: ',', 0x37: '.', 0x39: '?', 0x3A: '!', 0x09: SIGNS[LANG][0], 0x0A: SIGNS[LANG][1]})
    return codes


def fixed(text, codes):
    """Encode text for the fixed-width drawer."""
    back = {}
    for c, ch in sorted(codes.items()):
        back.setdefault(ch, c)
    return bytes(back[c] for c in text)


def characters(g):
    d, codes = g.rom.orig, keyboard(g)
    for c, ch in codes.items():
        if ch.isdigit() and c < 0x20:
            continue                                         # the original digits stay
        cv = Canvas(8, 8)
        if ch != ' ':
            cv.draw(small(ch), 1)
        mask = [sum(v << (7 - x) for x, v in enumerate(r)) for r in cv.px]
        g.write(off(0x10, 0x5040) + c * 8, bytes(m ^ d[off(0x10, 0x5040) + y] for y, m in enumerate(mask)))
        for bank, base, flip in ((0x10, 0x4000, 0), (0x4F, 0x5200, 0x80)):   # 2bpp copies
            o = off(bank, base) + (c ^ flip) * 16
            blank, sample = (get_tile(d[off(bank, base) + (k ^ flip) * 16:], 0) for k in (0, 0x21))
            bg = blank[0][0]
            ink = collections.Counter(v for r in sample for v in r if v != bg).most_common(1)[0][0]
            g.write(o, pack([[ink if v else bg for v in r] for r in cv.px]))
    return codes


PRINTER = {'es': {0x7160: {4: ' Imprimiendo...'},
                  0x73A0: {1: '   Error  01', 4: ' La impresora ', 6: 'no tiene pilas'},
                  0x75E0: {1: '   Error  02', 3: 'Revisa que la ', 4: 'impresora esté', 5: 'encendida y   ',
                           6: 'conectada.    '},
                  0x7820: {1: '   Error  03', 4: ' Se atascó el ', 6: '    papel.    '},
                  0x7A60: {1: '   Error  04', 4: ' La impresora ', 6: 'tiene una falla'}},
           'en': {0x7160: {4: '  Printing...'},
                  0x73A0: {1: '   Error  01', 4: 'The printer is', 6: 'out of battery.'},
                  0x75E0: {1: '   Error  02', 3: 'Make sure the', 4: 'printer is on', 5: 'and the cable', 6: 'is connected.'},
                  0x7820: {1: '   Error  03', 4: ' The paper is', 6: '    jammed.'},
                  0x7A60: {1: '   Error  04', 4: 'The printer has', 6: '  a problem.'}}}
ALBUM = {'es': ('Foto     de', '    Ant.', 'Sig.'), 'en': ('Photo    of', '    Back', 'Next')}


def postcards(g):
    codes = characters(g)
    m = lambda base, y, x: off(0x4F, base) + y * 20 + x
    for old, new in (('71884b69', 'abc '), ('9aae9ab9', 'ABC '), ('50626543', ' OK '), ('1a1b1cc3', '123')):
        old, bank = bytes.fromhex(old), off(0x4F, 0x4000)     # page-switch buttons (two sets of maps)
        p = g.rom.orig.find(old, bank)
        while 0 <= p < bank + 0x4000:
            g.write(p, fixed(new, codes))
            p = g.rom.orig.find(old, p + 1)
    ts = Tileset(g, [(0x80, 'raw', 0x4F, 0x4800, 128, None)])
    for i, t in enumerate((_('Texto'), _('Cara'), _('Marco'), _('Impr.'), _('Salir'))):
        ids = [g.rom.orig[m(0x6200, y, i * 4 + x)] for y in (5, 6) for x in range(4)]
        px = [sum((get_tile(ts.t[c], 0)[y] for c in ids[r:r + 4]), []) for r in (0, 4) for y in range(8)]
        cv = Canvas(32, 16, px)
        bg = common(px)
        inner = [y for y in range(16) if len({v for v in cv.px[y][3:29]}) > 1]
        ink = collections.Counter(v for y in inner for v in cv.px[y][3:29] if v != bg).most_common(1)[0][0]
        cv.fill(bg, 2, inner[0], 28, inner[-1] - inner[0] + 1)
        cv.draw(fit(t, 27, small, kerned), ink, x=None, y=5, area=(2, 28))
        for c, data in zip(ids, cv.tiles()):
            ts.t[c] = data
    ts.save()
    for base, rows in PRINTER[LANG].items():
        for r in range(1, 8):
            t = rows.get(r, '').ljust(15)
            o = off(0x4F, base) + r * 32 + 3
            g.write(o, fixed(t, codes))
            g.write(o + 288, bytes([9] * 15))
    # photo album: "Photo NNN of NNN", then the two choices
    first = fixed(ALBUM[LANG][0], codes) + b'\xFF'
    second = fixed(ALBUM[LANG][1], codes) + b'\x01' + fixed(ALBUM[LANG][2], codes) + b'\xFF'
    assert len(first + second) <= 28                        # code follows
    g.rom.put(9, 0x5B7F, (first + second).ljust(28, b'\xFF'), '0000007d43')
    g.rom.put(9, 0x5BA5, (0x5B7F + len(first)).to_bytes(2, 'little'), '8e5b')
    g.rom.put(9, 0x5B66, b'\x0E', '02')
    g.rom.put(9, 0x5B77, b'\x07', '0a')
    # developer screens
    g.rom.put(5, 0x40D7, fixed({'es': 'Card Captors', 'en': 'Cardcaptor  '}[LANG], codes), '9a0fb8')
    return codes


FULL_NAMES = ['Sakura Kinomoto', 'Tomoyo Daidouji', 'Meiling Li', 'Shaoran Li', 'Chiharu Mihara', 'Takashi Yamazaki',
              'Rei Tachibana', 'Rika Sasaki', 'Naoko Yanagisawa', 'Touya Kinomoto', 'Yukito Tsukishiro',
              'Fujitaka Kinomoto', 'Sonomi Daidouji', 'Youko Nakagawa', 'Guardaespaldas']
LATIN = {'es': {14: 'GUARDAESPALDAS'}, 'en': {2: 'MEILING LI', 3: 'SYAORAN LI', 9: 'TOYA KINOMOTO'}}


def profiles(g):
    """128x32 name strip of each profile; the romanised line at the bottom changes only where LATIN says so."""
    d = g.rom.orig
    for n, name in enumerate(FULL_NAMES):
        p = off(0x0B, 0x5C70) + n * 3
        o = off(d[p + 2], d[p] | d[p + 1] << 8)
        for start, cols, h, y, text in ((0, 16, 32, 11, name), (0x400, 20, 16, 3, LATIN[LANG].get(n))):
            if not text:
                continue
            cv = g.strip(o + start, cols, h // 8, cols)
            bg = common(cv.px)
            ink = collections.Counter(v for r in cv.px for v in r if v != bg).most_common(1)[0][0]
            cv.fill(bg)
            cv.draw(fit(text, cv.w - 2, title), ink, y=y)
            g.put_strip(o + start, cv, cols, h // 8, cols)


def short_list(g):
    """Small three-event list (modes 06 and 26)."""
    ts = Tileset(g, [(-128, 'raw', 0x15, 0x5363, 320, None)])
    L = Labels(g, {0: ts, 1: ts}, {'m': (0x15, 0x6763, None, 20, 18)})
    simple_label(L, 'm', 0, 0, 20, 3, _('¡Elige una prueba!'), dy=5)
    for y, ev in ((5, 1), (8, 4), (11, 0)):
        simple_label(L, 'm', 2, y, 16, 2, EVENTS[ev], dy=2, align=1)
    L.commit()


def insert(rom, lang='es'):
    global LANG, LABELS, EVENTS, NAMES, STATS, FULL_NAMES
    LANG = lang
    if lang != 'es':
        path = os.path.join(HERE, '..', 'src', f'labels_{lang}.txt')
        rows = [l.rstrip('\n').replace('\\n', '\n').split(' = ') for l in open(path, encoding='utf-8')
                if l.strip() and l[0] != '#']
        LABELS = dict(rows)
        EVENTS, NAMES, STATS, FULL_NAMES = ([_(t) for t in x] for x in (EVENTS, NAMES, STATS, FULL_NAMES))
    g = Gfx(rom)
    for step in (hud, title_cards, insert_rules, menus, event_list, score, exhibition, victory, practice_again,
                 character_select, dance, team_lists, event_number, congratulations,
                 title_screen, colour_only_notice, postcards, profiles, short_list):
        step(g)
    g.flush()
