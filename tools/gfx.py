"""Redraw the Japanese baked into EARTH.MPD pictures from gfx/*.tsv.

    python -X utf8 tools/gfx.py show 929+930 [--pal N] [--out FILE]   the original picture as PNG
    python -X utf8 tools/gfx.py draw GROUP [..]                       gfx/out/GROUP/<image>.png and .jp.png to compare
    python -X utf8 tools/gfx.py check                                 every group draws, text fits its rectangle

gfx/GROUP.tsv rows, applied in order: image, rect, fill, text, style, align (docs/graphics-brief.md explains each).
"""
import argparse
import hashlib
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from struct import unpack_from

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import condensed

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / "gfx"
STRIDE = 33 * 2048
SLOTS = 1692
LAYERS = {("plans", "plans_notes")}  # (below, above): the only group drawn over another one's rectangles


@dataclass
class Tim:
    """One picture of the archive: palette indices plus where they live."""
    slot: int
    pos: int  # of the pixel data in EARTH.MPD
    bits: int
    size: int  # bytes from the slot start to the end of the pixels
    index: np.ndarray
    cluts: np.ndarray  # rows x colours x 4, last = the raw 16-bit value


def load(earth, slot):
    base = slot * STRIDE + 8  # after the archive's own "TIM\0" and length words
    if earth[base:base + 4] != b"\x10\0\0\0":
        raise ValueError(f"slot {slot} is not a TIM")
    flags, length = unpack_from("<II", earth, base + 4)
    bits = {8: 4, 9: 8}[flags]
    _, _, colours, rows = unpack_from("<4H", earth, base + 12)
    raw = np.frombuffer(bytes(earth[base + 20:base + 20 + colours * rows * 2]), "<u2").reshape(rows, colours)
    cluts = np.stack([(raw >> s & 31) * 255 // 31 for s in (0, 5, 10)] + [raw], -1).astype(np.int32)
    image = base + 8 + length
    _, _, _, w, h = unpack_from("<I4H", earth, image)
    data = np.frombuffer(bytes(earth[image + 12:image + 12 + w * 2 * h]), np.uint8).reshape(h, w * 2)
    index = np.stack([data & 15, data >> 4], -1).reshape(h, w * 4) if bits == 4 else data.copy()
    return Tim(slot, image + 12, bits, image + 12 + w * 2 * h - base, index, cluts)


def store(earth, tim, touched=None):
    """Write the pixels back: all of them, or only the touched ones (a mask), so the write log sees who drew what."""
    data = (tim.index[:, ::2] | tim.index[:, 1::2] << 4 if tim.bits == 4 else tim.index).astype(np.uint8)
    if touched is None:
        earth[tim.pos:tim.pos + data.size] = data.tobytes()
        return
    if tim.bits == 4:
        touched = touched[:, ::2] | touched[:, 1::2]
    for y in np.flatnonzero(touched.any(1)):
        edges = np.flatnonzero(np.diff(np.r_[0, touched[y].astype(np.int8), 0]))
        for a, b in zip(edges[::2].tolist(), edges[1::2].tolist()):
            start = tim.pos + int(y) * data.shape[1]
            earth[start + a:start + b] = data[y, a:b].tobytes()


class Picture:
    """One or two TIMs side by side. rgb is the working copy; save() maps only changed pixels back to the palette."""

    def __init__(self, earth, name):
        body, _, pal = name.partition(":")
        self.pal = int(pal or 0)
        self.tims = [load(earth, int(s)) for s in body.split("+")]
        self.rgb = np.concatenate([t.cluts[min(self.pal, len(t.cluts) - 1)][t.index][..., :3] for t in self.tims
                                   ], 1).astype(np.uint8)
        self.before = self.rgb.copy()
        self.hollow = np.concatenate([t.cluts[min(self.pal, len(t.cluts) - 1)][t.index][..., 3] == 0 for t in self.tims], 1)
        self.clear = np.zeros(self.rgb.shape[:2], bool)
        self.touched = self.clear.copy()  # the rectangles of the rows drawn on it

    def save(self, earth):
        x = 0
        for t in self.tims:
            h, w = t.index.shape
            new, old = self.rgb[:, x:x + w], self.before[:, x:x + w]
            clut = t.cluts[min(self.pal, len(t.cluts) - 1)]
            changed = (new != old).any(-1)
            if changed.any():
                solid = np.flatnonzero(clut[:, 3])  # 0000 is transparent: never an opaque colour
                px = new[changed].astype(np.int32)
                colours, back = np.unique(px, axis=0, return_inverse=True)
                # with bit 15 set a colour is see-through wherever the game draws the picture blended (the title logo)
                blend = 400 * (clut[solid, 3] >> 15)
                near = solid[(((colours[:, None] - clut[None, solid, :3]) ** 2).sum(-1) + blend).argmin(1)]
                t.index = t.index.copy()
                t.index[changed] = near[back.ravel()]
            gone = self.clear[:, x:x + w]
            if gone.any():
                blank = np.flatnonzero(clut[:, 3] == 0)
                if not len(blank):
                    raise ValueError(f"slot {t.slot} has no transparent colour")
                t.index = t.index.copy()
                t.index[gone] = blank[0]
            store(earth, t)
            x += w


def rgb(text):
    return tuple(bytes.fromhex(text.lstrip("#")))


def fill(pic, rect, how):
    x, y, w, h = rect
    area = pic.rgb[y:y + h, x:x + w]
    kind, *args = how.split(":")
    if kind == "none":
        return
    if kind == "clear":
        area[:] = 0
        pic.clear[y:y + h, x:x + w] = True
    elif kind.startswith("#"):
        area[:] = rgb(kind)
    elif kind == "h":  # each row blends from the pixel left of the rect to the one right of it
        a, b = pic.rgb[y:y + h, x - 1].astype(float), pic.rgb[y:y + h, min(x + w, pic.rgb.shape[1] - 1)].astype(float)
        t = np.linspace(0, 1, w)[None, :, None]
        area[:] = (a[:, None] * (1 - t) + b[:, None] * t).round()
    elif kind == "v":
        a, b = pic.rgb[y - 1, x:x + w].astype(float), pic.rgb[min(y + h, pic.rgb.shape[0] - 1), x:x + w].astype(float)
        t = np.linspace(0, 1, h)[:, None, None]
        area[:] = (a[None] * (1 - t) + b[None] * t).round()
    elif kind == "row":  # row:X - every row takes its colour from column X (vertical gradients)
        area[:] = pic.rgb[y:y + h, int(args[0])][:, None].copy()
    elif kind == "col":  # col:Y - every column takes its colour from row Y
        area[:] = pic.rgb[int(args[0]), x:x + w][None].copy()
    elif kind == "copy":  # copy:X,Y - the same-sized patch at X,Y
        sx, sy = map(int, args[0].split(","))
        area[:] = pic.rgb[sy:sy + h, sx:sx + w].copy()
        pic.clear[y:y + h, x:x + w] = pic.hollow[sy:sy + h, sx:sx + w]
    elif kind == "ink":  # ink:#rrggbb[,#rrggbb]:tolerance:grow - inpaint only the lettering colours
        mask = np.zeros(area.shape[:2], np.uint8)
        for c in args[0].split(","):
            mask |= (np.abs(area.astype(int) - rgb(c)).sum(-1) <= int(args[1])).astype(np.uint8)
        mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=int(args[2]))
        pad = 6
        y0, x0 = max(0, y - pad), max(0, x - pad)
        whole = pic.rgb[y0:y + h + pad, x0:x + w + pad]
        big = np.zeros(whole.shape[:2], np.uint8)
        big[y - y0:y - y0 + h, x - x0:x - x0 + w] = mask
        whole[:] = cv2.inpaint(whole.copy(), big, 3, cv2.INPAINT_TELEA)
    else:
        raise ValueError(f"fill {how!r}")


@cache
def styles():
    """name -> style: styles.txt for every group, GROUP.styles.txt as GROUP/name."""
    out = {}
    for path in sorted(GFX.glob("*styles.txt")):
        group = path.name.removesuffix("styles.txt").rstrip(".")
        for line in path.read_text(encoding="utf8").splitlines():
            if not line or line.startswith("#"):
                continue
            name, font, size, ink, outline, *rest = line.split()
            out[f"{group}/{name}" if group else name] = dict(font=font, size=int(size), ink=rgb(ink), outline=None if outline == "-" else rgb(outline),
                             **dict(r.split("=") for r in rest))
    return out


def lettering(text, style, room):
    """(alpha of the ink, alpha of the outline) at final size; squeezed sideways down to 70% to fit the room."""
    if style["font"] == "condensed":  # tools/condensed.py, never squeezed
        stretch = condensed.STRETCH if style["size"] == 10 else range(7)  # size 7: capitals only, no descenders
        rows = [Image.fromarray(condensed.draw(line, stretch) * 255) for line in text.split(" / ")]
        edge, pitch = int(style.get("edge", 1)) if style["outline"] else 0, int(style.get("pitch", style["size"] + 1))
        if (wide := max(r.width for r in rows) + 2 * edge) > room:
            raise ValueError(f"{text!r} is {wide} px, room {room}")
        return rows, pitch, 0, (len(rows) - 1) * pitch + style["size"], edge
    font = ImageFont.truetype(str(ROOT / "fonts" / style["font"]), style["size"])
    edge = int(style.get("edge", 1)) if style["outline"] else 0
    smooth = style.get("aa", "1") == "1"
    lines = text.split(" / ")
    pitch = int(style.get("pitch", style["size"] + 2))
    rows = []
    for line in lines:
        w = max(1, int(font.getlength(line)) + 2)
        im = Image.new("L", (w, style["size"] * 2), 0)
        d = ImageDraw.Draw(im)
        d.fontmode = "L" if smooth else "1"
        d.text((1, style["size"] // 3), line, 255, font=font)
        box = im.getbbox() or (0, 0, 1, 1)
        im = im.crop((box[0], 0, box[2], im.height))
        limit = room - 2 * edge
        if im.width > limit:
            if im.width * 0.7 > limit:
                raise ValueError(f"{line!r} is {im.width} px, room {limit} (squeezes to 70%)")
            im = im.resize((limit, im.height), Image.LANCZOS)
            if not smooth:
                im = im.point(lambda v: 255 if v > 110 else 0)
        rows.append(im)
    top = min(r.getbbox()[1] for r in rows)
    bottom = max(i * pitch + r.getbbox()[3] for i, r in enumerate(rows))
    return rows, pitch, top, bottom, edge


def write(pic, rect, text, style, align):
    x, y, w, h = rect
    if turn := int(style.get("rot", 0)):  # 1 reads bottom to top, 3 top to bottom
        flat = Picture.__new__(Picture)
        flat.rgb, flat.before, flat.clear = (np.rot90(a[y:y + h, x:x + w], -turn).copy()
                                             for a in (pic.rgb, pic.before, pic.clear))
        write(flat, (0, 0, h, w), text, {**style, "rot": 0}, align)
        for a, b in ((pic.rgb, flat.rgb), (pic.before, flat.before), (pic.clear, flat.clear)):
            a[y:y + h, x:x + w] = np.rot90(b, turn)
        return
    rows, pitch, top, bottom, edge = lettering(text, style, w)
    tall = bottom - top + 2 * edge
    if tall > h:
        raise ValueError(f"{text!r} is {tall} px tall, room {h}")
    ink = np.zeros((h, w), np.uint8)
    y0 = {"t": edge, "m": (h - tall) // 2 + edge}[style.get("v", "m")]
    for i, r in enumerate(rows):
        x0 = {"l": edge, "c": (w - r.width) // 2, "r": w - r.width - edge}[align]
        a = np.array(r)
        ty = y0 + i * pitch - top
        for sy in range(a.shape[0]):
            if a[sy].any():
                ink[ty + sy, x0:x0 + r.width] = np.maximum(ink[ty + sy, x0:x0 + r.width], a[sy])
    if tilt := float(style.get("tilt", 0)):  # the baseline climbs this many pixels per pixel, about the middle
        at = list(range(w))
        if style["font"] == "condensed":  # letters 3 px wide move whole, by the height at their left edge
            for i in range(1, w):
                if ink[:, i].any() and ink[:, i - 1].any():
                    at[i] = at[i - 1]
        rise = [round(tilt * (i - (w - 1) / 2)) for i in at]
        for i, up in enumerate(rise):
            column = ink[:, i]
            if column[:max(up, 0)].any() or column[h + min(up, 0):].any():
                raise ValueError(f"{text!r} tilted leaves its {h} px room")
            ink[:, i] = np.roll(column, -up)
    area = pic.rgb[y:y + h, x:x + w].astype(float)
    drawn = ink > 0
    if edge:
        halo = cv2.dilate(ink, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * edge + 1,) * 2))
        a = halo[..., None] / 255
        area = area * (1 - a) + np.array(style["outline"]) * a
        drawn |= halo > 0
    a = ink[..., None] / 255
    if "ink2" in style:  # vertical blend, top colour to bottom colour
        t = np.linspace(0, 1, h)[:, None, None]
        colour = np.array(style["ink"]) * (1 - t) + np.array(rgb(style["ink2"])) * t
    else:
        colour = np.array(style["ink"])
    area = area * (1 - a) + colour * a
    if style.get("solid") == "1":  # flat colours for sprites: no blends with a transparent ground
        area[(ink <= 127) & ~(halo > 127 if edge else np.zeros_like(drawn))] = pic.rgb[y:y + h, x:x + w][
            (ink <= 127) & ~(halo > 127 if edge else np.zeros_like(drawn))]
        drawn = ink > 127 if not edge else halo > 127
        area[ink > 127] = style["ink"] if "ink2" not in style else np.broadcast_to(colour, area.shape)[ink > 127]
        if edge:
            area[(ink <= 127) & (halo > 127)] = style["outline"]
    pic.rgb[y:y + h, x:x + w] = area.round().astype(np.uint8)
    # a letter pixel that matches the old picture still has to be written over a cleared one
    pic.clear[y:y + h, x:x + w] &= ~drawn
    pic.before[y:y + h, x:x + w][drawn & (pic.before[y:y + h, x:x + w] == pic.rgb[y:y + h, x:x + w]).all(-1)] ^= 1


def rows(group):
    for n, line in enumerate((GFX / f"{group}.tsv").read_text(encoding="utf8").splitlines(), 1):
        if line.strip() and not line.startswith("#"):
            cells = line.split("\t")
            if len(cells) != 6:
                raise ValueError(f"{group}.tsv:{n}: {len(cells)} columns, need 6")
            yield n, cells


def edit(earth, group):
    """Apply one group to the archive; the pictures it touched, as drawn."""
    pics = {}
    for n, (image, rect, how, text, style, align) in rows(group):
        pic = pics.get(image) or pics.setdefault(image, Picture(earth, image))
        try:
            box = x, y, w, h = tuple(map(int, rect.split(",")))
            if how != "none" or text != "-":
                pic.touched[y:y + h, x:x + w] = True
            fill(pic, box, how)
            if text != "-":
                write(pic, box, text, styles().get(f"{group}/{style}") or styles()[style], align)
        except (ValueError, KeyError) as e:
            raise ValueError(f"{group}.tsv:{n} {image}: {e}") from e
    for pic in pics.values():
        pic.save(earth)
    return pics


def groups():
    # The staff roll (credits.py) and the movie captions have their own row format.
    return sorted(p.stem for p in GFX.glob("*.tsv") if p.stem not in ("credits", "movie"))


def twins(earth):
    """{first slot: [identical slots]} of the original archive."""
    seen = {}
    for slot in range(SLOTS):
        base = slot * STRIDE
        if earth[base:base + 4] == b"TIM\0":
            # The 8-byte header holds the slot's own number.
            seen.setdefault(hashlib.sha1(earth[base + 8:base + STRIDE]).digest(), []).append(slot)
    return {s[0]: s[1:] for s in seen.values() if len(s) > 1}


def apply(earth):
    """All groups, then every duplicate slot of a changed picture."""
    copies = twins(earth)
    scratch, changed = bytearray(earth), {}  # the rows lay fills and letters over each other; earth gets the result once
    for group in groups():
        for name, pic in edit(scratch, group).items():
            x = 0
            for t in pic.tims:
                mask = pic.touched[:, x:x + t.index.shape[1]]
                x += t.index.shape[1]
                for other, before in changed.setdefault(t.slot, []):
                    if (other, group) not in LAYERS and (before & mask).any():
                        raise ValueError(f"{group}.tsv draws over {other}.tsv on {name}")
                changed[t.slot].append((group, mask))
    for slot, masks in sorted(changed.items()):
        store(earth, load(scratch, slot), np.logical_or.reduce([m for _, m in masks]))
    for slot in sorted(changed):
        first = next((a for a, rest in copies.items() if slot == a or slot in rest), slot)
        for other in [first, *copies.get(first, [])]:
            if other != slot and other not in changed:
                earth[other * STRIDE + 8:(other + 1) * STRIDE] = earth[slot * STRIDE + 8:(slot + 1) * STRIDE]


def original():
    return (ROOT / "work/disc/tree/EARTH.MPD").read_bytes()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("show", "draw", "check"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--pal", type=int, default=0)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    earth = original()
    if a.command == "show":
        for name in a.names:
            out = a.out or ROOT / f"work/gfx/{name.replace('+', '_')}.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(Picture(earth, f"{name}:{a.pal}" if ":" not in name else name).rgb).save(out)
            print(out)
        return
    for group in a.names or groups():
        work = bytearray(earth)
        pics = edit(work, group)
        if a.command == "draw":
            out = GFX / "out" / group
            out.mkdir(parents=True, exist_ok=True)
            for name in pics:
                stem = name.replace("+", "_").replace(":", "p")
                Image.fromarray(Picture(earth, name).rgb).save(out / f"{stem}.jp.png")
                Image.fromarray(Picture(work, name).rgb).save(out / f"{stem}.png")
        print(f"{group}: {len(pics)} pictures")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
