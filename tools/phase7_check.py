"""Phase 7: tests and text review records, a fresh English build, the built bytes and disc verified, polish notes closed.

    python -X utf8 tools/phase7_check.py
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import build
import insert
import verify
from skill import SKILL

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
        bad += [f"{n}: the built disc differs from the stage" for n in differing(stage, packed) if n != "MOVIE.STR"]
        # mkpsxiso makes new checksums (EDC, ECC) for the painted sectors; the stage still has the old ones
        film = (stage / "MOVIE.STR").read_bytes()
        bad += verify.outside("MOVIE.STR on the disc", film, (packed / "MOVIE.STR").read_bytes(),
                              verify.painted_sectors(film, 2056, 2336))
        # the build's own write log (tools/ledger.py): every destination written once, every changed byte logged
        for name in verify.NAMES:
            log = build.STAGE / "writes" / f"{name}.txt"
            if subprocess.run(PY + [Path(SKILL) / "scripts/romdiff.py", original / name, stage / name, "--writes", log],
                              cwd=ROOT).returncode:
                bad.append(f"{name}: romdiff.py rejects the write log")
    return bad


def box_gate():
    """The skill's width gate on the English export, with its shot checks."""
    return subprocess.run(PY + [Path(SKILL) / "scripts/boxes.py", build.STAGE / "width_en/text.tsv", "docs/boxes.tsv"],
                          cwd=ROOT).returncode


def main():
    # the tests build in their own folders, so they run beside the real build
    jobs = {name: subprocess.Popen(PY + [name], cwd=ROOT) for name in ("tools/check.py", "tools/build.py")}
    if failed := [name for name, job in jobs.items() if job.wait()]:
        return f"{', '.join(failed)} failed"
    with ThreadPoolExecutor(2) as pool:
        written, boxes = pool.submit(writes), pool.submit(box_gate)
        bad = written.result()
    if boxes.result():
        bad.append("boxes.py fails on the English export")
    if "- [ ]" in (ROOT / "docs/polish.md").read_text(encoding="utf8"):
        bad.append("docs/polish.md has open notes")
    return "\n".join(bad)


if __name__ == "__main__":
    sys.exit(main() or print("phase 7: build, checks, written bytes and packed disc ok"))
