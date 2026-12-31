"""What a built tree must and must not contain, checked against the original files.

problems(old, new) takes {file name: bytes} of the four patched files and lists every way `new` is wrong. Exact bytes
are not its job: phase7_check.py compares the built files with a second, independent build.
"""
import hashlib
import re
from functools import cache
from struct import pack, unpack_from

import numpy as np

import extract as src
import film
import gfx
import insert
import latin
import marker
import mdec
import movie

NAMES = (src.EXE, src.MESS, src.DATA, "EARTH.MPD", "MOVIE.STR")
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
    (0x8002263C, 0x80022640), (0x800241B8, 0x800241BC), (0x80025664, 0x80025668), (0x800267EC, 0x800267F0),
    (0x8002738C, 0x80027390), (0x80028198, 0x8002819C), (0x80028D38, 0x80028D3C), (0x800296C4, 0x800296C8),
    (0x8002A264, 0x8002A268),  # the schedule's sliding windows
    (0x8002D4F0, 0x8002D530),  # name entry
    (0x8004E458, 0x8004E45C), (0x8004E4B4, 0x8004E4B8), (0x8004E4C8, 0x8004E4CC), (0x8004E4D4, 0x8004E4D8),
    (0x8004E4E0, 0x8004E4E4), (0x8004E4EC, 0x8004E4F0), (0x8004E520, 0x8004E524),  # Change Pilot license box
    (0x8004E760, 0x8004E764), (0x8004E770, 0x8004E774), (0x8004E784, 0x8004E78C), (0x8004E794, 0x8004E798),
    (0x8004E7A8, 0x8004E7B0), (0x8004E7B8, 0x8004E7BC), (0x8004E7CC, 0x8004E7D4), (0x8004E7DC, 0x8004E7E0),  # Change Pilot 8x8 stats
)
CODE_SHA1 = "d3b0a9d82439a6e97137e662d1f20cf338bc9786"
# Tables the build rewrites that are not extracted text: the activity day's date, the plan summary's columns, ability
# label rectangles and the small font's spare codes.
TABLES = ((0x800119B0, 0x800119C0),(0x80011A58, 0x80011A84), (0x80010D44, 0x80010DD0), (0x8009D488, 0x8009D4D0), (0x8009ABC8, 0x8009ABEC))
# tools/movie_hook.asm, the EXE part without the word that holds the captions' sector count
LOADER_SHA1 = "ad5875c194b5dfb445db14cf733469b556c092df"
JAPANESE = re.compile("[\u3040-\u30ff\u3400-\u9fff]")
CODE = (0x80013000, 0x80098000)  # instructions, between the read-only data and the game's tables
# Japanese kept in a built text region -> why the player cannot see it.
UNREACHABLE = {"x9a0c8": "dead string: no pointer and no lui pair builds its address"}


@cache
def records(tree):
    return tuple(src.extract(tree))


@cache
def script():
    return insert.script()


@cache
def expected(row):
    """The bytes a message must hold, and why they are not an English message, or ''."""
    raw = insert.message(row, script().get(row.id))
    return raw, message_text(raw, 0)


@cache
def length(row):
    """Bytes of the original record; extract.py has checked that it encodes back to them."""
    return len(row.encode())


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
        raw = data[pos + 4:pos + 4 + (count & latin.COUNT)]
        odd = [b for b in raw if not (b == 0 or 0xD0 <= b <= 0xD4 or 1 <= b <= len(latin.SYMBOLS) or 32 <= b < 127)]
        return f"byte {odd[0]:#x}" if odd else ""
    english = {0, *insert.STRIP_CELLS, *(0xFFD0 + i for i in range(5)),
               *(insert.halfword(c) for c in [*map(chr, range(33, 127)), *latin.SYMBOLS])}
    odd = [w for w in unpack_from(f"<{count & latin.COUNT}H", data, pos + 4) if w not in english]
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
    """Every table entry points at its own record's bytes, and nothing it reaches is Japanese. One line per run."""
    bad = []
    mess, exe = new[src.MESS], new[src.EXE]
    wanted = {r.id: raw for r, raw in insert.encode_exe([r for r in rows if r.file == src.EXE], en,
                                                        insert.Lettering())}
    for r in rows:
        if r.file == src.MESS and r.offset // src.BLOCK == 98:
            if en.get(r.id):
                want = latin.static(insert.coded(r, en[r.id])).ljust(36, b"\0")
                if mess[r.offset:r.offset + 36] != want:
                    bad.append(f"{r.id}: record does not hold its translation")
            continue
        if r.file == src.MESS:
            block = r.offset // src.BLOCK
            want, why = expected(r)
            for target in (src.COPIES if block == 12 else (block,)):
                start = target * src.BLOCK
                for p in r.pointers:
                    at, = unpack_from("<I", mess, start + p % src.BLOCK)
                    pos = start + at - src.BUFFER
                    if not start <= pos < start + src.BLOCK or mess[pos:pos + len(want)] != want:
                        bad.append(f"{r.id}: pointer in block {target} does not reach its text")
                    elif why:
                        bad.append(f"{r.id}: {why}")
            continue
        if r.file != src.EXE or r.kind not in ("mess", "static", "small") or r.id in latin.GRIDS:
            continue
        want = wanted.get(r.id)
        if want is None:  # digits and symbols: neither the bytes nor the pointers may move
            size = len(r.encode())
            if exe[r.offset:r.offset + size] != old[src.EXE][r.offset:r.offset + size] or \
                    any(exe[p:p + 4] != old[src.EXE][p:p + 4] for p in r.pointers):
                bad.append(f"{r.id}: an untranslated record or its pointer changed")
            continue
        for pos in [unpack_from("<I", exe, p)[0] - FILE for p in r.pointers] or [r.offset]:
            if not 0x800 <= pos < len(exe) - 4:
                bad.append(f"{r.id}: pointer leaves the EXE")
            elif exe[pos:pos + len(want)] != want:
                bad.append(f"{r.id}: pointer does not reach its text")
            elif r.kind == "mess":
                if why := message_text(exe, pos):
                    bad.append(f"{r.id}: {why}")
            elif why := (static_text if r.kind == "static" else small_text)(exe, pos):
                bad.append(f"{r.id}: Japanese or unknown {why}")
    return bad


def fixed_fields(old, new, rows, en):
    """The keyboard grids, the save titles and their copy code, and the DATA title, byte for byte."""
    bad, exe = [], new[src.EXE]
    for index, name in enumerate(latin.GRIDS):
        pos = 0x998cc - 0xf800 + 108 * index
        if exe[pos:pos + 108] != latin.keyboard(index).ljust(108, b"\0")[:108]:
            bad.append(f"{name}: the keyboard grid is wrong")
        for p in next(r for r in rows if r.id == name).pointers:
            if unpack_from("<I", exe, p)[0] != pos + FILE:
                bad.append(f"{name}: pointer at {p:#x} does not reach its grid")
    for offset in insert.SAVE_COPIES.values():
        if exe[offset:offset + 32] != insert.title_bytes(en, offset)[:32].ljust(32, b"\0"):
            bad.append(f"save_{offset:04x}: the save title field is wrong")
    first = min(insert.SAVE_COPIES)
    hi, lo = (unpack_from("<I", exe, first - FILE + i)[0] & 0xFFFF for i in (0, 4))
    address = (hi << 16) + lo - (lo << 1 & 0x10000)
    for code, offset in insert.SAVE_COPIES.items():
        if exe[code - FILE:code - FILE + 0x4C] != insert.save_code(address):
            bad.append(f"SLPS_020.24: the save title copy at {code:#x} is wrong")
    source = exe[address - FILE:address - FILE + 44] if FILE + 0x800 <= address < FILE + len(exe) - 44 else b""
    if source != insert.title_bytes(en, offset).ljust(44, b"\0"):
        bad.append("SLPS_020.24: the save title source is wrong")
    if exe[latin.DAY - 0xf800:latin.DAY - 0xf800 + 16] != pack("<8H", 6, 6, *latin.DATE):
        bad.append("SLPS_020.24: the activity day's date template is wrong")
    title = next(r for r in rows if r.file == src.DATA)
    size = len(title.encode())
    if new[src.DATA][title.offset:title.offset + size] != insert.message(title, en[title.id]).ljust(size, b"\0"):
        bad.append(f"{title.id}: the DATA title does not hold its translation up to and past the terminator")
    return bad


@cache
def approved(original, exe, rows):
    """EARTH.MPD as the gfx tables and font steps draw it from the original; twins take their picture's payload."""
    earth, en = bytearray(original), script()
    for group in gfx.groups():
        gfx.edit(earth, group)
    payload = lambda data, s: data[s * SLOT + 8:(s + 1) * SLOT]
    changed = {s for s in range(gfx.SLOTS) if payload(earth, s) != payload(original, s)}
    for first, rest in gfx.twins(original).items():
        family = [first, *rest]
        if drawn := [s for s in family if s in changed]:
            for s in family:
                if s not in changed:
                    earth[s * SLOT + 8:(s + 1) * SLOT] = payload(earth, drawn[0])
    exe = bytearray(exe)
    latin.font(earth)
    lettering = insert.Lettering()
    list(insert.encode_exe([r for r in rows if r.file == src.EXE], en, lettering))  # hands out the condensed cells
    insert.headings(exe, rows, en, earth)
    insert.draw_cells(exe, earth, lettering)
    return bytes(earth), bytes(exe)


def drawn_pictures(old, new, rows):
    """Every EARTH slot but the staff roll's and the movie's is the approved redraw; headings point at their cells."""
    earth, exe = approved(old["EARTH.MPD"], old[src.EXE], rows)
    skip = {*range(987, 991), insert.MOVIE_SLOT}
    bad = [f"EARTH.MPD: slot {s} is not the approved redraw" for s in range(gfx.SLOTS)
           if s not in skip and earth[s * SLOT:(s + 1) * SLOT] != new["EARTH.MPD"][s * SLOT:(s + 1) * SLOT]]
    bad += [f"{r.id}: the heading records are wrong" for r in rows
            if r.kind == "tiles" and exe[r.offset:r.offset + 56] != new[src.EXE][r.offset:r.offset + 56]]
    return bad


def japanese_left(old, new, rows):
    """Original Japanese text bytes still at their place in the built files, unless the run has a reason here."""
    bad, refs, kept = [], references(old[src.EXE]), {}
    for file in (src.EXE, src.MESS, src.DATA):  # kept[file][i]: how many runs of six unchanged bytes start before i
        a, b = (np.frombuffer(data[file], np.uint8) for data in (old, new))
        six = np.lib.stride_tricks.sliding_window_view((a == b) & (b != 0), 6).all(1)
        kept[file] = np.r_[0, np.cumsum(six)]
    for r in rows:
        if r.file not in kept or not JAPANESE.search(r.jp):
            continue
        size = length(r)
        longest = kept[r.file][r.offset + size - 5] - kept[r.file][r.offset] if size > 5 else 0
        if not longest and new[r.file][r.offset:r.offset + size] != old[r.file][r.offset:r.offset + size]:
            continue
        if r.id not in UNREACHABLE:
            bad.append(f"{r.id}: Japanese left in {r.file} at {r.offset:#x}")
        elif r.pointers or r.offset + FILE in refs:
            bad.append(f"{r.id}: listed as unreachable ({UNREACHABLE[r.id]}), but something refers to it")
    return bad


@cache
def japanese_codes():
    """Which halfwords draw a kana, a kanji or an unread cell of the old prologue in any of the game's fonts."""
    out = np.zeros(0x10000, bool)
    for font in (736, *src.FONTS, "title", "legacy"):
        for key, text in src.codec(font).dec.items():
            if len(key) == 2 and (JAPANESE.search(text) or text.startswith("[")):
                out[int.from_bytes(key, "little")] = True
    return out


def glyph_runs(data, start, end):
    """(first, last + 1) of every run of two or more Japanese codes, on both byte phases."""
    for phase in (start, start + 1):
        words = np.frombuffer(data, "<u2", (end - phase) // 2, phase)
        edges = np.flatnonzero(np.diff(np.r_[0, japanese_codes()[words].astype(np.int8), 0])).tolist()
        yield from ((phase + 2 * a, phase + 2 * b) for a, b in zip(edges[::2], edges[1::2]) if b - a > 1)


def text_regions(rows):
    """Where the build puts text: all of MESS.MPD, the title menu's chunk, and the EXE's string pool."""
    pool = []
    for start, end in sorted([(r.offset, r.offset + len(r.encode())) for r in rows
                              if r.file == src.EXE and r.kind != "tiles"] + [insert.SPARE]):
        if pool and start <= pool[-1][1]:
            pool[-1][1] = max(end, pool[-1][1])
        else:
            pool.append([start, end])
    return {src.MESS: [(i * src.BLOCK, (i + 1) * src.BLOCK) for i in range(100)], src.DATA: [(2 * CHUNK, 3 * CHUNK)], src.EXE: pool}


def explained(old, new, rows, en):
    """{file: [(start, end, reason)]}: bytes known to be no Japanese, however they read as glyph codes.

    Each holds exactly what the build means to put there, so a code read out of it is a count, a colour or two halves of
    neighbouring codes. A record with Japanese of its own never counts, except the ones listed in UNREACHABLE.
    """
    out = {src.MESS: [], src.DATA: [], src.EXE: []}

    def claim(file, pos, want, reason):
        if new[file][pos:pos + len(want)] == want:
            out[file].append((pos, pos + len(want), reason))

    exe = new[src.EXE]
    exe_rows = [r for r in rows if r.file == src.EXE]
    wanted = {r.id: raw for r, raw in insert.encode_exe(exe_rows, en, insert.Lettering())}
    for r in rows:
        if r.file == src.MESS and r.offset // src.BLOCK == 98:
            if en.get(r.id):
                want = latin.static(insert.coded(r, en[r.id])).ljust(36, b"\0")
                claim(r.file, r.offset, want, f"{r.id}: its English record")
            elif not JAPANESE.search(r.jp):
                claim(r.file, r.offset, r.encode(), f"{r.id}: a blank line")
        if r.file != src.EXE or r.kind not in ("mess", "static", "small") or r.id in latin.GRIDS:
            continue
        if r.id in wanted:
            for pos in [unpack_from("<I", exe, p)[0] - FILE for p in r.pointers] or [r.offset]:
                if 0x800 <= pos < len(exe) - 4 and not (static_text(exe, pos) if r.kind == "static" else ""):
                    claim(r.file, pos, wanted[r.id], f"{r.id}: its English record")
                    end = pos + len(wanted[r.id])
                    claim(r.file, end, bytes(-end % 4), "zeros up to the next record")
        elif r.id in UNREACHABLE:
            claim(r.file, r.offset, r.encode(), f"{r.id}: {UNREACHABLE[r.id]}")
        elif not JAPANESE.search(r.jp):
            claim(r.file, r.offset, r.encode(), f"{r.id}: digits, letters and symbols of the original")
    for offset in insert.SAVE_COPIES.values():
        claim(src.EXE, offset, insert.title_bytes(en, offset)[:32], "the Shift-JIS save title, checked by fixed_fields")
    engine = bytearray(old[src.EXE])
    latin.engine(engine)
    for index in range(len(latin.GRIDS)):
        claim(src.EXE, 0x998cc - 0xf800 + 108 * index, latin.keyboard(index), "a keyboard grid")
    claim(src.EXE, latin.LOOKUP - 0xf800, bytes(engine[latin.LOOKUP - 0xf800:insert.SPARE[0]]),
          "the key table and the StaticStr code")
    jal, = unpack_from("<I", exe, 0x80017FA0 - FILE)
    start = (0x80000000 | (jal & 0x3FFFFFF) << 2) - FILE
    code = exe[start:start + insert.LOADER_BYTES]
    if hashlib.sha1(code[:24] + code[28:]).hexdigest() == LOADER_SHA1:  # word 6 loads the captions' sector count
        claim(src.EXE, start, code, "the movie caption loader")
    return out


def japanese_runs(old, new, rows, en):
    """(file, offset, text, reason or '') of every run in the built text regions that reads as Japanese."""
    known = explained(old, new, rows, en)
    for file, regions in text_regions(rows).items():
        reasons = {pos: reason for start, end, reason in known[file] for pos in range(start, end)}
        dec = src.codec(736).dec
        for start, end in regions:
            for a, b in glyph_runs(new[file], start, end):
                why = [reasons.get(pos) for pos in range(a, b)]
                text = "".join(dec.get(new[file][i:i + 2], "?") for i in range(a, b, 2))
                yield file, a, text, "" if None in why else "; ".join(dict.fromkeys(why))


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


def films(data):
    starts = movie.streams(data)
    return [mdec.sectors(data, a, b) for a, b in zip(starts, starts[1:])]


def painted_sectors(data, start, end):
    """The same bytes start..end of every sector of the painted frames."""
    found = films(data)
    return [(at + start, at + end) for m, n, _ in film.jobs() for at in found[m][n]]


@cache
def film_left(old, new):
    """Only frames with a painted caption change, and each caption shows a second after it comes and in the middle."""
    name, found = "MOVIE.STR", films(old)
    bad = outside(name, old, new, painted_sectors(old, 28, 2056))
    if bad:
        return bad
    for c in film.captions():
        x, y, w, h = c.box
        for n in {min(c.first + 11, c.last), (c.first + c.last) // 2}:
            before, after = (mdec.Frame(mdec.load(data, found[c.movie][n])).planes()[0] for data in (old, new))
            if np.abs(before - after)[y:y + h, x:x + w].max() < 40:
                bad.append(f"{name}: movie {c.movie}, frame {n} still shows {c.jp}")
    return bad


def problems(old, new, tree=None):
    rows = records(tree or insert.ROOT / "work/disc/tree")
    en = script()
    bad = hooks(old[src.EXE])
    bad += outside(src.EXE, old[src.EXE], new[src.EXE], exe_ranges(rows))
    bad += outside(src.MESS, old[src.MESS], new[src.MESS], mess_ranges(rows))
    bad += outside(src.DATA, old[src.DATA], new[src.DATA], [(2 * CHUNK, 5 * CHUNK)])
    slots = drawings()
    bad += outside("EARTH.MPD", old["EARTH.MPD"], new["EARTH.MPD"],
                   [(s * SLOT, (s + 1) * SLOT) for s in {*slots, *copies(old["EARTH.MPD"], slots)}])
    bad += missing(old["EARTH.MPD"], new["EARTH.MPD"]) + film_left(old["MOVIE.STR"], new["MOVIE.STR"])
    for chunk in (2, 4):  # title menu, staff roll
        if old[src.DATA][chunk * CHUNK:(chunk + 1) * CHUNK] == new[src.DATA][chunk * CHUNK:(chunk + 1) * CHUNK]:
            bad.append(f"DATA.MPD: chunk {chunk} is untranslated")
    bad += fixed_fields(old, new, rows, en) + drawn_pictures(old, new, rows) + japanese_left(old, new, rows)
    bad += [f"{file}: {at:#x} reads {text[:20]}" for file, at, text, reason in japanese_runs(old, new, rows, en)
            if not reason]
    return bad + moved_references(old[src.EXE], new[src.EXE], rows) + texts(old, new, rows, en)


def copies(earth, slots):
    """Duplicates of the drawn slots, which gfx.apply overwrites with the drawing."""
    return {s for first, rest in gfx.twins(earth).items() if {first, *rest} & set(slots) for s in [first, *rest]}


def read(tree):
    return {name: (tree / name).read_bytes() for name in NAMES}
