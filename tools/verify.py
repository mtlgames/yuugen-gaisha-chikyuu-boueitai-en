"""What a built tree must and must not contain, checked against the original files.

problems(old, new) takes {file name: bytes} of the four patched files and lists every way `new` is wrong. Exact bytes
are not its job: phase7_check.py compares the built files with a second, independent build.
"""
import hashlib
import re
from functools import cache
from struct import unpack_from

import numpy as np

import extract as src
import gfx
import insert
import latin
import marker

NAMES = (src.EXE, src.MESS, src.DATA, "EARTH.MPD")
FILE = 0x8000F800  # EXE: address = file offset + FILE
CHUNK, SLOT = 0xC800, 33 * 2048

# Instruction ranges the build patches (SLPS_020.24, RAM) -> SHA-1 of the original bytes they were written for.
CODE_SITES = (
    (0x8001462C, 0x80014630), (0x8001466C, 0x80014678),  # default name
    (0x800154AC, 0x800154B0),  # sprite count
    (0x80015904, 0x8001590C), (0x8001597C, 0x80015980), (0x80015C58, 0x80015C5C), (0x80015F70, 0x80015F74),
    (0x80015FC0, 0x80015FC4), (0x80015FF4, 0x80015FF8), (0x80016058, 0x8001605C), (0x80016260, 0x8001626C),
    (0x8001627C, 0x80016280), (0x800162C8, 0x800162D8), (0x80016404, 0x8001648C), (0x80016548, 0x80016558),
    (0x800178A4, 0x800178AC), (0x800178CC, 0x800178FC), (0x80017910, 0x80017914), (0x80017938, 0x8001793C),
    (0x80017964, 0x8001796C),  # message and StaticStr engines
    (0x80017FA0, 0x80017FA4), (0x800180B8, 0x800180BC), (0x800184E0, 0x800184E8),  # movie hooks
    (0x80019504, 0x80019550), (0x8006429C, 0x800642E8),  # save title copies
    (0x80021D4C, 0x80021D58), (0x80021D70, 0x80021D74), (0x80021D90, 0x80021D98), (0x80021DCC, 0x80021DD8),
    (0x80021DEC, 0x80021DF0), (0x80021E0C, 0x80021E14), (0x80021E48, 0x80021E54), (0x80021E68, 0x80021E6C),
    (0x80021E88, 0x80021E90), (0x80021EC4, 0x80021ED0), (0x80021EE4, 0x80021EE8), (0x80021F04, 0x80021F0C),
    (0x8002D4F8, 0x8002D530),  # name entry
)
CODE_SHA1 = "72fde1b57872bdc60ab0a1f29136d69856712ac7"
# Tables the build rewrites that are not extracted text: the plan summary's columns, ability label rectangles and the
# small font's spare codes.
TABLES = ((0x80011A58, 0x80011A84), (0x80010D44, 0x80010DD0), (0x8009D488, 0x8009D4D0), (0x8009ABCC, 0x8009ABEC))
JAPANESE = re.compile("[\u3040-\u30ff\u3400-\u9fff]")
CODE = (0x80013000, 0x80098000)  # instructions, between the read-only data and the game's tables


@cache
def records(tree):
    return tuple(src.extract(tree))


def code_digest(exe):
    return hashlib.sha1(b"".join(exe[a - FILE:b - FILE] for a, b in CODE_SITES)).hexdigest()


def mask(size, ranges):
    out = np.zeros(size, bool)
    for start, end in ranges:
        out[start:end] = True
    return out


def outside(name, old, new, ranges):
    if len(old) != len(new):
        return [f"{name}: size changed"]
    at = np.flatnonzero((np.frombuffer(old, np.uint8) != np.frombuffer(new, np.uint8)) & ~mask(len(old), ranges))
    return [f"{name}: {len(at)} bytes changed outside the allowed ranges, first at {at[0]:#x}"] if len(at) else []


def exe_ranges(rows):
    out = [(a - FILE, b - FILE) for a, b in CODE_SITES + TABLES]
    for r in rows:
        if r.file == src.EXE:
            out.append((r.offset, r.offset + (56 if r.kind == "tiles" else len(r.encode()))))
            out += [(p, p + 4) for p in r.pointers]
    return out


def mess_ranges(rows):
    """Per block: pointer slots and the string pool; in block 98 the fixed records."""
    pools, out = {}, []
    for r in rows:
        if r.file != src.MESS:
            continue
        block = r.offset // src.BLOCK
        if block == 98:
            out.append((r.offset, r.offset + 36))
            continue
        pools[block] = min(pools.get(block, r.offset), r.offset)
        out += [(p, p + 4) for p in r.pointers]
    for block, first in pools.items():
        for target in (src.COPIES if block == 12 else (block,)):
            shift = (target - block) * src.BLOCK
            out.append((first + shift, (target + 1) * src.BLOCK))
            out += [(p + shift, p + shift + 4) for r in rows if r.file == src.MESS and block == 12
                    and r.offset // src.BLOCK == 12 for p in r.pointers]
    return out


def hooks(exe):
    """The original EXE holds the instructions the patches expect, and nothing jumps into the middle of a patch."""
    bad = [] if code_digest(exe) == CODE_SHA1 else ["SLPS_020.24: original code at the hook sites is not what they expect"]
    inner = {pc: (a, b) for a, b in CODE_SITES for pc in range(a + 4, b, 4)}
    words = np.frombuffer(exe[0x800:len(exe) & ~3], "<u4")
    for i, w in enumerate(words.tolist()):
        pc = 0x80010000 + 4 * i
        op = w >> 26 if CODE[0] <= pc < CODE[1] else None  # data decodes as branches
        if op in (2, 3):
            target = pc & 0xF0000000 | (w & 0x3FFFFFF) << 2
        elif op in (4, 5, 6, 7) or op == 1 and (w >> 16 & 31) in (0, 1, 16, 17):
            target = pc + 4 + 4 * ((w & 0xFFFF) - (w << 1 & 0x10000))
        else:
            target = w  # a jump table entry or function pointer
        if target in inner and not inner[target][0] <= pc < inner[target][1]:
            bad.append(f"SLPS_020.24: {pc:#x} jumps into the patched range at {target:#x}")
    return bad


def references(exe):
    """{address: [file offsets]} built by a pointer word or a lui + addiu/ori/load/store pair."""
    out, high = {}, {}
    words = np.frombuffer(exe[:len(exe) & ~3], "<u4").tolist()
    for i, w in enumerate(words[0x200:], 0x200):
        op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        if 0x80010000 <= w < 0x80200000:
            out.setdefault(w, []).append(4 * i)
        if op == 15:
            high[rt] = (w & 0xFFFF, i)
        elif (op in (9, 13) or 32 <= op <= 43) and rs in high and i - high[rs][1] <= 16:
            low = w & 0xFFFF
            address = (high[rs][0] << 16 | low) if op == 13 else (high[rs][0] << 16) + low - (low << 1 & 0x10000)
            out.setdefault(address & 0xFFFFFFFF, []).append(4 * i)
    return out


def moved_references(old, new, rows):
    """Every reference to a string that moved is one of its pointer slots (which the build rewrites)."""
    refs, bad = references(old), []
    slots = {p for r in rows if r.file == src.EXE for p in r.pointers}
    for r in rows:
        if r.file != src.EXE or not r.pointers:
            continue
        if all(new[p:p + 4] == old[p:p + 4] for p in r.pointers):
            continue
        for at in refs.get(r.offset + FILE, []):
            if at not in slots and not any(a - FILE <= at < b - FILE for a, b in CODE_SITES):
                bad.append(f"{r.id}: moved, but {at + FILE:#x} still refers to its old place")
    return bad


def message_text(data, pos):
    """Why the bytes at pos are not an English message, or ''."""
    ends = {marker.CTRL[k] for k in ("end", "keep", "wait_keep", "pad") if k in marker.CTRL}
    codes = set(marker.CTRL.values())
    for b in data[pos:pos + 4096]:
        if b in ends:
            return ""
        if not (b in codes or 1 <= b <= len(latin.SYMBOLS) or 32 <= b < 127):
            return f"byte {b:#x}"
    return "no end code"


def static_text(data, pos):
    count, = unpack_from("<H", data, pos)
    if count & latin.BYTES:
        raw = data[pos + 4:pos + 4 + (count & 0x3FFF)]
        odd = [b for b in raw if not (b == 0 or 0xD0 <= b <= 0xD4 or 1 <= b <= len(latin.SYMBOLS) or 32 <= b < 127)]
        return f"byte {odd[0]:#x}" if odd else ""
    english = {0, *insert.STRIP_CELLS, *(0xFFD0 + i for i in range(5)),
               *(insert.halfword(c) for c in [*map(chr, range(33, 127)), *latin.SYMBOLS])}
    odd = [w for w in unpack_from(f"<{count & 0x3FFF}H", data, pos + 4) if w not in english]
    return f"glyph {odd[0]:#06x}" if odd else ""


def small_text(data, pos):
    raw = data[pos:data.index(b"\xff", pos)]
    codec, letters = src.codec("small"), set()
    for c in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ:.-/　":
        try:
            letters.add(codec.encode(c + "{end}")[0])
        except (KeyError, ValueError):
            pass
    odd = [b for b in raw if b not in letters and b not in insert.SMALL_FREE]
    return f"code {odd[0]:#x}" if odd else ""


def texts(old, new, rows, en):
    """Every table entry points at what should be there, and nothing it reaches is Japanese. One line per run."""
    bad = []
    mess, exe = new[src.MESS], new[src.EXE]
    message = cache(lambda r: insert.message(r, en.get(r.id)))  # block 12 is stored 69 times
    for r in rows:
        if r.file == src.MESS and r.offset // src.BLOCK == 98:
            if en.get(r.id):
                want = latin.static(insert.coded(r, en[r.id])).ljust(36, b"\0")
                if mess[r.offset:r.offset + 36] != want:
                    bad.append(f"{r.id}: record does not hold its translation")
            continue
        if r.file == src.MESS:
            block = r.offset // src.BLOCK
            for target in (src.COPIES if block == 12 else (block,)):
                start = target * src.BLOCK
                for p in r.pointers:
                    at, = unpack_from("<I", mess, start + p % src.BLOCK)
                    pos = start + at - src.BUFFER
                    want = message(r)
                    if not start <= pos < start + src.BLOCK or mess[pos:pos + len(want)] != want:
                        bad.append(f"{r.id}: pointer in block {target} does not reach its text")
                    elif why := message_text(mess, pos):
                        bad.append(f"{r.id}: {why}")
            continue
        if r.file != src.EXE or r.kind not in ("mess", "static", "small") or r.id in latin.GRIDS:
            continue
        translated = en.get(r.id) or r.id in insert.TEMPLATES
        if not translated and r.kind != "mess" and (not r.pointers or not JAPANESE.search(r.jp)):
            continue  # unreachable, or digits and symbols that keep their original bytes
        for pos in [unpack_from("<I", exe, p)[0] - FILE for p in r.pointers] or [r.offset]:
            if not 0x800 <= pos < len(exe) - 4:
                bad.append(f"{r.id}: pointer leaves the EXE")
            elif r.kind == "mess":
                want = message(r)
                if exe[pos:pos + len(want)] != want:
                    bad.append(f"{r.id}: pointer does not reach its text")
                elif why := message_text(exe, pos):
                    bad.append(f"{r.id}: {why}")
            elif why := (static_text if r.kind == "static" else small_text)(exe, pos):
                bad.append(f"{r.id}: Japanese or unknown {why}")
    return bad


def redraws():
    """(group, image, rectangle) of every row of the gfx tables that writes lettering (touch-ups may be no-ops)."""
    for path in sorted(gfx.GFX.glob("*.tsv")):  # not gfx.groups(): a group the build forgets must show
        if path.stem not in ("credits", "movie"):
            for _, (image, rect, how, text, *_) in gfx.rows(path.stem):
                # a single letter drawn over itself (the "G" of plans 1670) leaves the picture as it was
                if text != "-" and not (how == "none" and len(text) == 1):
                    yield path.stem, image, tuple(map(int, rect.split(",")))


def drawings():
    """EARTH slots the build may write: every picture of the gfx tables and the fixed slots of the other steps."""
    out = {int(s) for path in gfx.GFX.glob("*.tsv") if path.stem not in ("credits", "movie")
           for _, cells in gfx.rows(path.stem) for s in cells[0].split(":")[0].split("+")}
    return out | {*range(987, 991), insert.FONT0, insert.FONT2, insert.SHEET, insert.MOVIE_SLOT}


def missing(old, new):
    """Each redrawn rectangle differs from the original, and so does every other thing the build draws."""
    bad, seen = [], {}
    for group, image, (x, y, w, h) in redraws():
        if image not in seen:
            seen[image] = gfx.Picture(old, image).rgb, gfx.Picture(new, image).rgb
        before, after = (p[y:y + h, x:x + w] for p in seen[image])
        if (before == after).all():
            bad.append(f"EARTH.MPD: {image} {x},{y},{w},{h} ({group}) still shows the original")
    for slot in (*range(987, 991), insert.FONT0, insert.FONT2, insert.SHEET, insert.MOVIE_SLOT):
        if old[slot * SLOT:(slot + 1) * SLOT] == new[slot * SLOT:(slot + 1) * SLOT]:
            bad.append(f"EARTH.MPD: slot {slot} is unchanged")
    return bad


def problems(old, new, tree=None):
    rows = records(tree or insert.ROOT / "work/disc/tree")
    en = insert.script()
    bad = hooks(old[src.EXE])
    bad += outside(src.EXE, old[src.EXE], new[src.EXE], exe_ranges(rows))
    bad += outside(src.MESS, old[src.MESS], new[src.MESS], mess_ranges(rows))
    bad += outside(src.DATA, old[src.DATA], new[src.DATA], [(2 * CHUNK, 5 * CHUNK)])
    slots = drawings()
    bad += outside("EARTH.MPD", old["EARTH.MPD"], new["EARTH.MPD"],
                   [(s * SLOT, (s + 1) * SLOT) for s in {*slots, *copies(old["EARTH.MPD"], slots)}])
    bad += missing(old["EARTH.MPD"], new["EARTH.MPD"])
    for chunk in (2, 4):  # title menu, staff roll
        if old[src.DATA][chunk * CHUNK:(chunk + 1) * CHUNK] == new[src.DATA][chunk * CHUNK:(chunk + 1) * CHUNK]:
            bad.append(f"DATA.MPD: chunk {chunk} is untranslated")
    return bad + moved_references(old[src.EXE], new[src.EXE], rows) + texts(old, new, rows, en)


def copies(earth, slots):
    """Duplicates of the drawn slots, which gfx.apply overwrites with the drawing."""
    return {s for first, rest in gfx.twins(earth).items() if {first, *rest} & set(slots) for s in [first, *rest]}


def read(tree):
    return {name: (tree / name).read_bytes() for name in NAMES}
