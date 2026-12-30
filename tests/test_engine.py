"""The patched draw_static_str on a CPU that faults on unaligned loads, both record formats."""
import sys
from pathlib import Path
from struct import pack, unpack_from

import pytest
from unicorn import Uc, UC_ARCH_MIPS, UC_HOOK_CODE, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
from unicorn.mips_const import UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_PC, UC_MIPS_REG_RA, UC_MIPS_REG_SP, UC_MIPS_REG_V0

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import latin

ALLOC, DONE, RECORD, OUT, SPRITE = 0x80092220, 0x80001000, 0x80180000, 0x80181000, 0x80182000


def draw(record):
    """(glyph count, sprites) that draw_static_str makes of one record. x = 100, y = 50."""
    exe = bytearray((ROOT / "work/disc/tree/SLPS_020.24").read_bytes())
    latin.engine(exe)
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 + UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)  # kseg0: unicorn runs at 0x80xxxxxx and maps it to the low physical address
    phys = 0x1FFFFFFF
    cpu.mem_write(0x80010000 & phys, bytes(exe[0x800:]))
    cpu.mem_write(RECORD & phys, record)

    def alloc(uc, address, size, data):
        uc.reg_write(UC_MIPS_REG_V0, SPRITE)
        uc.reg_write(UC_MIPS_REG_PC, uc.reg_read(UC_MIPS_REG_RA))

    cpu.hook_add(UC_HOOK_CODE, alloc, begin=ALLOC, end=ALLOC)
    for reg, value in ((UC_MIPS_REG_A0, OUT), (UC_MIPS_REG_A1, RECORD), (UC_MIPS_REG_SP, 0x801F0000),
                       (UC_MIPS_REG_RA, DONE)):
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_MIPS_REG_A0 + 2, 100)  # a2 = x
    cpu.reg_write(UC_MIPS_REG_A0 + 3, 50)   # a3 = y
    cpu.emu_start(0x80017838, DONE, count=20000)
    assert cpu.reg_read(UC_MIPS_REG_PC) == DONE
    glyphs = unpack_from("<I", cpu.mem_read((OUT + 4) & phys, 4))[0]
    return glyphs, bytes(cpu.mem_read(SPRITE & phys, glyphs * 0x24))


@pytest.mark.parametrize("record,glyphs", [
    (latin.static("1 2 3 days"), 10),       # odd and even byte positions
    (latin.static("{color1}AB"), 2),
    (pack("<HH3H", 0x8000 | 3, 3, 0x2041, 0, 0x2042), 3),  # halfwords, 12 px template
])
def test_static_strings_draw_without_unaligned_loads(record, glyphs):
    count, sprites = draw(record)
    assert count == glyphs and any(sprites)


def test_condensed_activities_keep_their_place_in_a_sliding_window():
    """The window puts sprite i at i * 6: a condensed activity must be drawn that way from the start."""
    from collections import namedtuple
    import insert
    row = namedtuple("Row", "id jp")("x9a35c", "テロ鎮圧{color3}空港")
    record = insert.static(row, "Counterterrorism {color3}Airport", insert.Lettering())
    count, sprites = draw(record)
    xs = [unpack_from("<h", sprites, i * 0x24 + 4)[0] for i in range(count)]
    assert [x - xs[0] for x in xs] == [i * 6 for i in range(count)]
    cells = [i for i in range(count) if unpack_from("<H", record, 4 + 2 * (i + (i > count // 2 + 3)))[0]]
    assert count % 2 and 0 in cells


def test_sliding_windows_keep_the_six_pixel_pitch():
    """Each place that moves a window's text writes x = window + index * 6, as draw_static_str drew it."""
    exe = bytearray((ROOT / "work/disc/tree/SLPS_020.24").read_bytes())
    latin.engine(exe)
    for pc in latin.WINDOWS:
        words = unpack_from("<12I", exe, pc - 0xf800 - 24)
        shifts = [w >> 6 & 31 for w in words if w and w >> 26 == 0 and w & 0x3F == 0]
        assert unpack_from("<I", exe, pc - 0xf800)[0] >> 6 & 31 == 1 and 1 in shifts[:-1], hex(pc)


def test_name_entry_row_stride_selects_every_row():
    """Row stride in name entry is 18 bytes (17 visible cols + newline), so rows 1-5 select their real glyphs."""
    from unicorn.mips_const import UC_MIPS_REG_A2, UC_MIPS_REG_S0, UC_MIPS_REG_S2
    exe = bytearray((ROOT / "work/disc/tree/SLPS_020.24").read_bytes())
    latin.engine(exe)
    for i in range(3):
        pos = 0x998cc - 0xf800 + 108 * i
        exe[pos:pos + 108] = latin.keyboard(i).ljust(108, b"\0")[:108]
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 + UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    phys = 0x1FFFFFFF
    cpu.mem_write(0x80010000 & phys, bytes(exe[0x800:]))
    for tab, row, col, want in (
        (0, 0, 0, "A"), (0, 1, 0, "P"), (0, 1, 9, "X"), (0, 3, 0, "0"),
        (1, 0, 0, "a"), (1, 1, 0, "p"), (1, 1, 9, "x"), (2, 1, 0, "-"),
        (0, 5, 16, ">"),
    ):
        cpu.mem_write(0x800ba3cc & phys, b"\x00\x00")
        cpu.reg_write(UC_MIPS_REG_A1, row)
        cpu.reg_write(UC_MIPS_REG_S2, col)
        cpu.reg_write(UC_MIPS_REG_A2, 0x800998cc + 108 * tab)
        cpu.reg_write(UC_MIPS_REG_S0, 0)
        cpu.emu_start(0x8002d4f0, 0x8002d530, count=32)
        got = unpack_from("<H", cpu.mem_read(0x800ba3cc & phys, 2))[0]
        assert got == latin.glyph(want), (tab, row, col, want, hex(got))
