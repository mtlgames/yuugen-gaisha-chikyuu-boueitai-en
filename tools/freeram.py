"""What does the original game put in 0x80100000..0x8010FFFF, where the movie captions load?

    python -X utf8 tools/freeram.py [CASE..]   the tour cases on the original disc with tools/debug/sentinel.lua:
                                               exit 1 if a byte changes for another reason than the battle map

The battle map (docs/re/memory.md) is filled again after every movie of the battle flow, so the two can share the place.
"""
import re
import sys

import build
import tour

FOLDER = tour.QA / "freeram"


def main(names):
    tour.SCRIPTS.append(build.ROOT / "tools/debug/sentinel.lua")
    tour.shots = lambda jp: FOLDER
    if tour.capture(names, True):
        return 1
    last, hits, maps = {}, [], 0
    for log in sorted(FOLDER.glob("*/log.txt")):
        text = log.read_text(encoding="utf8")
        text, n = re.subn(r".*HIT f\d+ 100000\.\.1087FF\n", "", text)
        maps += n
        found = re.findall(r"SENTINEL (\d+)", text)
        last[log.parent.name] = int(found[-1]) if found else 0
        hits += [f"{log.parent.name}: {line}" for line in text.splitlines()
                 if "HIT " in line or "FREE " in line and " 0 bytes set" not in line]
    print("\n".join(hits))
    unseen = [n for n, f in last.items() if not f]
    print(f"{len(last)} cases, {sum(last.values()) - 900 * len(last)} frames watched, {maps} battle maps, {len(hits)} other hits,"
          f" not watched: {unseen or 'none'}")
    return bool(hits or unseen)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
