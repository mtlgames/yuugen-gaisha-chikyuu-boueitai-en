"""Redrawn pictures reach every identical slot of the archive, and each slot keeps its own number."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import gfx


def test_twins_follow():
    earth = gfx.original()
    work = bytearray(earth)
    gfx.apply(work)
    size = gfx.STRIDE
    slot = lambda data, n: data[n * size + 8:(n + 1) * size]
    for first, rest in gfx.twins(earth).items():
        assert all(slot(work, other) == slot(work, first) for other in rest), (first, rest)
    for a, b in ((713, 714), (1338, 1339), (1405, 1411)):
        assert slot(work, b) == slot(work, a) != slot(earth, b)
    for n in range(gfx.SLOTS):
        assert work[n * size:n * size + 8] == earth[n * size:n * size + 8]
