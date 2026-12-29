"""Show words using a glyph, e.g. python -X utf8 tools/glyph_context.py 744 4a 440d."""
import argparse
from collections import Counter, defaultdict
from struct import iter_unpack

import extract as ex


def compare_tiles(font):
    """Suggest shared kanji by squared distance between 4bpp TIM cells."""
    import numpy as np

    earth = (ex.build.DISC / "tree/EARTH.MPD").read_bytes()

    def cells(slot):
        raw = np.frombuffer(earth, dtype=np.uint8, count=32768, offset=slot*67584+552)
        pixels = np.stack([raw % 16, raw // 16], 1).reshape(16, 16, 256)
        grid = pixels[:, :, :252].reshape(16, 16, 21, 12)
        return grid.transpose(0, 2, 1, 3).reshape(336, -1).astype("f")

    base = np.vstack([cells(i) for i in range(736, 741)])
    other = cells(font)
    distance = (other**2).sum(1)[:, None] + (base**2).sum(1) - 2*other@base.T
    chars = "".join(ex.codec(736).dec.values())
    for row in range(16):
        print("".join(chars[d.argmin()] if d.min() < 470 else "?"
                      for d in distance[row*21:row*21+21]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", help="736, 742..746, legacy, title or exe")
    parser.add_argument("prefix", nargs="+", help="hex prefix or 'compare' for TIM matching")
    args = parser.parse_args()
    font = int(args.font) if args.font.isdecimal() else args.font
    if font not in (736, *ex.FONTS, "legacy", "title", "exe"):
        parser.error("unknown font")
    if args.prefix == ["compare"] and font in ex.FONTS:
        return compare_tiles(font)
    prefixes = tuple(p.lower() for p in args.prefix)
    table = ex.codec(font)
    glyphs = {int.from_bytes(k, "little"): v for k, v in table.dec.items()}
    near = defaultdict(Counter)
    for row in ex.extract(ex.build.DISC / "tree"):
        if row.font != font:
            continue
        raw = row.encode()[4 if row.kind == "static" else 0:]
        codes = [word for word, in iter_unpack("<H", raw)]
        chars = [glyphs.get(w, "|") for w in codes]
        for i, word in enumerate(codes):
            if word not in glyphs or not f"{word:04x}".startswith(prefixes):
                continue
            left = "".join(chars[max(0, i-4):i])
            right = "".join(chars[i+1:i+5])
            near[word][left + "/" + right] += 1
    for word, contexts in sorted(near.items()):
        print(f"{word:04x} {glyphs[word]} {contexts.total():4}",
              " ".join(key for key, _ in contexts.most_common(4)))


if __name__ == "__main__":
    main()
