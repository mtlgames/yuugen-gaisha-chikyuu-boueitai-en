"""Show every message through the game's own dialogue box and compare the pixels with the script.

    python -X utf8 tools/viewer.py run [RUN..]     cold boots of tools/debug/viewer.lua, one per 100 strings
    python -X utf8 tools/viewer.py check [RUN..]   the frames against script/*.tsv, glyph by glyph
    python -X utf8 tools/viewer.py sheets          text-box crops, 30 pages a sheet, under work/qa/tour/text

A run is b<block>_<first id> or t<table>_<first id>. Its frames and log are in work/qa/view/<run>; a run whose build has
not changed is skipped. `check` draws each page itself from the English column and tools/latin.py: a stale string, a
wrong glyph, a cut line and text outside its place all differ. Each run also gets the coverage log textcover.py reads
(work/qa/cover/<run>/log.txt); the ids are in work/qa/strings.tsv.
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

import numpy as np
from PIL import Image

import build
import extract as src
import insert
import latin
import layout
import verify
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import pool

ROOT = build.ROOT
QA = ROOT / "work/qa"
VIEW, COVER, STRINGS = QA / "view", QA / "cover", QA / "strings.tsv"
CUE = build.OUT.with_suffix(".cue")
STEP = 100  # strings a boot
AT = (52, 152)  # the box's first cell
AREA = (44, 150, 236, 66)  # inside the frame, the four rows; the fifth of a taller menu's list falls below it
ARROW = (252, 200)  # from here right and down: the page icon
CROP = "36,140,250,90"
STOPS = ("wait", "page", "wait_keep", "end", "keep")


@cache
def rows():
    return verify.records(build.DISC / "tree")


def tables():
    """{prefix: {id: row}} for each MESS block with English and each message table of the EXE."""
    out = {}
    for r in rows():
        if r.kind != "mess" or r.id in latin.GRIDS or r.file == src.DATA:
            continue
        if r.file == src.MESS:
            block = r.offset // src.BLOCK
            if block != 12:
                for p in r.pointers:
                    out.setdefault(f"b{block:02d}", {})[(p - block * src.BLOCK) // 4] = r
        else:
            for p in r.pointers:
                base = next(a for a, n in src.TABLES["mess"].items() if a - 0xF800 <= p < a - 0xF800 + 4 * n)
                out.setdefault(f"t{0x80000000 + base:08X}", {})[(p - base + 0xF800) // 4] = r
    return out


def runs():
    """{run: (prefix, first id, last id)}; ids that share a string are shown once."""
    out = {}
    for prefix, ids in tables().items():
        seen, firsts = set(), []
        for i in sorted(ids):
            if ids[i].id not in seen:
                seen.add(ids[i].id)
                firsts.append(i)
        for n in range(0, len(firsts), STEP):
            part = firsts[n:n + STEP]
            out[f"{prefix}_{part[0]:04d}"] = prefix, part[0], part[-1]
    return out


def digest():
    h = sha256((ROOT / "tools/debug/viewer.lua").read_bytes())
    with build.OUT.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def capture(names):
    plan, key = runs(), digest()

    def one(name):
        prefix, first, last = plan[name]
        folder = VIEW / name
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.png"):
            old.unlink()
        where = f"BLK={int(prefix[1:])}" if prefix[0] == "b" else f"TABLE_ADDR=0x{prefix[1:]}"
        code = pool.run_cmd([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(CUE), "--out",
                             str(folder), "--script", "tools/debug/viewer.lua", "--var", where, "--var",
                             f"FROM_ID={first}", "--var", f"TO_ID={last}", "--frames", "120000", "--debugger"],
                            folder / "run.log", 240)
        log = folder / "log.txt"
        if code == 0 and not (log.exists() and "VIEWER_DONE" in log.read_text(encoding="utf8")):
            code = 1
        if code == 0:
            pool.mark(folder / "done.txt", key)
        return code

    result = pool.run_pool(names or list(plan), one, workers=6, key=lambda n: key, marker=lambda n: VIEW / n / "done.txt")
    bad = {n: r for n, r in result.items() if r not in ("ok", "skipped")}
    print(f"{len(result)} runs, {len(bad)} failed", bad or "")
    return bool(bad)


def text(row, en):
    """The coded line as the script has it; without English, what the build keeps of the original."""
    return layout.render(row.id, row.jp, en) if en else None


def screens(coded):
    """[rows of (letter, colour)] each time the box stops, following the codes as the engine does."""
    rows, at, out = [[] for _ in range(4)], 0, []
    for part in re.split(r"(\{\w+\})", coded):
        code = part[1:-1] if layout.CODE.fullmatch(part) else None
        if code is None:
            if part and at < 4:
                rows[at] = rows[at] + list(part)
        elif code == "NAME":
            rows[at] = rows[at] + list("Tom")
        elif code in STOPS:
            out.append([list(r) for r in rows])
            if code == "page":
                rows, at = [[] for _ in range(4)], 0
        elif code == "n":
            at += 1
        elif code == "scroll":
            rows, at = rows[1:] + [[]], 3
    return out


@cache
def glyph(c):
    return np.array([[column >> y & 1 for column in latin.columns(c)] for y in range(13)], bool)


def ink(screen):
    x0, y0, w, h = AREA
    canvas = np.zeros((240, 340), bool)
    for i, line in enumerate(screen):
        for k, c in enumerate(line):
            if c != " ":
                bits = glyph(c)
                y, x = AT[1] + 16 * i + 3, AT[0] + 6 * k
                canvas[y:y + 13, x:x + bits.shape[1]] |= bits
    return canvas[y0:y0 + h, x0:x0 + w]


def drawn(path):
    x0, y0, w, h = AREA
    pixels = np.asarray(Image.open(path).convert("RGB"))[y0:y0 + h, x0:x0 + w]
    return pixels.max(-1) > 170


@cache
def number():
    return {r.id: i for i, r in enumerate(rows())}


def strings():
    """work/qa/strings.tsv: every string the player can meet, with the number the coverage logs use for it."""
    en = verify.script()
    listed = [r for r in rows() if r.kind in ("mess", "static", "small") and r.id not in latin.GRIDS and en.get(r.id)]
    STRINGS.parent.mkdir(parents=True, exist_ok=True)
    STRINGS.write_text("".join(f"{r.id}\t{number()[r.id]:x}\n" for r in listed), encoding="utf8", newline="\n")


def check(names):
    strings()
    names = names or list(runs())
    with ProcessPoolExecutor(8) as workers:
        results = list(workers.map(compare, [names[i::8] for i in range(8)]))
    bad = sorted(b for r in results for b in r[0])
    print("\n".join(bad))
    print(f"{sum(r[2] for r in results)} strings, {sum(r[1] for r in results)} pages compared, {len(bad)} problems")
    return bool(bad)


def compare(names):
    en, table, plan = verify.script(), tables(), runs()
    keep = np.ones((AREA[3], AREA[2]), bool)
    keep[ARROW[1] - AREA[1]:, ARROW[0] - AREA[0]:] = False
    bad, pages, shown = [], 0, 0
    for name in names:
        prefix = plan[name][0]
        folder, lines = VIEW / name, []
        for i in map(int, re.findall(r"^TEXT .* id=(\d+)", (folder / "log.txt").read_text(encoding="utf8"), re.M)):
            row = table[prefix][i]
            shots = sorted(folder.glob(f"{prefix}_{i:04d}_p*.png"), key=lambda p: int(p.stem.rsplit("p", 1)[1]))
            lines.append(f"TEXT {number()[row.id]:x}")
            shown += 1
            coded = text(row, en.get(row.id))
            if coded is None:
                continue
            want = screens(coded)
            if len(want) != len(shots):
                bad.append(f"{row.id}: {len(shots)} pages shown, the script has {len(want)} ({name})")
            for page, (screen, shot) in enumerate(zip(want, shots), 1):
                pages += 1
                wrong = (ink(screen) != drawn(shot)) & keep
                if wrong.any():
                    ys, xs = np.nonzero(wrong)
                    bad.append(f"{row.id} page {page}: {wrong.sum()} pixels differ from x{xs.min() + AREA[0]} "
                               f"y{ys.min() + AREA[1]} ({shot.relative_to(ROOT).as_posix()})")
        (COVER / name).mkdir(parents=True, exist_ok=True)
        (COVER / name / "log.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
    return bad, pages, shown


def sheets():
    out = QA / "tour/text"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    x, y, w, h = map(int, CROP.split(","))
    for prefix in dict.fromkeys(p for p, _, _ in runs().values()):
        shots = sorted((s for f in VIEW.glob(f"{prefix}_*") for s in f.glob(f"{prefix}_*_p*.png")),
                       key=lambda s: (s.name[:-4].rsplit("_p", 1)[0], int(s.stem.rsplit("p", 1)[1])))
        for n in range(0, len(shots), 30):
            part = shots[n:n + 30]
            sheet = Image.new("RGB", (3 * (2 * w + 4), -(-len(part) // 3) * (2 * h + 4)), (90, 0, 90))
            for i, shot in enumerate(part):
                tile = Image.open(shot).convert("RGB").crop((x, y, x + w, y + h)).resize((2 * w, 2 * h), Image.NEAREST)
                sheet.paste(tile, (i % 3 * (2 * w + 4), i // 3 * (2 * h + 4)))
            sheet.save(out / f"{prefix}_{n // 30:03d}_sheet.png", optimize=True)
    print(len(list(out.glob("*.png"))), "sheets")


def main():
    command, *names = sys.argv[1:] or ["-h"]
    if command == "run":
        return capture(names)
    if command == "check":
        return check(names)
    if command == "sheets":
        return sheets()
    return __doc__


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.chdir(ROOT)
    os.environ.setdefault("EMU_SLOTS", "12")  # other projects' runs fill the default 8
    sys.exit(main())
