"""Insert the English script, lettering, graphics, staff roll and movie captions into a freshly unpacked disc."""
import subprocess
import unicodedata
from collections import defaultdict
from struct import pack, pack_into, unpack_from

import numpy as np

import condensed
import credits
import extract as src
import gfx
import latin
import layout
import marker
import movie
import widths

ROOT = src.ROOT
ARMIPS = ROOT / "tools/armips/armips.exe"
FILE = 0x800 - 0x80010000        # EXE: file offset = address + FILE

# Code addresses these directly and writes digits into them: they stay where they are.
PINNED = {"x99824", "x9abec"}
# Numbers the game writes over the blank cells of these, so they keep one halfword and 12 px per cell.
# A list is condensed words and single cells.
TEMPLATES = {
    "x99be4": "    ㍋    ㌔¥",   # N億 N万円: ㍋ reads 00M, ㌔ 0K
    "x99d70": "  /   ",          # month / day
    "x99d94": "+    ㌔¥",       # +N万円
    "x9c1e4": ":  ",             # : N people
    "x9c1f0": "Min   ",          # (at least N people)
    "x9c1cc": "1-  ",            # 1 to N people
}
# Small font: kana cells no English string uses, redrawn with condensed words. Codes in extract.codec("small").
SMALL_TABLE = 0x80098278 + FILE  # u, v per code on the 8x8 sheet
SMALL_FREE = range(38, 70)
SHEET = 975
# Lettering of page 2 the 6 px font leaves free: columns 16-20 of rows 0-12, then rows 13-15.
STRIP_CELLS = [0x2000 | row << 8 | col for row in range(13) for col in range(16, 21)] + \
              [0x2000 | row << 8 | col for row in range(13, 16) for col in range(21)]
# Page 0 hiragana, free once the script is English: the database headings (sprite records) use these.
HEADING_CELLS = [(row, col) for row in (2, 3) for col in range(21)]
FONT0, FONT2 = 736, 738
ABILITY_TABLES = ((0x8009D488, 4), (0x80010D44, 8))
# Memory card title: the game copies 21 bytes, ten full-width letters; the card header holds 64.
SAVE_COPIES = {0x80019504: 0xedc, 0x8006429C: 0x2d48}
SPARE = (latin.SPARE - 0xF800, 0x99B54 - 0xF800)   # file offsets left after the name entry code
LOADER_BYTES = 84                # tools/movie_hook.asm, loader and frame-number stub
MOVIE_SLOT = 39                  # EARTH.MPD: an unused development picture, 33 sectors
MOVIE_SECTORS = 32               # 0x80100000 up to the event script at 0x80110000


def script():
    out = {}
    for path in sorted((ROOT / "script").glob("*.tsv")):
        lines = path.read_text(encoding="utf8").splitlines()
        head = lines[0].split("\t")
        for line in lines[1:]:
            row = dict(zip(head, line.split("\t")))
            out[row["id"]] = row.get("en", "")
    return out


def coded(row, en):
    return layout.render(row.id, row.jp, en) if en else ""


def message(row, en):
    """Bytes of one message for the one-byte engine."""
    if row.id == "x99824":
        return layout.encode(coded(row, en))
    if en:
        return layout.encode(coded(row, en))
    # no English: punctuation and variables as they are, anything Japanese is data nobody sees
    text = unicodedata.normalize("NFKC", row.jp)
    try:
        return layout.encode(text)
    except (ValueError, KeyError):
        close = row.jp[row.jp.rfind("{"):] if row.jp.endswith("}") else "{end}"
        return layout.encode(f"[{row.id}]{close}")


def mess(tree, rows, en):
    data = bytearray((tree / src.MESS).read_bytes())
    blocks = defaultdict(list)
    for r in rows:
        if r.file == src.MESS:
            blocks[r.offset // src.BLOCK].append(r)
    for block in src.BLOCKS:
        start = block * src.BLOCK
        pool = bytearray(blocks[block][0].offset - start)
        placed = {}
        for r in blocks[block]:
            raw = message(r, en.get(r.id))
            if marker.sprite_peak(raw) > latin.SPRITES:
                raise ValueError(f"Too many sprites: {r.id}")
            placed[r.id] = len(pool)
            for ptr in r.pointers:
                pack_into("<I", pool, ptr - start, src.BUFFER + len(pool))
            pool.extend(raw)
        if len(pool) > src.BLOCK:
            raise ValueError(f"MESS {block} too large: {len(pool)}")
        for target in (src.COPIES if block == 12 else (block,)):
            data[target * src.BLOCK:(target + 1) * src.BLOCK] = pool.ljust(src.BLOCK, b"\0")
    for r in blocks[98]:
        if en.get(r.id):
            raw = latin.static(coded(r, en[r.id]))
            if len(raw) > 36:
                raise ValueError(f"{r.id}: {len(raw)} bytes, the record holds 36")
            data[r.offset:r.offset + 36] = raw.ljust(36, b"\0")
    (tree / src.MESS).write_bytes(data)


class Lettering:
    """Condensed words drawn into font cells nothing else shows."""

    def __init__(self):
        self.cells = {}  # bitmap bytes -> halfword code
        self.small = {}  # bitmap bytes -> small font code

    def strip(self, text, count):
        ink = condensed.draw(text)
        if ink.shape[1] > count * 12:
            raise ValueError(f"{text!r} does not fit {count} cells")
        ink = np.pad(ink, ((0, 0), (0, count * 12 - ink.shape[1])))
        out = []
        for i in range(count):
            cell = ink[:, i * 12:i * 12 + 12].tobytes()
            if cell not in self.cells:
                if len(self.cells) == len(STRIP_CELLS):
                    raise ValueError("out of condensed cells")
                self.cells[cell] = STRIP_CELLS[len(self.cells)]
            out.append(self.cells[cell])
        return out

    def small_codes(self, text):
        ink = condensed.draw(text, stretch=range(7))
        ink = np.pad(ink, ((0, 1), (0, -ink.shape[1] % 8)))
        out = []
        for i in range(ink.shape[1] // 8):
            cell = ink[:, i * 8:i * 8 + 8].tobytes()
            if cell not in self.small:
                if len(self.small) == len(SMALL_FREE):
                    raise ValueError("out of small cells")
                self.small[cell] = SMALL_FREE[len(self.small)]
            out.append(self.small[cell])
        return out


def record(words, glyphs, wide=False):
    return pack(f"<HH{len(words)}H", len(words) | (0x8000 if wide else 0), glyphs, *words)


def halfword(c):
    b = latin.byte(c)
    return 0x2000 | (b >> 4) << 8 | b & 15


def static(row, en, lettering):
    """A translated StaticStr: bytes, or halfwords for number templates and condensed words."""
    if row.id in TEMPLATES:
        text = TEMPLATES[row.id]
        color = [0xFFD0 + i for i in range(5) if f"{{color{i}}}" in row.jp]
        if row.id == "x9c1f0":  # "(Need" condensed in two cells; the number goes in the fourth
            if not en.endswith(")"):
                raise ValueError(f"{row.id}: {en!r} has no closing bracket to move past the number")
            words = lettering.strip(en[:-1], 2) + [0, 0] + lettering.strip(")", 1) + [0]
        else:
            words = [0 if c == " " else halfword(c) for c in text]
        return record(color[:1] + words, len(words), wide=True)
    line = coded(row, en)
    if layout.length(line) <= layout.limit(row.id):
        return latin.static(line)
    runs = [p for p in layout.re.split(r"(\{color\d\})", line) if p]
    counts = iter(condensed.cells(line))
    words, glyphs = [], 0
    for run in runs:
        if run.startswith("{color"):
            words.append(0xFFD0 + int(run[6]))
        elif run.strip():
            cells = lettering.strip(run.strip(), next(counts))
            words += cells
            glyphs += len(cells)
    return record(words, glyphs)


def small(row, en, lettering):
    line = coded(row, en).replace("{end}", "")
    if layout.length(line) <= layout.limit(row.id):
        return src.codec("small").encode(line.replace(" ", "　") + "{end}")
    return bytes(lettering.small_codes(line)) + b"\xff"


def encode_exe(rows, en, lettering):
    """(row, bytes) of every EXE string the build writes, in the order lettering cells are handed out."""
    for r in rows:
        if r.kind not in ("mess", "static", "small") or r.id in latin.GRIDS:
            continue
        if r.kind == "mess":
            raw = message(r, en.get(r.id))
            if marker.sprite_peak(raw) > latin.SPRITES:
                raise ValueError(f"Too many sprites: {r.id}")
        elif not en.get(r.id) and r.id not in TEMPLATES:
            continue  # digits and symbols: the original bytes still draw
        else:
            raw = static(r, en.get(r.id), lettering) if r.kind == "static" else small(r, en[r.id], lettering)
        yield r, raw


def pack_exe(data, rows, en, lettering, reserve):
    """Every translated EXE string, packed into the space the Japanese ones took. Returns the reserved address."""
    items, free = [], [list(SPARE)]
    for r, raw in encode_exe(rows, en, lettering):
        size = len(r.encode())
        if r.id in PINNED or not r.pointers:
            if len(raw) > size:
                raise ValueError(f"{r.id} cannot move: {len(raw)} bytes, {size} fit")
            data[r.offset:r.offset + size] = raw.ljust(size, b"\0")  # no Japanese left after the terminator
            continue
        items.append((r, raw))
        free.append([r.offset, r.offset + size])
    spans = []
    for start, end in sorted(free):
        if spans and start <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], end)
        else:
            spans.append([start, end])
    for start, end in spans:
        data[start:end] = bytes(end - start)

    def take(length, align):
        fits = [(end - start, i) for i, (start, end) in enumerate(spans) if end - (start + -start % align) >= length]
        if not fits:
            raise ValueError(f"EXE strings do not fit: {length} more bytes")
        i = min(fits)[1]
        pos = spans[i][0] + -spans[i][0] % align
        if pos > spans[i][0]:
            spans.append([spans[i][0], pos])
        spans[i][0] = pos + length
        return pos

    reserved = take(reserve, 4)
    where = {}
    for r, raw in sorted(items, key=lambda item: (-len(item[1]), item[0].offset)):
        key = (r.kind == "static", raw)
        if key not in where:
            where[key] = take(len(raw), 2 if r.kind == "static" else 1)
            data[where[key]:where[key] + len(raw)] = raw
        for ptr in r.pointers:
            pack_into("<I", data, ptr, src.BASE + where[key])
    return src.BASE + reserved, sum(end - start for start, end in spans)


def headings(data, rows, en, earth):
    cells = iter(HEADING_CELLS)
    blank = None
    for r in rows:
        if r.kind != "tiles":
            continue
        for i in range(7):  # any trailing record of the Japanese is its blank
            if r.jp[i] == "　":
                blank = bytes(data[r.offset + 8 * i:r.offset + 8 * i + 8])
    for r in rows:
        if r.kind != "tiles":
            continue
        text = en[r.id]
        ink = np.zeros((16, -(-len(text) * 6 // 12) * 12), bool)
        for i, c in enumerate(text):
            for x, mask in enumerate(bytes.fromhex(latin.GLYPHS[ord(c) - 32])):
                for y, bit in enumerate(condensed.STRETCH):
                    ink[y + 3, i * 6 + x] = mask >> bit & 1
        count = ink.shape[1] // 12
        if count > 7:
            raise ValueError(f"{r.id}: {text!r} needs {count} records")
        for i in range(7):
            if i < count:
                row, col = next(cells)
                cell(earth, FONT0, row, col, ink[:, i * 12:i * 12 + 12])
                raw = pack("<BB6x", col * 12, row * 16)
            else:
                raw = blank
            data[r.offset + 8 * i:r.offset + 8 * i + 8] = raw


def cell(earth, slot, row, col, ink):
    """One 12x16 cell of a text font: index 0 is ink, 1 transparent (as latin.font)."""
    base = slot * 33 * 2048
    if earth[base:base + 4] != b"TIM\0" or unpack_from("<I", earth, base + 540)[0] != 32780:
        raise ValueError(f"TIM {slot}")
    pixels = np.where(ink, 0, 1).astype(np.uint8)
    for y in range(16):
        start = base + 552 + (row * 16 + y) * 128 + col * 6
        earth[start:start + 6] = bytes(pixels[y, ::2] | pixels[y, 1::2] << 4)


def draw_cells(data, earth, lettering):
    for bitmap, code in lettering.cells.items():
        ink = np.zeros((16, 12), bool)
        ink[3:13] = np.frombuffer(bitmap, np.uint8).reshape(10, 12)
        cell(earth, FONT2, code >> 8 & 15, code & 255, ink)
    if not lettering.small:
        return
    tim = gfx.load(earth, SHEET)
    u, v = data[SMALL_TABLE + 2 * 10 + 2], data[SMALL_TABLE + 2 * 10 + 3]  # "A"
    letter = tim.index[v:v + 8, u:u + 8]
    values, counts = np.unique(letter, return_counts=True)
    ground = values[counts.argmax()]
    ink = max((n, value) for value, n in zip(values, counts) if value != ground)[1]
    for bitmap, code in lettering.small.items():
        u, v = data[SMALL_TABLE + 2 * code], data[SMALL_TABLE + 2 * code + 1]
        pixels = np.frombuffer(bitmap, np.uint8).reshape(8, 8)
        tim.index[v:v + 8, u:u + 8] = np.where(pixels, ink, ground)
    gfx.store(earth, tim)


def abilities(data):
    rects = [tuple(map(int, c[1].split(","))) for _, c in gfx.rows("abilities") if c[3] != "-"]
    assert len(rects) == 18
    for table, stride in ABILITY_TABLES:
        for i, (u, v, w, _) in enumerate(rects):
            pos = table + FILE + i * stride
            data[pos:pos + 2] = bytes((u, v))
            pack_into("<H" if stride == 4 else "<B", data, pos + 2, w)


def summary_columns(data):
    """The plan summary's lineup: columns 32 px apart leave no gap after a four-cell name or MAGAZINES."""
    for table, entries, old, new in ((0x80011A58, 6, (144, 176, 208), (144, 180, 216)),  # member names
                                     (0x80011A74, 4, (144, 176), (144, 184))):           # media
        for i in range(entries):
            pos = table + FILE + 4 * i
            x, = unpack_from("<H", data, pos)
            pack_into("<H", data, pos, new[old.index(x)])


def title_bytes(en, offset):
    """The full-width, Shift-JIS memory card title of one save field."""
    title = "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else "\u3000" if c == " " else c
                    for c in en[f"save_{offset:04x}"]).encode("cp932")
    if len(title) > 62:
        raise ValueError(f"save title: {len(title)} bytes, 62 fit")
    return title


def save_code(address):
    """The instructions that replace the lwl/lwr/swl/swr copy, up to the `sb a3, 0x14(v0)`."""
    hi, lo = (address + 0x8000) >> 16, address & 0xFFFF
    words = [
        0x3C090000 | hi,     # lui t1
        0x25290000 | lo,     # addiu t1, t1
        0x24470004,          # addiu a3, v0, 4
        0x24480004 + 44,     # addiu t0, v0, 48
        0x91260000,          # lbu a2, 0(t1)
        0x25290001,          # addiu t1, 1
        0xA0E60000,          # sb a2, 0(a3)
        0x24E70001,          # addiu a3, 1
        0x14E8FFFB,          # bne a3, t0, the lbu
        0x00000000,
    ]
    return pack(f"<{len(words)}I", *words).ljust(0x4C, b"\0")


def save_title(data, en, address):
    """Copy the whole full-width title from `address` instead of the 21 bytes of the Japanese."""
    for offset in SAVE_COPIES.values():
        title = title_bytes(en, offset)
        data[offset:offset + 32] = title[:32].ljust(32, b"\0")
    raw = title.ljust(44, b"\0")
    assert len(raw) == 44
    data[address + FILE:address + FILE + 44] = raw
    for code in SAVE_COPIES:
        data[code + FILE:code + FILE + 0x4C] = save_code(address)


def rects(caption):
    """The pixels movie.draw changes, as flat rectangles (x, y, width, height, colour 0-3 of movie_hook.asm)."""
    canvas = np.full((240, 320, 3), 128, np.uint8)
    movie.draw(canvas, caption)
    grey = canvas[..., 0]
    panel, layers = 1, [(0, grey == 0), (2, grey == 255)]
    if caption.flag == "logo":  # a white card, then the ink and the red seal in the two colours of this fade step
        ink, seal = movie.logo()
        panel, layers = 2, [(3, ink), (1, seal)]
    out = []
    if caption.flag != "gloss":  # the panel is one rectangle under the letters
        x, y, w, h = caption.box
        out += [(x, top, w, min(15, y + h - top), panel) for top in range(y, y + h, 15)]
    for colour, mask in layers:
        open_runs = {}  # (x, width) -> [y, height]
        for y in range(241):
            edges = np.flatnonzero(np.diff(np.r_[0, mask[y].astype(np.int8), 0])) if y < 240 else []
            runs = {(int(a), int(b - a)) for a, b in zip(edges[::2], edges[1::2])}
            for key in [k for k, (_, h) in open_runs.items() if k not in runs or h == 15]:
                top, h = open_runs.pop(key)
                out.append((key[0], top, key[1], h, colour))
            for key in runs:
                if key in open_runs:
                    open_runs[key][1] += 1
                else:
                    open_runs[key] = [y, 1]
    return out


def caption_data(address):
    """The caption table and rectangles as movie_hook.asm reads them, loaded at `address`."""
    caps = movie.steps(movie.captions())
    lists, blobs = {}, bytearray()
    table = bytearray()
    start = address + 12 * len(caps)
    for c in caps:
        words = [x | y << 9 | w << 17 | h << 26 | colour << 30 for x, y, w, h, colour in rects(c)]
        raw = pack(f"<{len(words)}I", *words)
        if raw not in lists:
            lists[raw] = start + len(blobs)
            blobs += raw
        table += pack("<BBHHHI", c.movie, c.grey, c.first, c.last, len(words), lists[raw])
    return len(caps), bytes(table + blobs)


def movie_hook(tree, loader, earth):
    work = tree.parent / "movie"  # beside the tree, so two builds don't share it
    work.mkdir(parents=True, exist_ok=True)
    blob, captions = work / "blob.bin", work / "captions.bin"

    def assemble(count, data, sectors):
        captions.write_bytes(data)
        args = [ARMIPS, ROOT / "tools/movie_hook.asm"]
        for name, value in (("LOADER", loader), ("SECTOR", MOVIE_SLOT * 33), ("SECTORS", sectors),
                            ("COUNT", count)):
            args += ["-equ", name, str(value)]
        for name, path in (("EXE", tree / src.EXE), ("BLOB", blob), ("CAPFILE", captions)):
            args += ["-strequ", name, path.as_posix()]
        subprocess.run(args, check=True, cwd=work)

    exe = (tree / src.EXE).read_bytes()
    # the table holds absolute addresses, so assemble once to learn where it starts
    count, data = caption_data(0x80100000)
    assemble(count, data, 1)
    size = len(blob.read_bytes())
    start = 0x80100000 + size - len(data)
    sectors = -(-size // 2048)
    if sectors > MOVIE_SECTORS:
        raise ValueError(f"movie captions need {size} bytes")
    (tree / src.EXE).write_bytes(exe)
    count, data = caption_data(start)
    assemble(count, data, sectors)
    raw = blob.read_bytes()
    pos = MOVIE_SLOT * 33 * 2048
    earth[pos:pos + sectors * 2048] = raw.ljust(sectors * 2048, b"\0")
    return len(raw)


class Writes:
    """What each build step wrote, as romdiff.py --writes reads it: two steps may not touch the same byte."""

    def __init__(self, **files):
        self.seen = {name: bytes(data) for name, data in files.items()}
        self.lines = {name: [] for name in files}
        self.held = {}  # writer -> (file, start, end): space an earlier step clears for it, logged as its own write

    def step(self, writer, name, data):
        data = bytearray(data)
        for owner, (file, start, end) in self.held.items():
            if file == name and owner != writer:
                data[start:end] = self.seen[name][start:end]
        self.held.pop(writer, None)
        before, after = (np.frombuffer(b, np.uint8) for b in (self.seen[name], data))
        at = np.flatnonzero(before != after)
        for run in np.split(at, np.flatnonzero(np.diff(at) > 1) + 1):
            if len(run):
                start, end = int(run[0]), int(run[-1]) + 1
                self.lines[name].append(f"{start:x} {self.seen[name][start:end].hex()} {bytes(data[start:end]).hex()} {writer}")
        self.seen[name] = bytes(data)

    def save(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        for name, lines in self.lines.items():
            (folder / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")


def insert(tree):
    rows = list(src.extract(tree))
    en = script()
    lettering = Lettering()
    writes = Writes(**{name: (tree / name).read_bytes() for name in (src.EXE, src.MESS, src.DATA, "EARTH.MPD")})
    mess(tree, rows, en)
    writes.step("messages", src.MESS, (tree / src.MESS).read_bytes())

    exe_rows = [r for r in rows if r.file == src.EXE]
    data = bytearray((tree / src.EXE).read_bytes())
    latin.engine(data)
    writes.step("engine", src.EXE, data)
    for index, name in enumerate(latin.GRIDS):
        raw = latin.keyboard(index)
        pos = 0x998cc - 0xf800 + 108 * index
        data[pos:pos + 108] = raw
        for ptr in next(r for r in exe_rows if r.id == name).pointers:
            pack_into("<I", data, ptr, src.BASE + pos)
    writes.step("keyboard", src.EXE, data)
    reserve = LOADER_BYTES + 44
    address, spare = pack_exe(data, exe_rows, en, lettering, reserve)
    loader = address + FILE
    writes.held = {"movie hook": (src.EXE, loader, loader + LOADER_BYTES),
                   "save title": (src.EXE, loader + LOADER_BYTES, loader + reserve)}
    writes.step("strings", src.EXE, data)
    abilities(data)
    writes.step("abilities", src.EXE, data)
    summary_columns(data)
    writes.step("columns", src.EXE, data)
    save_title(data, en, address + LOADER_BYTES)
    writes.step("save title", src.EXE, data)

    original = (tree / "EARTH.MPD").read_bytes()
    earth = bytearray(original)
    gfx.apply(earth)
    writes.step("redraws", "EARTH.MPD", earth)
    latin.font(earth)
    writes.step("font", "EARTH.MPD", earth)
    headings(data, exe_rows, en, earth)
    writes.step("headings", src.EXE, data)
    writes.step("headings", "EARTH.MPD", earth)
    draw_cells(data, earth, lettering)
    writes.step("condensed", "EARTH.MPD", earth)

    pack_data = bytearray((tree / src.DATA).read_bytes())
    title = next(r for r in rows if r.file == src.DATA)
    raw = message(title, en[title.id])
    if len(raw) > len(title.encode()):
        raise ValueError("title menu fallback too long")
    size = len(title.encode())
    pack_data[title.offset:title.offset + size] = raw.ljust(size, b"\0")
    writes.step("title text", src.DATA, pack_data)
    tiles = credits.apply(earth, pack_data)
    writes.step("credits", src.DATA, pack_data)
    writes.step("credits", "EARTH.MPD", earth)
    (tree / src.DATA).write_bytes(pack_data)

    (tree / src.EXE).write_bytes(data)
    size = movie_hook(tree, address, earth)
    writes.step("movie hook", src.EXE, (tree / src.EXE).read_bytes())
    writes.step("movie captions", "EARTH.MPD", earth)
    (tree / "EARTH.MPD").write_bytes(earth)
    writes.save(tree.parent / "writes")
    widths.english(tree, rows, en, TEMPLATES, tree.parent / "width_en")
    print(f"EXE string space left {spare}, condensed cells {len(lettering.cells)}/{len(STRIP_CELLS)}, "
          f"small {len(lettering.small)}, roll tiles {tiles}, movie captions {size} bytes")
