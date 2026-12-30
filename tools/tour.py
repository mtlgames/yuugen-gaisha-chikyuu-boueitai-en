"""Cold-boot tour of every screen the debug warps reach, on the English build or on the original disc.

    python -X utf8 tools/tour.py run [--jp] [CASE..]   shots in work/qa/shots (or shots_jp), one folder per case
    python -X utf8 tools/tour.py sheets                work/qa/tour/scenes/*.png and the same names under work/qa/tour_jp
    python -X utf8 tools/tour.py pictures              every redrawn picture found on a shot, or listed as never shown
    python -X utf8 tools/tour.py list

A case is (scene of warp.lua, frames, pad steps after the warp, shots, options). A case whose disc and scripts have not
changed is skipped. The logs hold every string drawn (boxes.lua) and every picture loaded (pics.lua); `run` turns the
strings into work/qa/cover/scene_<case>/log.txt for textcover.py.
"""
import os
import re
import sys
from functools import cache
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

import build
import extract as src
import gfx
import latin
import marker_check
import verify
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import pool

ROOT = build.ROOT
QA = ROOT / "work/qa"
SCRIPTS = [ROOT / "tools/debug" / f"{n}.lua" for n in ("warp", "boxes", "pics")]
EQUIPMENT = 0x8012F000  # where MESS block 98 is loaded
EVENT = {5: 11, 10: 11, 11: 11, 12: 11, 13: 11}  # event block -> the MESS block whose lines fit its windows there
FULL = (1520, 5, "4E40")  # a newspaper: the scene other 320x240 pictures are swapped into
NEWS = [*range(1436, 1444), *range(1459, 1464), *range(1476, 1490)]  # frames no script op names
SWAPPED = (1421, 1522, 1536, 1542, 1552, 1560, 1528, 1562, 1564, 1566, 1568, 1666, 1668, 1676, 1678, 1680, 1684, 1686,
           1688, 1690, 961, 1405, 1504)
DIRECT = {1520: (5, "4E40"), 1524: (5, "69F8"), 1538: (5, "80C0"), 1660: (10, "614"), 1662: (10, "838"),
          1664: (10, "AEC"), 1654: (11, "9438"), 1656: (11, "90FC"), 1670: (11, "BC5C"), 1672: (11, "C008"),
          1674: (13, "AE08"), 1682: (5, "E9B8"), 540: (11, "D88C"), 408: (12, "1B2C"), 978: (12, "B538"),
          977: (5, "36A4"), 971: (3, "40D8"), 1464: (5, "BB68"), 282: (9, "7E28"), 518: (10, "9B88"), 1112: (26, "3960")}

FILMS = {0: (100, 6600), **{n: (1340, 3100) for n in range(1, 7)}}  # movie -> the frames it runs in, 5 a picture

STATICS = {"logos_mail":"subject sender", "logos_mail_open": "subject sender",
           "extras_song": "track", "extras_movie": "track", "battle_loadout": "weapon", "battle_safe": "safeBody safeOptions",
           "logos_schedule": "schedule name", "week": "schedule weekday", "stock": "weapon attack",
           "part": "equipment", "part/labels": "weapon stat symbol", "part/prompts": "locked+equipmentPrompt",
           "battle_action_m01": "action pilot", "battle_move": "battleKeys", "battle_crush": "battlePrompt",
           "battle_formation_m07": "squad counts countTemplate vehicle pilot", "lineup_summary": "tinyName planValue",
           "logos_activity_plan": "planValue"}  # case -> the string groups shown one after another in its places


def case(scene, frames, steps="", shots="", **options):
    return dict(scene=scene, frames=frames, steps=steps, shots=shots, **options)


@cache
def cases():
    out = {}
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf8").splitlines():
        if line.strip() and not line.startswith("#"):
            name, _, frames = line.split("\t")
            out[name] = case(name, int(frames))
    for name, route in marker_check.ROUTES.items():
        if name in ("viewer", "titleText", "smoke"):
            continue
        scene, frames, steps, shots = (name, route, "", "") if isinstance(route, int) else route
        out[name] = case(scene, frames, steps, shots, stock=name in ("stock", "part"))
    for n in range(1, 16):
        out[f"ep{n:02d}_card"] = case(f"ep{n:02d}_card", 1800)
    for n in range(18):
        out[f"basemap_{n:02d}"] = case(f"basemap_{n:02d}", 1800)
    for n in range(1, 22):
        out[f"battle_m{n:02d}"] = case(f"battle_m{n:02d}", 2400)
    every = ",".join(map(str, range(1260, 2240, 20)))
    for slot, (event, at) in DIRECT.items():
        out[f"pic_{slot}"] = case(f"event_{event}_{EVENT.get(event, event)}_{at}", 2240, shots=every)
    for slot in SWAPPED:
        out[f"pic_{slot}"] = case("newspaper", 1700, shots=",".join(map(str, range(1260, 1700, 20))),
                                  swap={FULL[0]: slot, FULL[0] + 1: slot + 1})
    for n in range(0, len(NEWS), 12):
        out[f"news_{NEWS[n]}"] = case("tv_news", 1900, shots=",".join(map(str, range(1300, 1900, 6))),
                                      swap={1424 + i: s for i, s in enumerate(NEWS[n:n + 12])})
    out["news_1424"] = case("tv_news", 1900, shots=",".join(map(str, range(1300, 1900, 6))))
    for n in range(2, 22):  # each battlefield and its first lines; a movie plays before two of them
        film = 1700 if n in (7, 12) else 0
        out[f"field_m{n:02d}"] = case(f"battle_m{n:02d}", 4400 + film,
                                      f"700 triangle 60 circle 60 circle {400 + film} circle" + " 120 circle" * 6,
                                      ",".join(map(str, range(2900 + film, 4400 + film, 60))), script="deploy")
    out["battle_live"] = case("battle_action_m01", 4140, "1300 cross")
    out["battle_unit"] = case("battle_action_m01", 4400, "1300 cross 60 circle 90 circle", "4080,4320")
    out["battle_menu"] = case("battle_action_m01", 4300, "1300 cross 60 triangle")
    out["battle_move"] = case("battle_action_m01", 4400, "1300 cross 60 triangle 90 circle")
    out["battle_arms"] = case("battle_action_m01", 4900, "1300 cross 60 triangle 90 down 30 circle 120 circle 120 circle",
                              "4240,4400,4560")
    out["battle_aim"] = case("battle_action_m01", 4600, "1300 cross 60 triangle 90 down 30 circle 120 down 30 circle",
                             "4300")
    out["battle_board"] = case("battle_formation_m07", 3800, "1200 circle 120 down 40 circle")
    for name, first in (("battle_crush", 3), ("battle_detach", 7)):
        out[name] = case("battle_action_m01", 4300, "1300 cross 60 triangle", script="confirm", vars={"CONFIRM": first})
    for first in (0, 1, 7, 13, 19):  # the first day of a run is over before its picture is up; 0 is a day off
        days = [first, *(min(first + i, 23) for i in range(6))]
        out[f"days_{first:02d}"] = case("logos_desktop", 3300, shots=",".join(map(str, range(2400, 3300, 10))),
                                        script="week", vars={"ACTIVITIES": "{" + ",".join(map(str, days)) + "}"})
    for slot in (543, 544, 545, 546):
        out[f"pic_{slot}"] = case(f"event_11_11_{0xD8BC + 16 * (slot - 543):X}", 2240, shots=every)
    for slot in (550, 551, 552, 553):  # no script op or code loads these
        out[f"pic_{slot}"] = dict(out["pic_540"], swap={540: slot})
    for n, (first, last) in FILMS.items():
        out[f"film_{n}"] = case(f"movie_{n}", last, shots=",".join(map(str, range(first, last, 40))))
    for name, groups in STATICS.items():
        out[f"st_{name.replace('/', '_')}"] = c = dict(out[name.split("/")[0]], statics=groups)
        if name.startswith("part/"):
            c.update(frames=2700, steps="400 circle", shots="")  # the panel with the numbers, before the next press
    return out


@cache
def string_sets(groups):
    """[[address in the running game, ..], ..] for the groups, as statics.lua wants them."""
    group = dict(line.split("\t")[:2] for line in (ROOT / "docs/groups.tsv").read_text(encoding="utf8").splitlines())
    rows, out = verify.records(build.DISC / "tree"), []
    for name in groups.split():
        want = set(name.split("+"))
        found = [a for a, ns in places().items() if any(want & set(group.get(rows[n].id, "").split(",")) for n in ns)]
        if name == "equipment":
            found = [EQUIPMENT + r.offset % src.BLOCK for r in rows if group.get(r.id) == name]
        out.append(sorted(found))
    return out


@cache
def digest(jp):
    h = sha256()
    for path in ([build.SRC if jp else build.OUT] + SCRIPTS):
        with path.open("rb") as f:
            while chunk := f.read(1 << 20):
                h.update(chunk)
    return h.hexdigest()


def shots(jp):
    return QA / ("shots_jp" if jp else "shots")


def own(name):
    """The scripts only this case needs."""
    c = cases()[name]
    names = [c.get("script"), c.get("statics") and "statics"]
    return [ROOT / "tools/debug" / f"{n}.lua" for n in names if n]


def capture(names, jp):
    table = cases()

    def key(name):
        extra = "".join(p.read_text(encoding="utf8") for p in own(name))
        return sha256((digest(jp) + repr(sorted(table[name].items())) + extra).encode()).hexdigest()

    def one(name):
        c, folder = table[name], shots(jp) / name
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.png"):
            old.unlink()
        cue = (build.SRC if jp else build.OUT).with_suffix(".cue")
        sets = c.get("statics") and string_sets(c["statics"])
        cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(cue), "--out", str(folder),
               "--debugger", "--frames", str(c["frames"] + (20000 if sets else 0)), "--var", f"SCENE='{c['scene']}'"]
        for path in SCRIPTS + own(name):
            cmd += ["--script", str(path)]
        if sets:
            cmd += ["--var", "SETS={" + ",".join("{" + ",".join(f"0x{a:X}" for a in s) + "}" for s in sets) + "}",
                    "--var", f"SWAP_AT={c['frames']}"]
        if c["steps"]:
            seq = iter(c["steps"].split())
            cmd += ["--var", "EXTRA={" + ",".join(f"{{'-',{n}}},{{'{b}',8}}" for n, b in zip(seq, seq)) + "}"]
        if c["shots"]:
            cmd += ["--shots", c["shots"]]
        if c.get("stock"):
            cmd += ["--var", "STOCK=1"]
        for name_, value in c.get("vars", {}).items():
            cmd += ["--var", f"{name_}={value}"]
        if swap := c.get("swap"):
            cmd += ["--var", "SWAP={" + ",".join(f"[{a}]={b}" for a, b in swap.items()) + "}"]
        code = pool.run_cmd(cmd, folder / "run.log", 240)
        log = folder / "log.txt"
        if code == 0 and not (log.exists() and "WARP " in log.read_text(encoding="utf8")) and c["scene"] != "movie_0":
            code = 1
        if code == 0:
            pool.mark(folder / "done.txt", key(name))
            if not jp:
                cover(name)
        return code

    names = names or [n for n in table if not (jp and table[n].get("statics"))]
    result = pool.run_pool(names, one, workers=6, key=key, marker=lambda n: shots(jp) / n / "done.txt")
    bad = {n: r for n, r in result.items() if r not in ("ok", "skipped")}
    print(f"{len(result)} cases, {len(bad)} failed", bad or "")
    return bool(bad)


@cache
def places():
    """{address in the running game: number of the EXE string there}; MESS.MPD blocks share theirs and are left out."""
    exe = (build.STAGE / "tree" / src.EXE).read_bytes()
    out = {}
    for n, r in enumerate(verify.records(build.DISC / "tree")):
        if r.file == src.EXE and r.kind in ("mess", "static", "small") and r.id not in latin.GRIDS:
            for p in r.pointers:
                out.setdefault(int.from_bytes(exe[p:p + 4], "little"), []).append(n)
            if not r.pointers:
                out.setdefault(r.offset + verify.FILE, []).append(n)
    return out


@cache
def equipment():
    """{address: [number]} of the part descriptions of MESS block 98, which only the part screen loads."""
    return {EQUIPMENT + r.offset % src.BLOCK: [n] for n, r in enumerate(verify.records(build.DISC / "tree"))
            if r.file == src.MESS and r.kind == "static"}


def cover(name):
    log = (shots(False) / name / "log.txt").read_text(encoding="utf8")
    seen = {int(a, 16) % 0x20000000 + 0x80000000 for a in re.findall(r"BOX \w+ ([0-9A-F]{8})", log)}
    folder = QA / "cover" / f"scene_{name}"
    folder.mkdir(parents=True, exist_ok=True)
    lines = [f"TEXT {n:x}" for a in sorted(seen) for n in places().get(a, []) or equipment().get(a, [])]
    (folder / "log.txt").write_text("\n".join(lines) + "\n", encoding="utf8")


def picks(folder):
    """The shots a reviewer needs: the last frame, and those of `shots` that differ from the one before."""
    out, last = [], None
    for path in [*sorted(folder.glob("f0*.png")), folder / "final.png"]:
        if path.exists():
            now = np.asarray(Image.open(path).convert("RGB")).astype(int)
            if last is None or now.shape != last.shape or (np.abs(now - last).max(-1) > 24).mean() > 0.02:
                out.append(path)
                last = now
    return out


def grids(name, paths, folder, out):
    """Six frames a sheet, twice their size; the same frames of `folder`, if it has them (the original disc's)."""
    for n in range(0, len(paths), 6):
        tiles = [Image.open(folder / p.name).convert("RGB").resize((640, 480), Image.NEAREST)
                 for p in paths[n:n + 6] if (folder / p.name).exists()]
        if tiles:
            sheet = Image.new("RGB", (3 * 644, -(-len(tiles) // 3) * 484), (90, 0, 90))
            for i, tile in enumerate(tiles):
                sheet.paste(tile, (i % 3 * 644, i // 3 * 484))
            sheet.save(out / f"{name}_{n // 6:02d}.png", optimize=True)


def sheets():
    for jp, out in ((False, QA / "tour/scenes"), (True, QA / "tour_jp/scenes")):
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.png"):
            old.unlink()
        for name, c in cases().items():
            if name.startswith(("pic_", "news_")):
                continue  # `pictures` files their best frame
            if c.get("statics") or name.startswith(("days_", "film_", "field_")):
                folder = shots(False) / name
                grids(name, sorted(folder.glob("page_*.png")) or picks(folder), shots(jp) / name, out)
                continue
            for path in picks(shots(False) / name):
                twin = shots(jp) / name / path.name
                if twin.exists():
                    suffix = "" if path.stem == "final" else "_" + path.stem
                    im = Image.open(twin).convert("RGB")
                    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(out / f"{name}{suffix}.png")
        print(len(list(out.glob("*.png"))), "in", out.relative_to(ROOT).as_posix())


def loaded(name):
    log = (shots(False) / name / "log.txt").read_text(encoding="utf8")
    out = set()
    for slot, count in re.findall(r"PIC (\d+) ([\d.]+)", log):
        out.update(range(int(slot), int(slot) + max(1, round(float(count)))))
    return out


def match(frame, patch):
    """0..1: how well the lettering in `patch` shows somewhere on the frame; a dimmed copy scores lower."""
    import cv2
    if any(p > f for p, f in zip(patch.shape, frame.shape)):
        patch = patch[:frame.shape[0], :frame.shape[1]]
    _, value, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(frame, patch, cv2.TM_CCOEFF_NORMED))
    h, w = patch.shape
    return value * min(1.0, frame[y:y + h, x:x + w].std() / patch.std())


def pictures():
    """Find each redrawn picture on a shot of a case that loaded it; the best frame becomes its sheet."""
    import cv2
    earth = (build.STAGE / "tree/EARTH.MPD").read_bytes()
    original = gfx.original()
    where = {name: loaded(name) for name in cases() if (shots(False) / name / "log.txt").exists()}
    out, out_jp = QA / "tour/pictures", QA / "tour_jp/pictures"
    for folder in (out, out_jp):
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.png"):
            old.unlink()
    frames, rows = {}, []
    for group in gfx.groups():
        for image in dict.fromkeys(c[0] for _, c in gfx.rows(group)):
            first = int(image.split(":")[0].split("+")[0])
            pic = gfx.Picture(earth, image).rgb
            names = [n for n, slots in where.items() if first in slots]
            best = (-1.0, None)
            grey = cv2.cvtColor(pic, cv2.COLOR_RGB2GRAY).astype(np.float32)
            rects = {tuple(map(int, c[1].split(","))) for _, c in gfx.rows(group) if c[0] == image and c[3] != "-"}
            patches = [grey[y:y + h, x:x + w] for x, y, w, h in sorted(rects, key=lambda r: -r[2] * r[3])[:4]]
            patches = [p for p in patches if p.std() > 1] or [grey[:200, :200]]
            names.sort(key=lambda n: not n.startswith(("pic_", "news_")))
            if f"pic_{first}" in names:  # its own case: a chance match in a film can't beat it
                names = [f"pic_{first}"]
            for name in names[:4]:
                for path in sorted((shots(False) / name).glob("*.png")):
                    if path not in frames:
                        frames[path] = cv2.cvtColor(np.asarray(Image.open(path).convert("RGB")), cv2.COLOR_RGB2GRAY
                                                    ).astype(np.float32)[:240, :320]
                    best = max(best, (np.mean([match(frames[path], p) for p in patches]), path), key=lambda b: b[0])
            rows.append((group, image, f"{best[0]:.2f}",best[1].relative_to(ROOT).as_posix() if best[1] else "-",
                         ",".join(names[:6]) or "-"))
            if best[1] and group != "popups":  # those fly over an activity day: the days_ sheets show each one
                stem = f"{group}_{image.replace('+', '_').replace(':', 'p')}"
                shot = Image.open(best[1]).convert("RGB").resize((640, 480), Image.NEAREST)
                if best[0] < 0.6:  # hardly seen on the shot: the picture itself goes under it
                    page = Image.new("RGB", (640, 490 + pic.shape[0] * 2), (90, 0, 90))
                    page.paste(shot, (0, 0))
                    page.paste(Image.fromarray(pic).resize((pic.shape[1] * 2, pic.shape[0] * 2), Image.NEAREST), (0, 490))
                    shot = page
                shot.save(out / f"{stem}.png")
                before = Image.fromarray(gfx.Picture(original, image).rgb)
                before.resize((before.width * 2, before.height * 2), Image.NEAREST).save(out_jp / f"{stem}.png")
            elif not names:  # no case loads it: both sides show the picture itself
                stem = f"drawing_{group}_{image.replace('+', '_').replace(':', 'p')}"
                for folder, rgb in ((out, pic), (out_jp, gfx.Picture(original, image).rgb)):
                    flat = Image.fromarray(rgb)
                    flat.resize((flat.width * 2, flat.height * 2), Image.NEAREST).save(folder / f"{stem}.png")
    (QA / "pictures.tsv").write_text("".join("\t".join(r) + "\n" for r in rows), encoding="utf8", newline="\n")
    missing = [f"{r[0]} {r[1]}" for r in rows if r[3] == "-"]
    weak = [f"{r[0]} {r[1]} {r[2]}" for r in rows if r[3] != "-" and float(r[2]) < 0.5]
    print(f"{len(rows)} pictures, {len(missing)} never loaded: {'; '.join(missing)}\nno close match: {'; '.join(weak)}")


def main():
    args = sys.argv[1:] or ["-h"]
    jp, names = "--jp" in args, [a for a in args[1:] if a != "--jp"]
    if args[0] == "run":
        return capture(names, jp)
    if args[0] == "sheets":
        return sheets()
    if args[0] == "pictures":
        return pictures()
    if args[0] == "list":
        return print(" ".join(cases()))
    return __doc__


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.chdir(ROOT)
    os.environ.setdefault("EMU_SLOTS", "12")  # other projects' runs fill the default 8
    sys.exit(main())
