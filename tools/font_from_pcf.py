#!/usr/bin/env python3
"""Regenerate font/font8x12.txt from the X11 "Misc Fixed" 8x13 Bold bitmap font (public domain).

  font_from_pcf.py [PCF] [OUT]     defaults: /usr/share/fonts/misc/8x13B.pcf.gz -> font/font8x12.txt

Glyphs keep their pixels; each is placed so the baseline is row 9, with rows above the cap height and below the
2 descender rows squeezed out (repeated stem rows go first). '~' and the ellipsis (0x7F) are drawn here by hand.
"""
import gzip, io, os, sys
from PIL import PcfFontFile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else '/usr/share/fonts/misc/8x13B.pcf.gz'
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'font', 'font8x12.txt')
BLANK = [0] * 8

HAND = {   # hand-drawn glyphs: {row: pixels}
    '~': {4: '.###..##', 5: '##.####.'},
    0x7F: {8: '##.##.##', 9: '##.##.##'},   # ellipsis
}


def squeeze(rows, n):
    rows = list(rows)
    while len(rows) > n:
        dup = [i for i in range(1, len(rows)) if rows[i] == rows[i - 1] and any(rows[i])]
        del rows[dup[len(dup) // 2] if dup else len(rows) // 2]
    return rows


def convert(path):
    f = PcfFontFile.PcfFontFile(io.BytesIO(gzip.open(path).read()))
    width = max(e[0][0] for e in f.glyph[0x20:0x7F] if e)
    pad = (8 - width) // 2
    out = {}
    for code in range(0x20, 0x7F):
        e = f.glyph[code]
        if e is None:
            out[code] = [BLANK] * 12; continue
        _, (x0, y0, _, _), _, im = e
        ink = {(x0 + x + pad, y0 + y) for y in range(im.size[1]) for x in range(im.size[0]) if im.getpixel((x, y))}
        ys = [y for _, y in ink] or [0]
        row = lambda y: [1 if (x, y) in ink else 0 for x in range(8)]
        up = [row(y) for y in range(min(ys + [0]), 0)]      # above the baseline (y < 0)
        dn = [row(y) for y in range(0, max(ys + [0]) + 1)]  # baseline and below
        up = squeeze(up, 9)
        out[code] = [BLANK] * (10 - len(up)) + up + (squeeze(dn, 2) + [BLANK] * 2)[:2]
    for k, rows in HAND.items():
        g = [BLANK] * 12
        for y, s in rows.items(): g[y] = [1 if c == '#' else 0 for c in s]
        out[ord(k) if isinstance(k, str) else k] = g
    return out


def main():
    g = convert(SRC)
    lines = ['# 8x12 font for the Macross ELS English patch: X11 "Misc Fixed" 8x13 Bold (public domain),',
             '# fitted to 8x12 by tools/font_from_pcf.py.',
             '# Each glyph: a line "== c" (the character, or hex code like 0x20), then 12 rows of 8 columns.',
             "# '#' = ink, '.' = blank. Rows: 0 top margin, 9 baseline row, 10-11 descenders."]
    for c in range(0x20, 0x80):
        lines.append('== ' + (hex(c) if c in (0x20, 0x7F) else chr(c)))
        lines += [''.join('#' if p else '.' for p in r) for r in g[c]]
    open(OUT, 'w').write('\n'.join(lines) + '\n')
    print('wrote', OUT)


if __name__ == '__main__':
    main()
