"""Half-width font and R3000 instruction edits for SLPS_020.24."""
from struct import pack_into, unpack_from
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
# Message bytes 01.. on the free first row of page 2
SYMBOLS = dict(zip("💧♪♥○×△□¥", "183c3f3c18 30303f0204 0e1f3e1f0e 1c2222221c 2214081422 302c222c30 3e2222223e 15167c1615".split()))
KEYS = " " + ascii_letters + digits + "-.!?'&/+*#@:$%<>"
GRIDS = ("x998cc", "x999a4", "x99a7c")
LOOKUP = 0x99A10
SPRITES = 144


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


def keyboard(index):
    # 15 selectable columns with two visual gutters. Bottom right ends entry.
    source = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
              "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
              "0123456789-.!?'&/+*#@:$%<>ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")[index]
    source = (source + KEYS[63:] + ascii_letters)[:89] + ">"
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
        cols = bytes.fromhex([*SYMBOLS.values()][code-1] if code < 32 else GLYPHS[ord(c)-32])
        assert len(cols) == 5 and max(cols) < 128
        for y in range(16):
            start = base+552+((code & 240)+y)*128+(code & 15)*6
            pixels = [1]*12
            if 3 <= y < 13:
                bit = (0, 1, 1, 2, 3, 4, 4, 5, 5, 6)[y-3]
                for x, mask in enumerate(cols):
                    if mask >> bit & 1:
                        pixels[x + (3 if code >= 128 else 0)] = 0
            earth[start:start+6] = bytes(a+b*16 for a, b in zip(pixels[::2], pixels[1::2]))


def engine(exe):
    def edit(pc, *words):
        pack_into(f'<{len(words)}I', exe, pc-0xf800, *words)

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
    # StaticStr count bit 15 selects 12 px for numeric templates. The game
    # overwrites sprites at fixed indices with 12px digits after drawing.
    edit(0x178cc, 0x00124bc2,  # srl t1,s2,15
         0x00061040, 0x00461021,  # sll v0,a2,1 / addu v0,v0,a2
         0x01221004,  # sllv v0,v0,t1
         0x97a30038, 0x00021040,  # lhu v1,38(sp) / sll v0,v0,1
         0x00621821, 0xa483ffee,  # addu v1,v1,v0 / sh v1,-18(a0)
         0x97a2003a, 0xaca00000)  # lhu v0,3a(sp) / sw zero,0(a1)
    edit(0x17964, 0x32427fff, 0x00e2102b)  # andi v0,s2,7fff / sltu v0,a3,v0
    immediate(0x154ac, 102, SPRITES)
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
    for pc, old, c in zip((0x1462c, 0x1466c, 0x14674), (0x20f, 0x400, 0x202), "Tom"):
        immediate(pc, old, glyph(c))

    # Name entry selects a byte at row*18 + column (s2 already includes
    # gutters). Convert to a standard halfword with the table after the grids.
    edit(0x2d4f0,
         0x00051100, 0x00451021, 0x00021040,  # v0 = row * 18
         0x00521021, 0x00c23021, 0x90c50000,  # +s2, add base, lbu a1
         0x3c03800a, 0x00052840, 0x00652821,  # v1 = 800a0000, index * 2
         0x94a50000 | ((LOOKUP-256) & 65535),  # lhu a1,lookup-256(a1)
         0x3c03800c, 0,  # lui v1,800c / nop
         0x00101040, 0x00431021, 0xa440a3ce, 0xa445a3cc)
    for i, c in enumerate(KEYS):
        pack_into('<H', exe, LOOKUP-0xf800+i*2, glyph(c))
    for i in range(3):
        pack_into('<6H', exe, 0x9abc8-0xf800+i*12, *([0x7fff]*6))
