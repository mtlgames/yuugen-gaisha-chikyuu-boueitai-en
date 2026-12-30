"""Half-width font and R3000 instruction edits for SLPS_020.24."""
import re
from struct import pack, unpack_from
from string import ascii_letters, digits

# Five columns, bit 0 at top. Stretch ascenders and stems to 10 scanlines.
# Each row starts at an ASCII multiple of 16.
GLYPHS = """
0000000000 00005f0000 0007000700 147f147f14 242a7f2a12 2313086462 3649552250 0000030000
001c224100 0041221c00 14083e0814 08083e0808 0040300000 0808080808 0000600000 2010080402
3e5149453e 00427f4000 6249514946 2241494936 1814127f10 2745454539 3e49494930 0161190503
3649494936 064949493e 0000360000 0040360000 0814224100 1414141414 0041221408 0201510906
3e415d553e 7e0909097e 7f49494936 3e41414122 7f4141221c 7f49494941 7f09090901 3e4149497a
7f0808087f 00417f4100 2040413f01 7f08142241 7f40404040 7f020c027f 7f0408107f 3e4141413e
7f09090906 3e4151215e 7f09192946 2649494932 01017f0101 3f4040403f 1f2040201f 3f4038403f
6314081463 0304780403 6151494543 007f414100 0204081020 0041417f00 0402010204 4040404040
0001020000 2054545478 7f44444438 3844444420 384444447f 3854545418 087e090102 0c5252523e
7f04040478 00447d4000 2040443d00 7f10284400 00417f4000 7c04180478 7c08040478 3844444438
7c14141408 081414147c 7c08040408 4854545424 043f444420 3c4040207c 1c2040201c 3c4030403c
4428102844 0c5050503c 4464544c44 0008364100 00007f0000 0041360800 0804081008
""".split()
STRETCH = (0, 1, 1, 2, 3, 4, 4, 5, 5, 6)  # scanline -> row of GLYPHS
# Letters that reach below the line, and punctuation a stretched dot would spoil. Bit 0 is scanline 3 of the cell, where
# the letters above start; bit 9 is the base line and bits 10-12 the three scanlines under it.
SCANLINES = {
    "2": (0x306, 0x281, 0x241, 0x221, 0x21E),  # stretched, its slope reads as the hook of a question mark
    ".": (0, 0x300, 0x300, 0, 0),
    ",": (0, 0xB00, 0x700, 0, 0),
    ":": (0, 0x330, 0x330, 0, 0),
    ";": (0, 0xB30, 0x730, 0, 0),
    "g": (0x09F0, 0x1208, 0x1208, 0x1208, 0x0FF8),
    "j": (0x0800, 0x1000, 0x1008, 0x0FFB, 0),
    "p": (0x1FF8, 0x0208, 0x0208, 0x0208, 0x01F0),
    "q": (0x01F0, 0x0208, 0x0208, 0x0208, 0x1FF8),
    "y": (0x09F8, 0x1200, 0x1200, 0x1200, 0x0FF8),
}
# Message bytes 01.. on the free first row of page 2. The first two fill a 12 px cell in static text:
# ㍋ reads "00M" and ㌔ "0K". The game splits money at 億 and 万, so "1 ㍋ 2345 ㌔" is 100M 23450K yen.
WIDE = 2
SYMBOLS = dict(zip("㍋㌔💧♪♥○×△□¥", (
    "7f417f007f417f007f067f 003e4141413e007f08146300 183c3f3c18 30303f0204 0e1f3e1f0e 1c2222221c 2214081422 "
    "302c222c30 3e2222223e 15167c1615").split()))
KEYS = " " + ascii_letters + digits + "-.!?'&/+*#@:$%,>"  # the last one is the END key and types nothing
END = tuple(int(c, 16) for c in "3FE 222 222 0 3FE 070 3FE 0 3FE 202 1FC".split())  # its picture, as in SCANLINES
TABS = ("ABCDEFGHIJKLMNOPQRSTUVWXYZ".ljust(45) + digits,  # 15 keys a line, six lines
        "abcdefghijklmnopqrstuvwxyz".ljust(45) + digits,
        digits.ljust(15) + KEYS[63:-1])
KEY_MASK = 0x9abc8          # one halfword a line, one bit a key: the keys that can be pressed
GRIDS = ("x998cc", "x999a4", "x99a7c")
LOOKUP = 0x99A10            # name entry: key -> halfword, in the space of the kana grids
STUB = 0x99AB0              # behind the 80 keys: code of draw_static_str, up to SPARE
SPARE = STUB + 32 * 4       # free again up to 0x99B54
BYTES = 0x4000              # StaticStr count flag: one byte per code
HALF = 0x2000               # StaticStr count flag: halfwords 6 px apart, a 12 px cell being followed by an empty one
COUNT = 0x1FFF              # the count itself
SPRITES = 144
DAY = 0x119b0                # the activity day's date, a StaticStr of six cells
DATE = (1, 1, 0x10f, 1, 1, 0)  # month, the game's own full-width slash, day, blank
WINDOWS = (0x2263c, 0x241b8, 0x25664, 0x267ec, 0x2738c, 0x28198, 0x28d38, 0x296c4, 0x2a264)


def glyph(c):
    """Keep the original halfword format in names, save RAM and StaticStr."""
    if not ' ' <= c <= '~':
        raise ValueError(c)
    return 0x2000 | (ord(c) >> 4) << 8 | (ord(c) & 15)


def byte(c):
    """The message engine's one-byte code for a character."""
    if c in SYMBOLS:
        return 1 + list(SYMBOLS).index(c)
    if not ' ' <= c <= '~':
        raise ValueError(f"no glyph for {c!r}")
    return ord(c)


def columns(c):
    """One 13-bit mask per pixel column of a character, bit 0 at scanline 3 of its cell."""
    if c in SCANLINES:
        return SCANLINES[c]
    rows = bytes.fromhex(SYMBOLS[c] if c in SYMBOLS else GLYPHS[ord(c) - 32])
    return tuple(sum((mask >> bit & 1) << y for y, bit in enumerate(STRETCH)) for mask in rows)


def static(text):
    """A StaticStr record in the byte form of the patched draw_static_str. NUL is a blank 12 px cell for a digit."""
    raw, glyphs = bytearray(), 0
    for part in re.split(r"(\{color\d\})", text):
        if part.startswith("{color"):
            raw.append(0xD0 + int(part[6]))
        else:
            raw.extend(0 if c == "\0" else byte(c) for c in part)
            glyphs += len(part)
    return pack("<HH", len(raw) | BYTES, glyphs) + raw + b"\0" * (len(raw) & 1)


def keyboard(index):
    # 15 selectable columns with two visual gutters. Bottom right ends entry.
    source = TABS[index].ljust(89) + KEYS[-1]
    lines = [" ".join(source[i+j:i+j+5] for j in (0, 5, 10)) for i in range(0, 90, 15)]
    return b'\xfc'.join(bytes(128+KEYS.index(c) for c in line) for line in lines) + b'\xfe'


def font(earth):
    # Wrapped TIM 738. Index 1 is transparent and 0 is full CLUT intensity.
    base = 0x5F22 * 2048
    if earth[base:base+4] != b'TIM\0' or unpack_from('<I', earth, base+540)[0] != 32780:
        raise ValueError("TIM 738")
    assert len(GLYPHS) == 95 and len(KEYS) <= 80
    # The date writer uses zero for a leading space.
    for y in range(16):
        earth[base+552+y*128:base+558+y*128] = b'\x11'*6
    for code in [*range(1, 1+len(SYMBOLS)), *range(32, 127), *range(128, 128+len(KEYS))]:
        c = chr(code) if code < 128 else KEYS[code-128]
        end = code == 127+len(KEYS)
        cols = END if end else columns([*SYMBOLS][code-1] if code < 32 else c)
        assert len(cols) == 5 or (code <= WIDE or end) and len(cols) < 13
        for y in range(16):
            start = base+552+((code & 240)+y)*128+(code & 15)*6
            pixels = [1]*12
            if y >= 3:
                for x, mask in enumerate(cols):
                    if mask >> (y-3) & 1:
                        pixels[x + (3 if code >= 128 and not end else 0)] = 0
            earth[start:start+6] = bytes(a+b*16 for a, b in zip(pixels[::2], pixels[1::2]))


def engine(exe):
    def edit(pc, *words):
        exe[pc-0xf800:pc-0xf800+4*len(words)] = pack(f'<{len(words)}I', *words)

    def immediate(pc, old, new):
        word, = unpack_from('<I', exe, pc-0xf800)
        if (word & 65535) != old:
            raise ValueError(f"Unexpected instruction at {pc:x}")
        edit(pc, (word & 0xffff0000) | new)

    # Read byte controls D0..FF, retaining the original jump table and handlers.
    edit(0x15904, 0x90420000, 0x2403ff30)  # lbu v0,0(v0) / li v1,-208
    edit(0x16260, 0x90420000)
    edit(0x162c8, 0x90630000)
    immediate(0x16268, 0xffe0, 0xe0)
    immediate(0x162d4, 0xffd0, 0xd0)
    for pc in (0x1597c, 0x15c58, 0x15fc0, 0x15ff4, 0x16058, 0x1627c, 0x162cc, 0x16554):
        immediate(pc, 2, 1)

    # v0 = current sprite at 16400. Reuse it instead of computing it three
    # more times. No load result is consumed in the following instruction.
    uv = [
        0x8cc30004,  # lw v1,4(a2)          text pointer
        0x2404001b,  # li a0,1b             page 2
        0x90650000,  # lbu a1,0(v1)
        0xa444000c,  # sh a0,0xc(v0)
        0x30a300f0,  # andi v1,a1,f0
        0xa043000f,  # sb v1,15(v0)         v
        0x30a3000f,  # andi v1,a1,f
        0x00032040,  # sll a0,v1,1
        0x00832021,  # addu a0,a0,v1
        0x00042080,  # sll a0,a0,2
        0xa044000e,  # sb a0,14(v0)         u
        0x000541c2,  # srl t0,a1,7          keyboard uses full cells
        0x00081840,  # sll v1,t0,1
        0x00684021,  # addu t0,v1,t0
        0x00084040,  # sll t0,t0,1
        0x25080006,  # addiu t0,t0,6
    ]
    edit(0x16404, *uv, *([0]*(34-len(uv))))
    edit(0x16548, 0x00481021)  # addu v0,v0,t0
    immediate(0x15f70, 12, 6)
    # draw_static_str: count bit 14 marks our byte strings. Strings the game builds itself (digit templates)
    # keep halfwords and 12 px. The stub turns a byte into the halfword code (t3) and keeps the cursor (t4).
    # The game overwrites the sprites of blank cells with 12 px digits after drawing.
    # The delay slot must not load from s0: it is odd on every second byte of a byte string.
    edit(0x178a4, 0x08000000 | STUB >> 2, 0x00065840)  # j STUB / sll t3,a2,1
    edit(STUB,
         0x32494000,  # andi t1,s2,4000
         0x15200008,  # bne t1,zero,bytes
         0x01665821,  # addu t3,t3,a2
         0x96030000,  # lhu v1,0(s0)           halfword strings only, used later
         0x32492000,  # andi t1,s2,2000
         0x11200002,  # beq t1,zero,full
         0x000b5080,  # sll t2,t3,2           original strings: x = index * 12
         0x000b5040,  # sll t2,t3,1           HALF strings: index * 6
         # full:
         0x08000000 | STUB + 29*4 >> 2,  # j out
         0x00605821,  # move t3,v1
         # bytes:
         0x14e00002,  # bne a3,zero,next
         0x92030000,  # lbu v1,0(s0)
         0x00006021,  # move t4,zero          first code: cursor = 0
         # next:
         0x2610ffff,  # addiu s0,s0,-1        the loop adds 2
         0x2c6200d0,  # sltiu v0,v1,d0
         0x1040000d,  # beq v0,zero,out
         0x346bff00,  # ori t3,v1,ff00        a colour as the original halfword
         0x01805021,  # move t2,t4
         0x2c620000 | WIDE+1,  # sltiu v0,v1,WIDE+1
         0x10400002,  # beq v0,zero,narrow
         0x258c0006,  # addiu t4,t4,6
         0x258c0006,  # addiu t4,t4,6         blank digit cells and the wide tiles
         # narrow:
         0x10600006,  # beq v1,zero,out
         0x00005821,  # move t3,zero          blank cell: original page, first tile
         0x306b00f0,  # andi t3,v1,f0
         0x000b5900,  # sll t3,t3,4
         0x3062000f,  # andi v0,v1,f
         0x01625825,  # or t3,t3,v0
         0x356b2000,  # ori t3,t3,2000
         # out:
         0x01601821,  # move v1,t3
         0x08005e2b,  # j 800178ac
         0x3402ffd4)  # ori v0,zero,ffd4
    edit(0x178cc, 0x97a20038, 0, 0x004a1021, 0xa482ffee, 0, 0, 0, 0,  # sprite x = lhu 38(sp) + t2
         0x97a2003a, 0xaca00000)  # lhu v0,3a(sp) / sw zero,0(a1)
    edit(0x178f8, 0x316300ff)  # andi v1,t3,ff
    edit(0x17910, 0x01601821)  # move v1,t3
    edit(0x17938, 0x01601021)  # move v0,t3
    edit(0x17964, 0x32420000 | COUNT, 0x00e2102b)  # andi v0,s2,COUNT / sltu v0,a3,v0
    immediate(0x154ac, 102, SPRITES)
    # The schedule's sliding windows move their StaticStrs by writing each sprite's x again: window + index * 12.
    for pc in WINDOWS:
        word, = unpack_from('<I', exe, pc-0xf800)
        if word not in (0x00031880, 0x00021080):  # sll v1,v1,2 / sll v0,v0,2
            raise ValueError(f"Unexpected instruction at {pc:x}")
        edit(pc, word ^ 0xc0)  # index * 3 shifted by 1 instead of 2
    # Schedule writes the date directly to 80099824 before opening slot 0.
    # Change each sh (including the four blank tens) to sb at the new index.
    for tens, blank, units, offset in (
            (0x21d54, 0x21d70, 0x21d94, 2), (0x21dd4, 0x21dec, 0x21e10, 16),
            (0x21e50, 0x21e68, 0x21e8c, 5), (0x21ecc, 0x21ee4, 0x21f08, 19)):
        immediate(tens-8, 1, 48)
        immediate(units-4, 1, 48)
        edit(tens, 0xa0820000 | offset)
        edit(blank, 0xa0800000 | offset)
        edit(units, 0xa0820000 | (offset+1))
    # The day screen copies "  月  日" from the read-only data and fills in the digits: "  /  " instead.
    if exe[DAY-0xf800:DAY-0xf800+16] != pack("<8H", 6, 6, 1, 1, 0x1812, 1, 1, 0xf03):
        raise ValueError("Unexpected date template")
    exe[DAY-0xf800+4:DAY-0xf800+16] = pack("<6H", *DATE)
    for pc, old, c in zip((0x1462c, 0x1466c, 0x14674), (0x20f, 0x400, 0x202), "Tom"):
        immediate(pc, old, glyph(c))

    # Name entry selects a byte at row*18 + column (s2 already includes
    # gutters). Convert to a standard halfword with the table after the grids.
    edit(0x2d4f0,
         0x000510c0, 0x00451021, 0x00021040,  # v0 = row * 18
         0x00521021, 0x00c23021, 0x90c50000,  # +s2, add base, lbu a1
         0x3c03800a, 0x00052840, 0x00652821,  # v1 = 800a0000, index * 2
         0x94a50000 | ((LOOKUP-256) & 65535),  # lhu a1,lookup-256(a1)
         0x3c03800c, 0,  # lui v1,800c / nop
         0x00101040, 0x00431021, 0xa440a3ce, 0xa445a3cc)
    # Change Pilot (Board) screen: stack Required / License / Can(not) board cleanly inside y=15..48 at x=214,
    # and draw the four pilot stats with the 8x8 number drawer (0x8005F240) beside KNOWLEDGE..ATHLETICS in atlas 963.
    immediate(0x4e458, 0x12, 0x0d)
    for pc in (0x4e4b4, 0x4e4c8, 0x4e4d4, 0x4e4e0):
        immediate(pc, 0xe2, 0xd6)
    immediate(0x4e4ec, 0x12, 0x18)
    immediate(0x4e520, 0x22, 0x23)
    for pc_x, old_x, pc_y, old_y, new_y, pc_jal in (
            (0x4e760, 0xd2, 0x4e764, 0x61, 0x61, 0x4e770),
            (0x4e784, 0xd2, 0x4e788, 0x73, 0x69, 0x4e794),
            (0x4e7a8, 0xfc, 0x4e7ac, 0x61, 0x71, 0x4e7b8),
            (0x4e7cc, 0xfc, 0x4e7d0, 0x73, 0x79, 0x4e7dc)):
        immediate(pc_x, old_x, 0x100)
        if old_y != new_y:
            immediate(pc_y, old_y, new_y)
        edit(pc_jal, 0x0c000000 | (0x5f240 >> 2))
    for i, c in enumerate(KEYS):
        exe[LOOKUP-0xf800+i*2:LOOKUP-0xf800+i*2+2] = pack('<H', glyph(c))
    keys = "".join(tab.ljust(89) + KEYS[-1] for tab in TABS)
    lines = [keys[i:i+15] for i in range(0, 270, 15)]
    exe[KEY_MASK-0xf800:KEY_MASK-0xf800+36] = pack("<18H", *(sum((c != " ") << i for i, c in enumerate(line)) for line in lines))
