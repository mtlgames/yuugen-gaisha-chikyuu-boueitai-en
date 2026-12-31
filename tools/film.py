"""The painted captions of gfx/movie.tsv, in the film itself: takes the burned-in Japanese out of each frame of MOVIE.STR
and sets the English in its place, with the same outline, fades and blur-ins.

    python -X utf8 tools/film.py MOVIE FIRST LAST [STEP] OUT.png    contact sheet of painted frames (original above)
"""
import os
import sys
from functools import cache
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image

import gfx
import mdec
import movie

ORIGINAL = gfx.ROOT / "work/disc/tree/MOVIE.STR"
BLUR = {1: (8, 3.5), 2: (5, 1.6)}  # frames from the end of a "blur" caption -> (how far the Japanese spreads, English sigma)
SPREAD = 3                         # the outline and the coding noise around the Japanese strokes


@cache
def source():
    data = ORIGINAL.read_bytes()
    starts = movie.streams(data)
    return data, [mdec.sectors(data, a, b) for a, b in zip(starts, starts[1:])]


@cache
def captions():
    return movie.painted(movie.captions())


def up(planes):
    """(240, 320, 3) in Y Cb Cr, whole numbers."""
    y, cb, cr = planes
    return np.stack([y, *(c.repeat(2, 0).repeat(2, 1) for c in (cb, cr))], -1).clip(0, 255).round().astype(np.uint8)


def frame(m, n):
    data, films = source()
    return mdec.Frame(mdec.load(data, films[m][n]))


def grow(mask, by):
    return cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * by + 1,) * 2)) > 0


def free(c, n):
    """No subtitle stands on frame n of the movie of c."""
    return not any(o.flag != "paper" and o.movie == c.movie and o.first <= n <= o.last for o in captions())


def strokes(i):
    """(mask, brightness, plates) of the Japanese of caption i. It stands still while the film moves, so the strokes are what
    stays white in the frames that show it whole. Plates: the frames right before and after it, without text."""
    c = captions()[i]
    if c.flag == "paper":
        return panel(c)
    x, y, w, h = c.box
    trim = 3 if c.flag == "blur" else 1
    pick = sorted({round(k) for k in np.linspace(c.first + trim, c.last - trim, 16)})
    luma = np.stack([frame(c.movie, n).planes()[0] for n in pick])
    peak = np.percentile(luma[:, y:y + h, x:x + w], 97, (1, 2))
    luma = luma[peak > .9 * peak.max()]  # not the fades
    mask = np.zeros((240, 320), bool)
    mask[y:y + h, x:x + w] = (np.percentile(luma, 25, 0) > 150)[y:y + h, x:x + w]
    if mask.sum() < 200:
        raise ValueError(f"movie {c.movie}, {c.first}: no Japanese found in {c.box}")
    near = [n for n in (c.first - 1, c.last + 1) if n in source()[1][c.movie] and free(c, n)]
    return mask, np.median(luma, 0), [up(frame(c.movie, n).planes()) for n in near]


def panel(c):
    """(mask, brightness, change) of a white panel in a still shot; change: what to add to the picture to turn it English."""
    x, y, w, h = c.box
    inside = np.zeros((240, 320), bool)
    inside[y:y + h, x:x + w] = True
    span = [n for n in range(c.first, c.last + 1) if free(c, n)][:2]  # past the subtitle, before the film dissolves
    old = np.median([up(frame(c.movie, n).planes()) for n in span], 0)
    ink = inside & (old[..., 0] < 190)
    away = grow(ink, 2) & inside
    paper, dark = np.median(old[inside & ~away], 0), np.percentile(old[ink], 5, 0)
    text = movie.letters(c)[0][..., None]
    new = np.where(away[..., None], paper, old) * (1 - text) + dark * text
    return inside, old[..., 0], new - old


def paint(planes, n, caps):
    """New planes of frame n; caps: [(caption, *strokes(its number))] that are up."""
    seen = up(planes)
    away, plated, looks, panels = np.zeros((240, 320), bool), seen.copy(), [], []
    for c, mask, full, plates in caps:
        spread, blur = SPREAD, 0
        if c.flag == "paper":
            panels.append((mask, full, plates))
            continue
        if c.flag == "blur":
            end = min(n - c.first, c.last - n)
            if end == 0:  # a grey smear nobody can read, in either language
                continue
            spread, blur = BLUR.get(end, (SPREAD, 0))
        looks.append((c, mask, full, blur))
        cover = grow(mask, spread)
        ring = grow(mask, spread + 6) & ~cover
        for plate in plates:  # the camera stands still: the picture under the text is known
            if np.abs(plate[ring].astype(int) - seen[ring]).mean() < 5:
                plated[cover] = plate[cover]
                break
        else:
            away |= cover
    touched = (plated != seen).any(-1) | away
    clean = np.where(away[..., None], cv2.inpaint(plated, away.astype(np.uint8), 4, cv2.INPAINT_TELEA), plated).astype(float)
    out = clean.copy()
    for inside, old, change in panels:
        # the shot dissolves in and out: the panel changes by as much as it shows
        at = inside & ~away
        shown = np.clip(np.polyfit(old[at], clean[at][:, 0], 1)[0], 0, 1)
        out[at] += shown * change[at]
        touched = touched | (at & (np.abs(shown * change).max(-1) > 1))
    for c, mask, full, blur in looks:
        ink, edge = (a[..., None] for a in movie.letters(c, blur))
        room = full - clean[..., 0]
        sure = mask & (room > 40)
        shown = 1. if c.flag == "blur" or sure.sum() < 50 else float(
            np.median((seen[..., 0][sure] - clean[..., 0][sure]) / room[sure]))
        shown = 1. if shown > .9 else 0. if shown < .04 else shown
        white = np.array([min(np.median(full[mask]) + 10, 250), 128, 128])
        out = out * (1 - edge * shown) + np.array([0, 128, 128]) * edge * shown
        out = out * (1 - ink * shown) + white * ink * shown
        touched = touched | (np.maximum(ink, edge)[..., 0] > .01)
    y, *chroma = planes
    halves = touched.reshape(120, 2, 160, 2).any((1, 3))
    new = [np.where(halves, out[..., i].reshape(120, 2, 160, 2).mean((1, 3)), c) for i, c in enumerate(chroma, 1)]
    return np.where(touched, out[..., 0], y), *new


def work(job):
    """(movie, frame, caption numbers) -> the frame's new bitstream."""
    m, n, up_now = job
    f = frame(m, n)
    old = f.planes()
    return f.replace(old, paint(old, n, [(captions()[i], *STROKES[i]) for i in up_now]))


def start(strokes):
    global STROKES
    STROKES = strokes


def jobs():
    out = {}
    for i, c in enumerate(captions()):
        for n in range(c.first, c.last + 1):
            out.setdefault((c.movie, n), []).append(i)
    return [(*key, up_now) for key, up_now in sorted(out.items())]


def apply(data):
    """Paint every caption into the bytes of MOVIE.STR. Returns the number of frames."""
    original, films = source()
    if data != original:
        raise ValueError("MOVIE.STR isn't the original film")
    todo = jobs()
    with Pool(min(8, os.cpu_count())) as pool:  # two builds may run side by side
        masks = pool.map(strokes, range(len(captions())), 1)
    with Pool(min(8, os.cpu_count()), start, (masks,)) as pool:
        for (m, n, _), raw in zip(todo, pool.imap(work, todo, 4)):
            mdec.store(data, films[m][n], raw)
    return len(todo)


def rgb(planes):
    y, cb, cr = np.moveaxis(up(planes).astype(float), -1, 0) - np.array([0, 128, 128])[:, None, None]
    return np.stack([y + 1.402 * cr, y - .3437 * cb - .7143 * cr, y + 1.772 * cb], -1).clip(0, 255).astype(np.uint8)


def main(m, first, last, *rest):
    step, out = int(rest[0]) if len(rest) > 1 else 1, rest[-1]
    picked = [j for j in jobs() if j[0] == int(m) and int(first) <= j[1] <= int(last)][::step]
    start({i: strokes(i) for i in sorted({i for j in picked for i in j[2]})})
    cells = []
    for j in picked:
        f, raw = frame(*j[:2]), work(j)
        assert len(raw) == len(f.raw)
        cells.append(np.concatenate([rgb(f.planes()), rgb(mdec.Frame(raw).planes())]))
    blank = [np.zeros((480, 320, 3), np.uint8)] * (-len(cells) % 5)
    cells += blank
    Image.fromarray(np.concatenate([np.concatenate(cells[i:i + 5], 1) for i in range(0, len(cells), 5)])).save(out)


if __name__ == "__main__":
    main(*sys.argv[1:])
