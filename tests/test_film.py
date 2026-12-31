"""The film's codec: a changed frame keeps its size and every bit away from the change."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import film
import mdec


def test_codes_are_prefix_free():
    codes = sorted([*mdec.CODES.values(), "10", "000001"])
    assert len(codes) == 2 * 111 + 2 and not any(b.startswith(a) for a, b in zip(codes, codes[1:]))


@pytest.mark.parametrize("movie, number", [(0, 12), (0, 600), (1, 200)])  # a black card, a busy shot, the coarse poster
def test_changed_blocks_keep_the_rest(movie, number):
    f = film.frame(movie, number)
    old = f.planes()
    assert f.replace(old, old) == f.raw
    new = [p.copy() for p in old]
    new[0][100:120, 100:180] = 200
    raw = f.replace(old, new)
    again = mdec.Frame(raw)
    assert len(raw) == len(f.raw) and again.starts[-1] == f.starts[-1]
    assert again.count == mdec.packets(again.blocks)
    got = again.planes()
    assert np.abs(got[0][104:112, 112:160] - 200).max() < 30
    for a, b in zip(old, got):  # columns left and right of the change
        edge = a.shape[1] * 4 // 20
        assert (a[:, :edge] == b[:, :edge]).all() and (a[:, -edge:] == b[:, -edge:]).all()
