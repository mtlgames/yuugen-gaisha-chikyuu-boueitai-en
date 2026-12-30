"""Timed captions over MOVIE.STR: gfx/movie.tsv.

    python -X utf8 tools/movie.py                                  check: every caption fits, is readable, covers no other
    python -X utf8 tools/movie.py frames MOVIE FOLDER              decode the original stream to FOLDER/0001.png.. (ffmpeg)
    python -X utf8 tools/movie.py preview MOVIE FOLDER OUT.mp4     the captions on those frames, at playback speed
"""
import subprocess
import sys
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path
from struct import unpack_from

import numpy as np
from PIL import Image

import gfx
import latin

FPS = 12         # docs/re/graphics.md, section 2
SECOND = FPS     # shortest time on screen
SPEED = 17       # letters a second, for each caption on its own
ROW, LETTER = 14, 6
FLAGS = ("", "gloss", "credit", "logo")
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
    grey: int = 0  # ink of one fade step of a logo card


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
            if len(c) != 8 or c[7] not in FLAGS:
                raise ValueError(f"movie.tsv:{n}: {line!r}")
            out.append(Caption(int(c[0]), int(c[1]), int(c[2]), tuple(map(int, c[3].split(","))), c[4], c[5].split(" / "), *c[6:]))
    return out


def joined(caps):
    """Rows that carry the same text on at the same place (the box grows with the Japanese to cover) are one caption."""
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
        if max(map(len, c.rows)) * LETTER > w or len(c.rows) * ROW > h:
            bad.append(f"movie {c.movie}, {c.first}: {' / '.join(c.rows)!r} doesn't fit {w}x{h}")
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


def frames(movie, folder):
    """Decode a stream to 0001.png..; the number is the one in the sector header."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    data = (gfx.ROOT / "work/disc/tree/MOVIE.STR").read_bytes()
    exe = (gfx.ROOT / "work/disc/tree/SLPS_020.24").read_bytes()
    starts = [unpack_from("<I", exe, 0x8009AA14 - 0x8000F800 + 12 * i)[0] for i in range(7)] + [len(data) // 2336]
    head = b"\0" + b"\xff" * 10 + b"\0" + b"\0\x02\0\x02"  # ffmpeg wants whole raw sectors
    raw = folder / "stream.raw"
    raw.write_bytes(b"".join(head + data[i * 2336:i * 2336 + 2336] for i in range(starts[movie], starts[movie + 1])))
    code = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", str(raw), "-map", "0:v", "-fps_mode", "passthrough",
                           str(folder / "%04d.png")]).returncode
    raw.unlink()
    return code


def draw(frame, c):
    """Text in the game font: from the top of the box when aligned left (panels), else in the middle."""
    x, y, w, h = c.box
    if c.flag == "logo":
        ink, seal = logo()
        frame[:] = 255
        frame[ink] = c.grey
        frame[seal] = (240, c.grey, c.grey)
        return
    if c.flag != "gloss":
        frame[y:y + h, x:x + w] = 16
    top = y if c.align == "l" else y + (h - len(c.rows) * ROW) // 2
    for i, row in enumerate(c.rows):
        wide = len(row) * LETTER
        left = x + {"l": 2 if wide + 2 <= w else 0, "c": (w - wide) // 2, "r": w - wide}[c.align]
        ink = np.zeros((ROW, wide), bool)
        for j, letter in enumerate(row):
            for k, column in enumerate(bytes.fromhex(latin.GLYPHS[ord(letter) - 32])):
                for line, bit in enumerate((0, 1, 1, 2, 3, 4, 4, 5, 5, 6)):
                    ink[line + 2, j * LETTER + k] = column >> bit & 1
        if c.flag == "gloss":  # over the picture: a dark edge keeps it legible
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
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
        draw(label, Caption(movie, first, after - 1, (0, 0, 320, ROW), "l", [f"{first}-{after - 1}"], "", ""))
        out += [label, overlay(np.full((240, 320, 3), (255, 0, 255), np.uint8), caps, first)]
    return np.concatenate(out)


def preview(movie, folder, out):
    caps = [c for c in captions() if c.movie == movie]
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
        sys.exit(frames(int(sys.argv[2]), sys.argv[3]))
    if sys.argv[1:2] == ["preview"]:
        sys.exit(preview(int(sys.argv[2]), sys.argv[3], sys.argv[4]))
    found = problems(captions())
    print("\n".join(found) or f"{len(captions())} captions fit and can be read")
    sys.exit(1 if found else 0)
