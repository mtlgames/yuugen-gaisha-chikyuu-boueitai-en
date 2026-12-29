"""Extract the PS1 script from the verified disc. See docs/re/extraction.md."""
from collections import defaultdict
from copy import copy
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from struct import pack, unpack_from
import argparse

import build
from tbl import Table

ROOT = build.ROOT
EXE = "SLPS_020.24"
MESS = "MESS.MPD"
DATA = "DATA.MPD"
BASE = 0x8000F800
BUFFER = 0x800E0000
BLOCK = 0x20000
CHUNK = 0xC800
COPIES = (*range(12, 20), *range(37, 98))
BLOCKS = (*range(13), *range(20, 37), 99)
TABLES = {
    "mess": {
        0x991A8: 24, 0x99680: 7, 0x99850: 3, 0x99BC8: 7,
        0x9A140: 5, 0x9A17C: 4, 0x9A1EC: 1, 0x9AA04: 4,
    },
    "static": {
        0x99760: 19, 0x997CC: 2, 0x998B0: 7, 0x9A0DC: 25, 0x9A154: 10, 0x9A18C: 3,
        0x9A198: 5, 0x9A1AC: 16, 0x9A37C: 42, 0x9A464: 6, 0x9A874: 56,
        0x9B6DC: 128, 0x9B9EC: 2, 0x9C10C: 12, 0x9C228: 19, 0x9C438: 34,
        0x9C8C0: 65, 0x9D084: 64, 0x9F93C: 12, 0x9FA04: 6, 0x9FA24: 2,
        0x9FAE4: 11, 0x9FF74: 37, 0xA0008: 3,
    },
    "small": {0x9AC24: 8, 0x9C014: 9, 0x9C04C: 5},
}
ENDS = {0xFFFA, 0xFFFE, 0xFFFF}
CONTROLS = {
    **{0xFFD0+i: f"color{i}" for i in range(5)},
    **{0xFFE0+i: f"speed{i}" for i in range(5)},
    0xFFF8: "wait", 0xFFF9: "scroll", 0xFFFA: "wait_keep", 0xFFFB: "NAME",
    0xFFFC: "n", 0xFFFD: "page", 0xFFFE: "keep", 0xFFFF: "end",
}
# EVENT.MPD op 44 loads alternate kanji into page 3 (c0 40) or page 4 (d0 40).
FONTS = {
    742: (20, 21, 27, 28), 743: (30,), 744: (6, 9, 10, 11),
    745: (22, 29, 31, 32, 33, 34, 35, 36), 746: (23, 24, 25, 26),
}
SAVES = (0xEDC, 0x2D48)
# Database headings: seven 8-byte sprite records each, the glyph's u, v on font page 0 and six zero bytes.
TILES = (0x10C5C, 0x10C94, 0x10CCC)
TAILS = {0x9C608: b"\xfc\xff\xfe\xff", 0x9C628: b"\xfc\xff\xfe\xff",
         0x9C778: b"\x00\x0c", 0x9FA4C: b"\x00\x0c"}


@lru_cache
def codec(font):
    if font == "small":
        letters = "0123456789　ABCDEFGHIJKLMNOPQRSTUVWXYZ／ひらか゛なカタナ英数ハルミキジーアオイチユクコリテレビラザッシ"
        return Table([f"{i:02x}={ch}" for i, ch in enumerate(letters)] +
                     ["2829=が", "45464748=ポスター", "ff={end}"])
    if font == "save":
        return Table([f"{c.encode('shift_jis').hex()}={c}" for c in "（有）地球防衛隊"] +
                     ["00={pad}"])
    rows = [r for r in (ROOT / "tbl/main.txt").read_text(encoding="utf8").splitlines() if r]
    if font in FONTS:
        alt = (ROOT / "tbl/alternate.txt").read_text(encoding="utf8").strip().split("\n\n")
        page = 4 if font == 744 else 3
        label, *extra = alt[font-742].splitlines()
        if int(label) != font:
            raise ValueError("Wrong alternate font order")
        rows[page*16:page*16+16] = extra
    if len(rows) != 80 or any(len(r) != 21 for r in rows):
        raise ValueError(f"Bad glyph grid for {font}")
    glyphs = {i*256+j: c for i, row in enumerate(rows) for j, c in enumerate(row)}
    if font == "title":
        # DATA.MPD uses older indices for the same menu as EXE 80098d98.
        glyphs[0x1112] = "再"
        glyphs[0x1F01] = "開"
    if font == "legacy":
        # No matching full kanji atlas for the repeated old prologue. Keep unknown
        # words aligned even if their high byte starts another valid table code.
        for code in glyphs:
            if code >= 0x0C00:
                glyphs[code] = f"[{code & 255:02X}][{code >> 8:02X}]"
        for line in (ROOT / "tbl/legacy.txt").read_text(encoding="utf8").splitlines():
            for pair in line.split():
                glyphs[int(pair[:4], 16)] = pair[4:]
    glyphs.update({code: "{" + name + "}" for code, name in CONTROLS.items()})
    return Table(f"{pack('<H', code).hex()}={ch}" for code, ch in glyphs.items())


@lru_cache
def variant(font, preferred):
    """Choose between cells transcribed as the same character in a given line."""
    table = codec(font)
    if not preferred:
        return table
    result = copy(table)
    result.enc = table.enc.copy()
    for code in preferred:
        key = pack("<H", code)
        result.enc[table.dec[key]] = key
    return result


def exe_targets(data):
    targets = defaultdict(list)
    for kind, tables in TABLES.items():
        for addr, count in tables.items():
            start = addr - 0xF800
            for i, p in enumerate(unpack_from(f"<{count}I", data, start)):
                targets[p - BASE].append((start + i*4, kind))
    return targets


def size(data, pos, kind):
    if kind == "small":
        return data.index(255, pos) + 1 - pos
    if kind == "static":
        return 4 + 2 * unpack_from("<H", data, pos)[0]
    if kind == "save":
        return 32
    if kind == "tiles":
        return 56
    for end in range(pos, len(data)-1, 2):
        if unpack_from("<H", data, end)[0] in ENDS:
            return end + 2 - pos
    raise ValueError(f"Unterminated message at {pos:#x}")


@dataclass(frozen=True)
class Entry:
    id: str
    file: str
    offset: int
    kind: str
    font: int | str
    pointers: tuple[int, ...]
    jp: str
    preferred: tuple[int, ...]

    def encode(self):
        raw = variant(self.font, self.preferred).encode(self.jp)
        if self.kind == "static":
            count = len(raw)//2
            visible = sum(v < 0xFFD0 for v in unpack_from(f"<{count}H", raw))
            raw = pack("<HH", count, visible) + raw
        if self.kind == "tiles":
            raw = b"".join(pack("<BB6x", raw[i]*12, raw[i+1]*16) for i in range(0, len(raw), 2))
        return raw


def entry(key, file, data, pos, kind, font=736, pointers=()):
    n = size(data, pos, kind)
    if kind == "tiles":
        words = bytes(b for i in range(pos, pos+n, 8) for b in (data[i]//12, data[i+1]//16))
        row = Entry(key, file, pos, kind, font, tuple(pointers), codec(font).decode(words, 0, length=n//4)[0], ())
        if row.encode() != data[pos:pos+n]:
            raise ValueError(f"{key}: roundtrip failed at {pos:#x}")
        return row
    start = pos + (4 if kind == "static" else 0)
    length = pos+n-start
    table = codec(font)
    text, used = table.decode(data, start, length=length)
    preferred = ()
    if "[" in text and kind in ("mess", "static"):
        aliases = set()
        for i in range(start, start+length, 2):
            key_bytes = data[i:i+2]
            ch = table.dec.get(key_bytes)
            if ch and table.enc[ch] != key_bytes:
                aliases.add(int.from_bytes(key_bytes, "little"))
        preferred = tuple(sorted(aliases))
        text, used = variant(font, preferred).decode(data, start, length=length)
    row = Entry(key, file, pos, kind, font, tuple(pointers), text, preferred)
    if start+used != pos+n or row.encode() != data[pos:pos+n]:
        raise ValueError(f"{key}: roundtrip failed at {pos:#x}")
    return row


def messages(data, block):
    title = block is None
    start = 2*CHUNK if title else block*BLOCK
    stop = start + (CHUNK if title else BLOCK)
    first = unpack_from("<I", data, start)[0]-BUFFER
    if not 0 < first < stop-start or first % 4:
        raise ValueError(f"Invalid table length {first}")
    ptrs = defaultdict(list)
    for i, target in enumerate(unpack_from(f"<{first//4}I", data, start)):
        ptrs[start + target-BUFFER].append(start + 4*i)
    cursor = start + first
    font = next((k for k, ids in FONTS.items() if block in ids), 736)
    if title:
        font = "title"
    elif block == 12:
        font = "legacy"
    # Walk the pool independently. Some complete messages have no table slot.
    end = start + len(data[start:stop].rstrip(b"\0"))
    while cursor < end:
        pos = cursor
        refs = ptrs.pop(pos, [])
        key = "title" if title else (f"m{block:02d}_{(refs[0]-start)//4:04d}" if refs else
                                    f"m{block:02d}_u{pos-start:05x}")
        row = entry(key, DATA if title else MESS, data, pos, "mess", font, refs)
        yield row
        cursor += size(data, pos, "mess")
    if cursor != end or ptrs:
        raise ValueError(f"Bad boundary or interior pointer in {block} at {cursor:#x}")


def extract(tree):
    mess = (tree/MESS).read_bytes()
    for i in COPIES:
        if mess[i*BLOCK:(i+1)*BLOCK] != mess[12*BLOCK:13*BLOCK]:
            raise ValueError(f"Block {i} differs from block 12")
    for block in BLOCKS:
        yield from messages(mess, block)
    for i in range(70):
        yield entry(f"m98_{i:04d}", MESS, mess, 98*BLOCK+36*i, "static")
    yield from messages((tree/DATA).read_bytes(), None)
    exe = (tree/EXE).read_bytes()
    for pos in SAVES:
        yield entry(f"save_{pos:04x}", EXE, exe, pos, "save", "save")
    for addr in TILES:
        yield entry(f"x{addr:05x}", EXE, exe, addr-0xF800, "tiles", "exe")
    targets = exe_targets(exe)
    # Two pointers name Show 04. Its unreferenced neighbor is Show 05.
    targets[0x9A0C8-0xF800] = []
    for pos, refs in sorted(targets.items()):
        kind = refs[0][1] if refs else "static"
        yield entry(f"x{pos+0xf800:05x}", EXE, exe, pos, kind,
                    "small" if kind == "small" else "exe", (p for p, _ in refs))


def credit_rows(data):
    """The staff roll is graphics. Preserve cell IDs, including blank rows."""
    if data[4*CHUNK:4*CHUNK+8] != bytes.fromhex("230000c014e11010"):
        raise ValueError("Unexpected BGD dimensions")
    return [unpack_from("<20H", data, 4*CHUNK+8+40*i) for i in range(225)]


def credit_chunks(rows):
    if len(rows) != 225 or any(not 0 <= c < 1024 for row in rows for c in row):
        raise ValueError("Invalid staff roll")
    cel = bytearray.fromhex("220300c000041040")
    for i in range(1024):
        page = i // 256
        cel.extend(pack("<BBHHH", i%16*16, i//16%16*16, 0x7802+page, 0, 11+page*0x4001))
    bgd = bytes.fromhex("230000c014e11010") + b"".join(pack("<20H", *r) for r in rows)
    return cel.ljust(CHUNK, b"\0") + bgd.ljust(CHUNK, b"\0")


FIELDS = "id\tfile\toffset\tkind\tfont\tpointers\tjp\ten"


def tsv(rows):
    scripts = defaultdict(list)
    for r in rows:
        name = r.id[:3] if r.file == MESS else ("exe" if r.file == EXE else "title")
        refs = ",".join(f"{p:x}" for p in r.pointers)
        font = str(r.font) + "".join(f"+{c:04x}" for c in r.preferred)
        fields = [r.id, r.file, f"{r.offset:x}", r.kind, font, refs, r.jp, ""]
        scripts[name].append("\t".join(fields))
    return {name + ".tsv": "\n".join([FIELDS, *lines, ""]) for name, lines in scripts.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT/"work/script")
    args = parser.parse_args()
    rows = list(extract(build.unpack(build.DISC)))
    args.out.mkdir(parents=True, exist_ok=True)
    for name, text in tsv(rows).items():
        dest = args.out / name
        if dest.exists() and any(line.split("\t")[-1] for line in
                                 dest.read_text(encoding="utf8").splitlines()[1:]):
            raise ValueError(f"Refusing to overwrite translations in {dest}")
        dest.write_text(text, encoding="utf8", newline="\n")
    print(f"{len(rows)} entries round-tripped in {args.out}")


if __name__ == "__main__":
    main()
