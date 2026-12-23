"""Title wordmark: original brush lettering described as curves and rasterised at build time.

Each stroke is a list of (x, y, radius) points joined by a smooth curve. This is our own design,
not a copy of the official logo.
"""
import math

# letter -> (advance, strokes); baseline y = 25, x-height y = 11
LETTERS = {
    'S': (18, [[(16.5, 6.5, 1.2), (14.5, 3.3, 2.0), (9.5, 2.6, 2.5), (5.2, 5.6, 2.8), (6.4, 10.4, 2.9), (11.6, 13.4, 3.0),
                (14.6, 17.8, 3.0), (12, 22.8, 2.8), (6.2, 24.2, 2.3), (1.6, 21, 1.4), (2.6, 17.8, 0.9)]]),
    'a': (14.5, [[(11.4, 13.4, 2.0), (7.4, 12.2, 2.1), (3.4, 15.4, 2.4), (3.2, 20.4, 2.5), (6.4, 23.4, 2.3), (9.8, 20.8, 1.9),
                  (11.6, 16.4, 2.0)],
                 [(11.9, 12.6, 2.1), (11.3, 17, 2.4), (11.5, 21.4, 2.4), (13.4, 23.6, 1.7), (15.6, 22.2, 1.0)]]),
    'k': (14.5, [[(4.6, 2.2, 1.9), (4.2, 8, 2.5), (3.7, 16, 2.5), (3.4, 23.2, 2.5)],
                 [(12.6, 11.6, 2.1), (9, 14.4, 2.0), (4.4, 17.4, 1.7)],
                 [(6.6, 16.2, 2.0), (9.4, 20, 2.4), (12.2, 23.2, 2.3), (15.2, 22.6, 1.1)]]),
    'u': (15, [[(3.2, 12.6, 2.3), (2.9, 17.4, 2.4), (4.2, 22.2, 2.4), (7.6, 23, 2.1), (10.6, 19.6, 1.9), (11.8, 15, 2.0)],
               [(12.2, 12.6, 2.2), (11.7, 17.4, 2.4), (12, 21.8, 2.4), (14, 23.6, 1.6), (16, 22.4, 1.0)]]),
    'r': (11, [[(3.6, 12.6, 2.2), (3.6, 18, 2.5), (3.4, 23.2, 2.5)],
               [(3.8, 17.6, 1.7), (6.2, 13.6, 2.0), (9.6, 12.6, 2.3)]]),
}


def curve(points, step=0.1):
    """Catmull-Rom interpolation of (x, y, r)."""
    p = [points[0]] + points + [points[-1]]
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        n = max(2, int((abs(c[0] - b[0]) + abs(c[1] - b[1])) / step))
        for k in range(n + 1):
            t = k / n
            yield tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                               + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(3))


def script(word, height=1.0, width=1.0, weight=1.0):
    """Set of ink pixels."""
    out, x0 = set(), 0
    for ch in word:
        adv, strokes = LETTERS[ch]
        for s in strokes:
            for x, y, r in curve(s):
                x, y, r = (x0 + x) * width, y * height, r * weight
                for yy in range(int(y - r) - 1, int(y + r) + 2):
                    for xx in range(int(x - r) - 1, int(x + r) + 2):
                        if (xx + .5 - x) ** 2 + (yy + .5 - y) ** 2 <= r * r:
                            out.add((xx, yy))
        x0 += adv
    return out


ROUND = [(x, y) for x in (-1, 0, 1) for y in (-1, 0, 1)]
PLUS = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]
grow = lambda s, k=ROUND: {(x + a, y + b) for x, y in s for a, b in k}
move = lambda s, dx, dy: {(x + dx, y + dy) for x, y in s}
shrink = lambda s: {(x, y) for x, y in s if all((x + a, y + b) in s for a, b in PLUS)}

PETAL = {(1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2)}


def disc(x, y, r):
    return {(i, j) for i in range(int(x - r) - 1, int(x + r) + 2) for j in range(int(y - r) - 1, int(y + r) + 2)
            if (i - x) ** 2 + (j - y) ** 2 <= r * r}


def blossom(x, y, size, turn=0):
    """(petals, heart) of a five-petal cherry blossom centred on x, y."""
    petals, cuts = disc(x, y, size * .5), set()
    for k in range(5):
        a = math.radians(-90 + turn + 72 * k)
        petals |= disc(x + math.cos(a) * size * .62, y + math.sin(a) * size * .62, size * .42)
        cuts |= disc(x + math.cos(a) * size * 1.06, y + math.sin(a) * size * 1.06, .75)
    return petals - cuts, disc(x, y, size * .24)


def paint(cv, pixels, colour):
    for x, y in pixels:
        if 0 <= x < cv.w and 0 <= y < cv.h:
            cv.px[y][x] = colour


def ribbon(x, y, w, h=11, left=True, right=True):
    """Band with swallow tails."""
    out = set()
    for j in range(h):
        cut = min(j, h - 1 - j)
        out |= {(i, y + j) for i in range(x + (cut if left else 0), x + w - (cut if right else 0))}
    return out


def pill(x, y, w, h):
    cut = {0: 3, 1: 1, 2: 1}
    return {(i, y + j) for j in range(h) for e in [cut.get(min(j, h - 1 - j), 0)] for i in range(x + e, x + w - e)}


def wordmark(cv, text, lang, ink, accent, edge, paper, flower, height=1.0):
    """'Sakura' plus a ribbon with the rest of the title. text(string) -> pixel rows."""
    label = text({'es': 'CARD CAPTORS', 'en': 'Cardcaptor'}[lang])
    lw = len(label[0])
    if lang == 'es':                                   # wide letters, ribbon behind the k
        big = move(script('Sakura', height, 1.3, .92), 3, 2)
        rx, ry, rw, tx = 58, 0, 86, 75
        flowers, petals = [(133, 20, 7, 0)], [(123, 12), (140, 11), (140, 26)]
    else:                                              # ribbon first, tucked behind the S
        big = script('Sakura', height, 1.0, .9)
        sx = cv.w - max(x for x, _ in big) - 4
        big = move(big, sx, 1)
        rx, ry, rw, tx = 0, 15, sx + 9, sx - lw - 3
        flowers, petals = [(36, 7, 7, 0), (15, 8, 5, 20)], [(24, 3), (4, 3), (46, 1), (2, 26), (30, 26)]
    paint(cv, ribbon(rx, ry, rw, 10, lang == 'en', lang == 'es'), accent)
    for j, row in enumerate(label):
        for i, v in enumerate(row):
            if v:
                cv.px[ry + 1 + j][tx + i] = paper
    for x, y in petals:
        paint(cv, move(PETAL, x, y), flower)
    for f in flowers:
        for pixels, colour in zip(blossom(*f), (flower, edge)):
            paint(cv, pixels, colour)
    rim = grow(big)
    shade = rim | move(rim, 1, 1)
    paint(cv, grow(shade, PLUS), paper)
    paint(cv, shade, accent)
    paint(cv, rim, edge)
    paint(cv, big, ink)
    core = shrink(big)
    top = min(y for _, y in big)
    shine = {(x, y) for x, y in core if (x - 1, y - 1) not in core and (x, y - 1) not in core}
    paint(cv, {p for p in shine if (p[1] - top) % 12 < 6}, paper)


def subtitle(cv, rows, x, y, w, fill, paper):
    """Text on a rounded label."""
    paint(cv, pill(x, y, w, 11), fill)
    x += (w - len(rows[0])) // 2
    paint(cv, {(x + i, y + 2 + j) for j, r in enumerate(rows) for i, v in enumerate(r) if v}, paper)
