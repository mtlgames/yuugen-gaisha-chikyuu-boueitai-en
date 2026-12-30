"""Open every LOG.OS menu from a loaded save: longest name and full lists, almost nothing, and an old Japanese save.

    python -X utf8 tools/stress.py saves         write work/saves/stress_*.mcd from work/saves/base.mcd
    python -X utf8 tools/stress.py run [CASE..]  shots in work/qa/stress/<save>_<menu>, sheets in work/qa/tour/stress
    python -X utf8 tools/stress.py list

Each case is a cold boot with the memory card, title > Continue > slot 1, then the menu's own presses.
"""
import os
import subprocess
import sys
from pathlib import Path

import build
import tour
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import pool

ROOT = build.ROOT
QA = ROOT / "work/qa"
SAVES = ROOT / "work/saves"
W, I = "2507", "2609"
SAVE_ARGS = {
    "max": [["--week", "47", "--funds-oku", "9999", "--funds-man", "9999", "--all-idols", "--max-stats", "--all-mails",
             "--extras", "--name-codes", ",".join([W] * 5)],
            *(["--slot", str(s), "--copy-from", "0", "--week", str(13 * s), "--funds-oku", str(1000 * s),
               "--funds-man", "1"] for s in (1, 2, 3))],
    "min": [["--week", "1", "--funds-oku", "0", "--funds-man", "1", "--idols", "0", "--name-codes", I]],
    "old": [["--week", "30", "--funds-oku", "1", "--funds-man", "0", "--all-idols",
             "--name-codes", "020F,0400,0202"]],  # the original's default name, in Japanese
}
LOAD = "1500 - 10 start 500 - 10 start 120 - 8 down 30 - 10 circle 450 - 10 circle 200 - 10 circle 200 - 10 circle 900 -"
LOADED = 3968  # frames LOAD takes, until the desktop takes input
# menu -> presses on the desktop; a shot is taken at the end of every wait of 200 frames or more
MENUS = {
    "load": None,
    "desktop": "200 -",
    "schedule": "8 circle 300 - 8 circle 200 - 8 down 200 -",
    "mail": "6 up 25 - 6 up 25 - 8 circle 300 - 8 circle 300 - 8 circle 300 -",
    "saveload": "6 up 25 - 8 circle 300 - 8 circle 300 - 8 circle 300 -",
    "config": "6 up 25 - 8 circle 260 - 8 l1 300 -",
    "status": "6 down 25 - 8 circle 300 - 8 right 300 - 8 r1 300 -",
    # Start Week, the lead idol, OK; tools/debug/week.lua fills the plan; Start Week again
    "week": "100 - 8 circle 300 - 8 triangle 200 - 8 circle 200 - 8 circle 300 - 8 triangle 200 - 8 circle 4000 -",
}
WEEK = ["--debugger", "--script", "tools/debug/week.lua", "--var", f"WEEK_AT={LOADED + 1000}",
        "--var", "ACTIVITIES={16,17,18,3,8,12,22}"]


def steps(text):
    seq = iter(text.split())
    return [(int(n), b) for n, b in zip(seq, seq)]


def route(menu):
    """(route string, frames to shoot)"""
    todo = steps(LOAD) + steps(MENUS[menu] or "200 -")
    at, shots = 0, []
    for n, button in todo:
        at += n
        if button == "-" and n >= 200 and (at > LOADED or menu == "load" and at > 2100):
            shots.append(at - 5)
    if menu == "week":
        shots = list(range(LOADED + 100, at, 10))
    return ";".join(f"{n} {b}" for n, b in todo), shots


def cases():
    return {f"{save}_{menu}": (save, menu) for save in SAVE_ARGS for menu in MENUS}


def saves():
    for name, edits in SAVE_ARGS.items():
        out, src = SAVES / f"stress_{name}.mcd", SAVES / "base.mcd"
        for args in edits:
            subprocess.run([sys.executable, "-X", "utf8", "tools/debug/save.py", "edit", src, out, *args],
                           cwd=ROOT, check=True)
            src = out


def run(names):
    out = QA / "tour/stress"
    out.mkdir(parents=True, exist_ok=True)

    def one(name):
        save, menu = cases()[name]
        folder = QA / "stress" / name
        for old in folder.glob("*.png"):
            old.unlink()
        path, shots = route(menu)
        code = pool.run_cmd([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"),
                             str(build.OUT.with_suffix(".cue")), "--out", str(folder),
                             "--sav", str(SAVES / f"stress_{save}.mcd"), "--route-str", path,
                             "--shots", ",".join(map(str, shots)), *(WEEK if menu == "week" else [])],
                            QA / "stress" / f"{name}.log", 300)
        frames = sorted(folder.glob("f0*.png"))
        if code or len(frames) != len(shots):
            return code or 1
        if menu == "week":
            for old in out.glob(f"{name}_*.png"):
                old.unlink()
            tour.grids(name, tour.picks(folder), folder, out)
            return 0
        return subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/sheet.py"), *map(str, frames),
                               "--zoom", "2", "--cols", "3", "--out", str(out / f"{name}.png")],
                              stdout=subprocess.DEVNULL).returncode

    (QA / "stress").mkdir(parents=True, exist_ok=True)
    result = pool.run_pool(names or list(cases()), one, workers=6)
    bad = {n: r for n, r in result.items() if r != "ok"}
    print(f"{len(result)} cases, {len(bad)} failed", bad or "")
    return bool(bad)


if __name__ == "__main__":
    os.chdir(ROOT)
    os.environ.setdefault("EMU_SLOTS", "12")
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "saves":
        sys.exit(saves())
    if command == "run":
        sys.exit(run(sys.argv[2:]))
    sys.exit(print(" ".join(cases())) if command == "list" else __doc__)
