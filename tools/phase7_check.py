"""Phase 7: tests and text review records, a fresh English build, the built bytes and disc verified, polish notes closed.

    python -X utf8 tools/phase7_check.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import build
import insert
import verify

ROOT = build.ROOT
PY = [sys.executable, "-X", "utf8"]


def differing(left, right):
    """Names of files that are not the same in two trees."""
    names = {p.relative_to(t).as_posix() for t in (left, right) for p in t.rglob("*") if p.is_file()}
    return sorted(n for n in names if not ((left / n).is_file() and (right / n).is_file()
                                           and (left / n).read_bytes() == (right / n).read_bytes()))


def writes():
    """The stage holds what a second build makes, passes tools/verify.py, and the packed disc holds the stage."""
    stage = build.STAGE / "tree"
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
        original = build.unpack(Path(tmp) / "original")
        expected = build.unpack(Path(tmp) / "expected")
        insert.insert(expected)
        bad = [f"{n}: stage differs from a second build" for n in differing(expected, stage)]
        bad += [f"{n}: changed, and the build patches only {', '.join(verify.NAMES)}"
                for n in differing(original, stage) if n not in verify.NAMES]
        bad += verify.problems(verify.read(original), verify.read(stage), original)
        packed = build.unpack(Path(tmp) / "packed", build.OUT)
        bad += [f"{n}: the built disc differs from the stage" for n in differing(stage, packed)]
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
    sys.exit(main() or print("phase 7: build, checks, written bytes and packed disc ok"))
