"""Timed captions of MOVIE.STR: gfx/movie.tsv. Subtitles, credits and the poster's panels are painted into the film
(tools/film.py); glosses and the logo card are drawn over it while it plays (tools/movie_hook.asm).

    python -X utf8 tools/movie.py                                  check: every caption fits, is readable, covers no other
    python -X utf8 tools/movie.py frames MOVIE FOLDER [STR]        decode a stream to FOLDER/0001.png.. (ffmpeg); STR: the
                                                                   original, or work/stage/tree/MOVIE.STR after a build
    python -X utf8 tools/movie.py preview MOVIE FOLDER OUT.mp4     built frames with what the game draws over them
"""
import subprocess
import sys
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path
from struct import unpack_from

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import gfx
import latin

FPS = 12         # docs/re/graphics.md, section 2
SECOND = FPS     # shortest time on screen
SPEED = 17       # letters a second, for each caption on its own
ROW, LETTER = 14, 6
FLAGS = ("", "gloss", "credit", "logo", "blur", "paper")
RUNTIME = ("gloss", "logo")  # drawn by the game; the rest is in the film
INSET = 4                    # from the side of the box to painted letters: room for their outline
# "logo": the whole frame becomes a white card with the English brush logo of the title screen, over the Japanese
# calligraphy. Ink grey by frame of movie 0, measured on the film: it fades in with the Japanese, and fades out to
# white over the frames where the film cross-fades to the next shot. Frames not listed are full black.
LOGO_INK = {301: 231, 302: 206, 303: 183, 304: 158, 305: 134, 306: 110, 307: 110, 308: 86, 309: 62, 310: 38,
            322: 35, 323: 68, 324: 103, 325: 137, 326: 174, 327: 210}
INK = 14


@dataclass
class Caption:
    movie: int
    first: int
    last: int
    box: tuple
    align: str
    rows: list
    jp: str
    flag: str
    sizes: str = "16"  # font size of each row of painted text, the last one repeats; "n": the narrow font
    grey: int = 0  # ink of one fade step of a logo card


def lines(c):
    """[(text, font, left, top, row height)] of a painted caption."""
    x, y, w, h = c.box
    sizes = c.sizes.split(",")
    sizes += sizes[-1:] * (len(c.rows) - len(sizes))
    pixels = [int(s.rstrip("n")) for s in sizes]
    # on paper the rows are set solid from the top; over the film they have air and stand in the middle of the box
    high = [p if c.flag == "paper" else round(p * 1.3) for p in pixels]
    top, out = y if c.flag == "paper" else y + (h - sum(high)) // 2, []
    inset = 0 if c.flag == "paper" else INSET
    for text, size, p, r in zip(c.rows, sizes, pixels, high):
        font = ImageFont.truetype(str(gfx.ROOT / f"fonts/LiberationSans{'Narrow' * size.endswith('n')}-Bold.ttf"), p)
        wide = round(font.getlength(text))
        out.append((text, font, x + {"l": inset, "c": (w - wide) // 2, "r": w - inset - wide}[c.align], top, r))
        top += r
    return out


def letters(c, blur=0):
    """(ink, edge) coverage 0..1 of a painted caption: letters, and the dark outline with its soft shadow under them."""
    ink, edge = Image.new("L", (320, 240)), Image.new("L", (320, 240))
    for text, font, left, top, high in lines(c):
        at = left, top + high // 2 + round(font.size * .36)  # capitals are .72 of the size
        ImageDraw.Draw(ink).text(at, text, 255, font, "ls")
        ImageDraw.Draw(edge).text(at, text, 255, font, "ls", stroke_width=1.5)
    if c.flag == "paper":
        edge.paste(0, (0, 0, 320, 240))
    shadow = np.asarray(edge.filter(ImageFilter.GaussianBlur(1.5 + blur))) / 255
    ink, edge = (np.asarray(p.filter(ImageFilter.GaussianBlur(blur)) if blur else p) / 255 for p in (ink, edge))
    return ink, np.maximum(edge, shadow * .7)


@cache
def logo():
    """(ink, seal) masks of the card, from the redrawn title picture (gfx/logo.tsv)."""
    earth = bytearray(gfx.original())
    gfx.edit(earth, "logo")
    art = gfx.Picture(earth, "927+928").rgb[:192, :320].astype(int)  # below: the copyright lines
    seal = (art[..., 0] - art[..., 1] > 60) & (art[..., 1] < 170)
    ink = (art.max(-1) < 128) & ~seal
    out = np.zeros((2, 240, 320), bool)
    out[:, 16:208] = ink, seal  # centred where the Japanese stands
    return out[0], out[1]


def steps(caps):
    """What the build draws: a logo card becomes one caption for each run of frames with the same ink."""
    out = []
    for c in caps:
        if c.flag != "logo":
            out.append(c)
            continue
        for n in range(c.first, c.last + 1):
            grey = LOGO_INK.get(n, INK)
            if out and out[-1].grey == grey and out[-1].last == n - 1:
                out[-1].last = n
            else:
                out.append(replace(c, first=n, last=n, grey=grey))
    return out


def captions():
    out = []
    for n, line in enumerate((gfx.GFX / "movie.tsv").read_text(encoding="utf8").splitlines(), 1):
        if line.strip() and not line.startswith("#"):
            c = line.split("\t")
            c += [""] * (len(c) == 7)
            if len(c) not in (8, 9) or c[7] not in FLAGS:
                raise ValueError(f"movie.tsv:{n}: {line!r}")
            out.append(Caption(int(c[0]), int(c[1]), int(c[2]), tuple(map(int, c[3].split(","))), c[4], c[5].split(" / "), *c[6:]))
    return out


def painted(caps):
    return [c for c in caps if c.flag not in RUNTIME]


def runtime(caps):
    return [c for c in caps if c.flag in RUNTIME]


def joined(caps):
    """Rows that carry the same text on at the same place are one caption."""
    out = []
    for c in sorted(caps, key=lambda c: (c.movie, c.first)):
        same = next((o for o in out if (o.movie, o.last + 1, o.box[:2], o.rows) == (c.movie, c.first, c.box[:2], c.rows)), None)
        if same:
            same.last = c.last
        else:
            out.append(Caption(**vars(c)))
    return out


def problems(caps):
    bad = []
    for c in caps:
        x, y, w, h = c.box
        if x < 0 or y < 0 or x + w > 320 or y + h > 240:
            bad.append(f"movie {c.movie}, {c.first}: the box leaves the screen")
        if c.flag in RUNTIME:
            fits = max(map(len, c.rows)) * LETTER <= w and len(c.rows) * ROW <= h
        else:
            inset, rows = 0 if c.flag == "paper" else INSET, lines(c)
            fits = max(font.getlength(text) for text, font, *_ in rows) <= w - 2 * inset and sum(r[-1] for r in rows) <= h
        if not fits:
            bad.append(f"movie {c.movie}, {c.first}: {' / '.join(c.rows)!r} doesn't fit {w}x{h}")
    # a panel's box is the Japanese to clean away; only its text can run into another caption
    caps = [replace(c, box=(*c.box[:3], sum(r[-1] for r in lines(c)))) if c.flag == "paper" else c for c in caps]
    for i, a in enumerate(caps):
        for b in caps[i + 1:]:
            if a.movie == b.movie and a.first <= b.last and b.first <= a.last and all(
                    a.box[k] < b.box[k] + b.box[k + 2] and b.box[k] < a.box[k] + a.box[k + 2] for k in (0, 1)):
                bad.append(f"movie {a.movie}: {a.rows[0]!r} and {b.rows[0]!r} overlap from frame {max(a.first, b.first)}")
    whole = joined(caps)
    for c in whole:
        frames, letters = c.last - c.first + 1, len(" ".join(c.rows))
        if frames < SECOND or c.flag != "credit" and letters * FPS > SPEED * frames:
            bad.append(f"movie {c.movie}, {c.first}: {letters} letters in {frames / FPS:.2f} s: {c.rows[0]!r}")
    # one reader: everything that comes and goes inside a stretch of film has to be read in that stretch
    for m in sorted({c.movie for c in whole}):
        read = [c for c in whole if c.movie == m and c.flag != "credit"]
        for first in sorted({c.first for c in read}):
            for last in sorted({c.last for c in read}):
                inside = [c for c in read if first <= c.first and c.last <= last]
                letters = sum(len(" ".join(c.rows)) for c in inside)
                if len(inside) > 1 and letters * FPS > SPEED * (last - first + 1):
                    bad.append(f"movie {m}, {first}-{last}: {letters} letters together in {(last - first + 1) / FPS:.2f} s")
    return bad


def streams(data):
    """First sector of each movie, and the end."""
    exe = (gfx.ROOT / "work/disc/tree/SLPS_020.24").read_bytes()
    return [unpack_from("<I", exe, 0x8009AA14 - 0x8000F800 + 12 * i)[0] for i in range(7)] + [len(data) // 2336]


def frames(movie, folder, source=gfx.ROOT / "work/disc/tree/MOVIE.STR"):
    """Decode a stream to 0001.png..; the number is the one in the sector header."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    data = Path(source).read_bytes()
    starts = streams(data)
    head = b"\0" + b"\xff" * 10 + b"\0" + b"\0\x02\0\x02"  # ffmpeg wants whole raw sectors
    raw = folder / "stream.raw"
    raw.write_bytes(b"".join(head + data[i * 2336:i * 2336 + 2336] for i in range(starts[movie], starts[movie + 1])))
    code = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", str(raw), "-map", "0:v", "-fps_mode", "passthrough",
                           str(folder / "%04d.png")]).returncode
    raw.unlink()
    return code


def draw(frame, c):
    """A runtime caption as the game draws it (a gloss in the game font), or the letters film.py paints."""
    x, y, w, h = c.box
    if c.flag == "logo":
        ink, seal = logo()
        frame[:] = 255
        frame[ink] = c.grey
        frame[seal] = (240, c.grey, c.grey)
        return
    if c.flag != "gloss":
        ink, edge = (a[..., None] for a in letters(c))
        frame[:] = np.rint(frame * (1 - edge) * (1 - ink) + ink * (0 if c.flag == "paper" else 255))
        return
    top = y if c.align == "l" else y + (h - len(c.rows) * ROW) // 2
    for i, row in enumerate(c.rows):
        wide = len(row) * LETTER
        left = x + {"l": 2 if wide + 2 <= w else 0, "c": (w - wide) // 2, "r": w - wide}[c.align]
        ink = np.zeros((ROW, wide), bool)
        for j, letter in enumerate(row):
            for k, column in enumerate(latin.columns(letter)):
                for line in range(ROW - 1):
                    ink[line + 1, j * LETTER + k] = column >> line & 1
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):  # a dark edge
            ys, xs = np.nonzero(ink)
            frame[(ys + top + i * ROW + dy).clip(0, 239), (xs + left + dx).clip(0, 319)] = 0
        frame[top + i * ROW:top + i * ROW + ROW, left:left + wide][ink] = 255


def overlay(frame, caps, n):
    """Every caption of one movie that is up at frame n. The preview and the review sheet both draw through this."""
    for c in steps(caps):
        if c.first <= n <= c.last:
            draw(frame, c)
    return frame


def sheet(movie):
    """What the captions put on screen: each stretch of frames that looks the same, under its frame numbers.
    Magenta is where the film shows through."""
    caps = [c for c in captions() if c.movie == movie]
    edges = sorted({e for c in steps(caps) for e in (c.first, c.last + 1)})
    out = []
    for first, after in zip(edges, edges[1:]):
        label = np.zeros((ROW, 320, 3), np.uint8)
        draw(label, Caption(movie, first, after - 1, (0, 0, 320, ROW), "l", [f"{first}-{after - 1}"], "", "gloss"))
        out += [label, overlay(np.full((240, 320, 3), (255, 0, 255), np.uint8), caps, first)]
    return np.concatenate(out)


def preview(movie, folder, out):
    caps = runtime(c for c in captions() if c.movie == movie)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "320x240", "-r", str(FPS),
                          "-i", "-", "-vf", "scale=960:720:flags=neighbor", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for n, path in enumerate(sorted(Path(folder).glob("*.png")), 1):
        frame = np.array(Image.open(path).convert("RGB"))
        p.stdin.write(overlay(frame, caps, n).tobytes())
    p.stdin.close()
    return p.wait()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["frames"]:
        sys.exit(frames(int(sys.argv[2]), *sys.argv[3:]))
    if sys.argv[1:2] == ["preview"]:
        sys.exit(preview(int(sys.argv[2]), sys.argv[3], sys.argv[4]))
    found = problems(captions())
    print("\n".join(found) or f"{len(captions())} captions fit and can be read")
    sys.exit(1 if found else 0)
