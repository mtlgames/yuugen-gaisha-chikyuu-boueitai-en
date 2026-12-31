"""The English build's own logic: caption rectangles, condensed records and number templates."""
import sys
from pathlib import Path
from struct import unpack_from

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import insert
import latin
import movie


def test_rects_draw_what_the_preview_draws():
    for caption in movie.steps(movie.runtime(movie.captions())):
        g = caption.grey
        colours = (0, (240, g, g), 255, g)  # as movie_hook.asm sets them for this caption
        for ground in (60, 200):
            want = np.full((240, 320, 3), ground, np.uint8)
            movie.draw(want, caption)  # edits in place
            got = np.full((240, 320, 3), ground, np.uint8)
            for x, y, w, h, colour in insert.rects(caption):
                assert h < 16 and x + w <= 320 and y + h <= 240
                got[y:y + h, x:x + w] = colours[colour]
            assert (got == want).all(), caption


def test_condensed_cells_are_shared_and_in_free_space():
    lettering = insert.Lettering()
    first = lettering.strip("Supply Run", 3)
    assert lettering.strip("Supply Run", 3) == first
    for code in first:
        row, col = code >> 8 & 15, code & 255
        assert code >> 12 == 2 and col < 21 and (col >= 16 or row >= 13)  # past the 6 px letters


def test_number_templates_keep_one_halfword_per_cell():
    class Row:
        id, jp = "x99be4", "　" * 4 + "億" + "　" * 4 + "万円"
    raw = insert.static(Row, "    ㍋    ㌔¥", insert.Lettering())
    words, glyphs = unpack_from("<HH", raw)
    assert words == 0x8000 | 11 and glyphs == 11
    assert unpack_from("<H", raw, 4 + 2 * 4)[0] == insert.halfword("㍋") == 0x2000 | latin.byte("㍋")
