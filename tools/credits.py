"""English staff roll: gfx/credits.tsv -> glyph sheets EARTH.MPD 987-990 plus the CEL/BGD tile map in DATA.MPD.

    python -X utf8 tools/credits.py [PNG]   check that it fits; draw the whole roll to PNG
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import extract
import gfx

PAGES = range(987, 991)
LEFT, WIDTH = 2, 36  # letters of 8 px: x16..304, as wide as the Japanese plus one tile


def lines():
    """[(row, column, text)]"""
    out, taken = [], set()

    def put(row, column, text):
        if row in taken or not 0 <= row < 225 or column < 0 or column + len(text) > WIDTH:
            raise ValueError(f"credits.tsv: row {row} is taken or too wide: {text!r}")
        out.append((row, LEFT + column, text))

    for line in (gfx.GFX / "credits.tsv").read_text(encoding="utf8").splitlines():
        if line.startswith("#"):
            continue
        row, indent, role, name = (line + "\t").split("\t")[:4]
        row, at = int(row), (WIDTH - len(role)) // 2 if indent == "c" else int(indent)
        below = bool(name and role) and at + len(role) + 1 + len(name) > WIDTH
        if role:
            put(row, at, role)
        if name:
            put(row + below, WIDTH - len(name), name)
        taken |= {row, row + below}
    return out


def roll():
    """The whole roll as grey levels, 225 rows of 16 px."""
    image = Image.new("L", (320, 225 * 16))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(gfx.ROOT / "fonts/LiberationMono-Bold.ttf"), 13)
    for row, column, text in lines():
        for i, c in enumerate(text):  # one letter per 8 px cell keeps the tiles reusable
            draw.text(((column + i) * 8 + 4, row * 16 + 12), c, 255, font, anchor="ms")
    return np.array(image)


def apply(earth, data):
    level = roll()
    tiles, ids = {bytes(256): 0}, []
    for y in range(225):
        row = []
        for x in range(20):
            tile = level[y * 16:y * 16 + 16, x * 16:x * 16 + 16].tobytes()
            row.append(tiles.setdefault(tile, len(tiles)))
        ids.append(row)
    if len(tiles) > 1024:
        raise ValueError(f"credits.tsv needs {len(tiles)} tiles, 1024 fit")
    sheet = np.zeros((1024, 16, 16), np.uint8)
    for tile, i in tiles.items():
        sheet[i] = np.frombuffer(tile, np.uint8).reshape(16, 16)
    for page, slot in enumerate(PAGES):
        tim = gfx.load(earth, slot)
        grey = tim.cluts[0][:, 0]
        near = np.abs(np.arange(256)[:, None] - grey[None]).argmin(1)  # 0 -> index 0, the transparent one
        tim.index = near[sheet[page * 256:page * 256 + 256].reshape(16, 16, 16, 16).swapaxes(1, 2).reshape(256, 256)]
        gfx.store(earth, tim)
    chunks = extract.credit_chunks(ids)
    data[3 * extract.CHUNK:3 * extract.CHUNK + len(chunks)] = chunks
    return len(tiles)


def main():
    earth = bytearray(gfx.original())
    data = bytearray((gfx.ROOT / "work/disc/tree/DATA.MPD").read_bytes())
    print(f"credits: {len(lines())} lines, {apply(earth, data)} of 1024 tiles")
    if len(sys.argv) > 1:
        pages = [gfx.Picture(earth, str(s)).rgb for s in PAGES]
        out = np.zeros((225 * 16, 320, 3), np.uint8)
        for y, row in enumerate(extract.credit_rows(data)):
            for x, c in enumerate(row):
                u, v = c % 16 * 16, c // 16 % 16 * 16
                out[y * 16:y * 16 + 16, x * 16:x * 16 + 16] = pages[c // 256][v:v + 16, u:u + 16]
        Image.fromarray(out).save(sys.argv[1])


if __name__ == "__main__":
    main()
