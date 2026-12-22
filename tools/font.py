"""Loads src/font.txt: proportional glyphs drawn as ASCII art ('#' = ink)."""


def load(path, height=8):
    """Return {char: (width, [row strings])}. Width includes the 1 px gap."""
    glyphs, name, rows = {}, None, []
    for line in open(path, encoding='utf-8').read().split('\n') + ['= end']:
        if line.startswith('= '):
            if name is not None:
                rows = (rows + [''] * height)[:height]
                w = max([len(r.rstrip()) for r in rows if r != '-'] + [0])
                glyphs[name] = (w + 1, [r.rstrip().replace('.', ' ').replace('-', ' ').ljust(w) for r in rows])
            name, rows = line[2:], []
        elif name is not None:
            rows.append(line)
    if 'SPACE' in glyphs:
        glyphs[' '] = (3, [''.ljust(2)] * height)
        del glyphs['SPACE']
    return glyphs


def width(glyphs, text):
    return sum(glyphs[c][0] for c in text)


def packed(glyph):
    """8 bytes, ink = 1, leftmost pixel in bit 7."""
    return bytes(int(''.join('1' if c == '#' else '0' for c in r[:8]).ljust(8, '0'), 2) for r in glyph[1])
