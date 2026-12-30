"""Phase 7: tests and text review records, a fresh English build, writes only where they belong, polish notes closed.

    python -X utf8 tools/phase7_check.py
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

import build
import gfx

ROOT = build.ROOT
PY = [sys.executable, "-X", "utf8"]
# SLPS_020.24, RAM addresses. Code sites one by one; data: heading records and ability table, save titles, UI data.
EXE_RANGES = [
    (0x8001462C, 0x80014678),  # default name
    (0x800154AC, 0x800154B0),  # sprite count
    (0x80015900, 0x80016600),  # message engine
    (0x800178A4, 0x8001796C),  # StaticStr
    (0x80017FA0, 0x80017FA4), (0x800180B8, 0x800180BC), (0x800184E0, 0x800184E8),  # movie hooks
    (0x80019504, 0x80019550), (0x8006429C, 0x800642E8),  # save title copies
    (0x80021D4C, 0x80021F0C),  # schedule dates
    (0x8002D4F0, 0x8002D534),  # name entry
    (0x800106DC, 0x800106FC), (0x80012548, 0x80012568), (0x80010C5C, 0x80010DD4),
    (0x80098CFC, 0x800A0014),
]
FILES = {"SLPS_020.24", "MESS.MPD", "DATA.MPD", "EARTH.MPD"}
CHUNK, SLOT = 0xC800, 33 * 2048


def changed(before, after):
    assert len(before) == len(after), "file size changed"
    return np.flatnonzero(np.frombuffer(before, np.uint8) != np.frombuffer(after, np.uint8))


def writes():
    """Every byte that differs from the original disc is somewhere the build means to write."""
    old, new = build.DISC / "tree", build.STAGE / "tree"
    bad = []
    for path in sorted(old.rglob("*")):
        name = path.relative_to(old).as_posix()
        if path.is_file() and name not in FILES and path.read_bytes() != (new / name).read_bytes():
            bad.append(f"{name} changed")
    at = changed((old / "SLPS_020.24").read_bytes(), (new / "SLPS_020.24").read_bytes()) + 0x8000F800
    inside = np.zeros(len(at), bool)
    for start, end in EXE_RANGES:
        inside |= (at >= start) & (at < end)
    if not inside.all():
        bad.append(f"SLPS_020.24: {np.count_nonzero(~inside)} bytes outside the ranges, first {at[~inside][0]:#x}")
    chunks = set(changed((old / "DATA.MPD").read_bytes(), (new / "DATA.MPD").read_bytes()) // CHUNK)
    if not chunks <= {2, 3, 4}:
        bad.append(f"DATA.MPD: chunks {chunks}")
    original = (old / "EARTH.MPD").read_bytes()
    drawn = bytearray(original)
    gfx.apply(drawn)
    allowed = set(changed(original, bytes(drawn)) // SLOT) | {736, 738, 975, 987, 988, 989, 990, 39}
    extra = set(changed(original, (new / "EARTH.MPD").read_bytes()) // SLOT) - allowed
    if extra:
        bad.append(f"EARTH.MPD: slots {sorted(extra)}")
    if build.OUT.stat().st_size != build.SRC.stat().st_size:
        bad.append("disc image size changed")
    return bad


def main():
    for command in (["tools/check.py"], ["tools/build.py"]):
        if subprocess.run(PY + command, cwd=ROOT).returncode:
            return f"{command[0]} failed"
    bad = writes()
    if "- [ ]" in (ROOT / "docs/polish.md").read_text(encoding="utf8"):
        bad.append("docs/polish.md has open notes")
    return "\n".join(bad)


if __name__ == "__main__":
    sys.exit(main() or print("phase 7: build, checks and write ranges ok"))
