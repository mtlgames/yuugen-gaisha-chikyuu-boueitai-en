"""Is the translation still complete and reviewed? python -X utf8 tools/phase6_check.py [--commit | --record]

Checks what `batches.py check` (the recorded phase 6 command) can't see. The records are in docs/review/:
    story.tsv     every story chapter: the text an independent reviewer passed (tools/story_review.py)
    findings.tsv  every Critical/Important finding of the 60 batch reviews: its line changed since, or why it stayed
    pictures.tsv  every surveyed picture: the drawing somebody looked at for leftover Japanese, or why it isn't redrawn
--commit: text or pictures changed since their review are listed but don't fail (tools/check.py, so that a fix can be
          committed before it is reviewed again).
--record: rewrites findings.tsv from work/review/ and pictures.tsv from work/qa/gfx*/verdicts.tsv
          (picture, ok or issue, note), keeping the reasons.
"""
import hashlib
import re
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import batches
import gfx

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "docs/review"
SURVEY = ROOT / "docs/re/graphics.md"


def table(name):
    path = REVIEW / name
    lines = path.read_text(encoding="utf8").splitlines() if path.exists() else []
    return [line.split("\t") for line in lines if line and line[0] != "#"]


def write(name, head, rows):
    text = "# " + "\t".join(head) + "\n" + "".join("\t".join(r) + "\n" for r in rows)
    (REVIEW / name).write_text(text, encoding="utf8", newline="\n")
    print(f"{name}: {len(rows)} rows")


def story():
    """(problems, stale) for the chapters as the script reads now."""
    known = {r[0]: r[1:] for r in table("story.tsv")}
    with tempfile.TemporaryDirectory() as tmp:
        batches.chapters(ROOT / "docs/synopsis.md", Path(tmp))
        now = {p.stem: hashlib.sha1(p.read_bytes()).hexdigest() for p in Path(tmp).glob("*.txt")}
    bad = [f"story: {c}: never reviewed" for c in now if c not in known]
    bad += [f"story: {c}: the reviewer's fixes are open" for c, r in known.items() if c in now and r[1] == "fix"]
    return bad, [f"story: {c}: changed since its review" for c in now if c in known and known[c][0] != now[c]]


def majors():
    """{(review, id): digest of the English the reviewer saw} for each Critical/Important batch finding."""
    out = {}
    for path in sorted((ROOT / "work/review").glob("r[0-9][0-9].md")):
        seen = dict(r[:2] for r in batches.read_tsv(path.with_suffix(".txt.hashes")))
        for line in path.read_text(encoding="utf8").splitlines():
            c = line.split("\t")
            if len(c) == 3 and c[0] in ("C", "I"):
                out[path.stem, c[1]] = seen.get(c[1], "")
    return out


def findings():
    english = {k: e.get("en") or "" for k, e in batches.index().items()}
    rows = table("findings.tsv")
    bad = [f"findings: {r[0]} {r[1]}: not in docs/review/findings.tsv" for r in majors().keys() - {(r[0], r[1]) for r in rows}]
    for review, key, old, reason in rows:
        if batches.digest(english.get(key, "")) == old and reason == "-":
            bad.append(f"findings: {review} {key}: the English is still the one the review rejected, and no reason is given")
    return bad if rows else ["findings: docs/review/findings.tsv is empty"]


def drawn():
    """{picture: sha1 of its pixels} with every group applied."""
    work = bytearray(gfx.original())
    gfx.apply(work)
    names = sorted({cells[0] for g in gfx.groups() for _, cells in gfx.rows(g)})
    return {n: hashlib.sha1(gfx.Picture(work, n).rgb.tobytes()).hexdigest() for n in names}


def slots(picture):
    return {int(n) for n in picture.split(":")[0].split("+")}


def surveyed():
    """Slots of section 1 of the survey: every table row and every list line under it."""
    out = set()
    for line in SURVEY.read_text(encoding="utf8").split("\n## 2.")[0].split("\n## 1.")[1].splitlines():
        field = line.split("|")[2] if line.startswith("| ") else line.split(":** ")[1] if ":** " in line else ""
        for a, b in re.findall(r"(\d+)(?:–(\d+))?", " ".join(re.findall(r"`([\d–, ]+)`", field))):
            out |= set(range(int(a), int(b or a) + 1))
    return {s for s in out if s < gfx.SLOTS}


def pictures():
    now, rows = drawn(), table("pictures.tsv")
    known = {r[0]: r[1:] for r in rows}
    have = set().union(*map(slots, [*known, *now]))
    for first, rest in gfx.twins(gfx.original()).items():
        if have & {first, *rest}:
            have |= {first, *rest}
    bad = [f"pictures: slot {s} is in the survey but neither drawn nor explained" for s in sorted(surveyed() - have)]
    bad += [f"pictures: {n}: never looked at" for n in now if n not in known]
    bad += [f"pictures: {n}: {r[1]}: {r[2]}" for n, r in known.items() if r[1] not in ("ok", "as is") or (r[1] == "as is" and r[2] == "-")]
    return bad, [f"pictures: {n}: redrawn since somebody looked at it" for n in now if n in known and known[n][0] != now[n]]


def record():
    reasons = {(r[0], r[1]): r[3] for r in table("findings.tsv")}
    rows = [[*key, old, reasons.get(key, "-")] for key, old in sorted(majors().items())]
    write("findings.tsv", ("review", "id", "digest of the rejected English", "why it stayed (if it did)"), rows)
    looks = sorted((ROOT / "work/qa").glob("gfx*/verdicts.tsv"))  # gfx, gfx2, ...: the later look wins
    if not looks:
        sys.exit("no work/qa/gfx*/verdicts.tsv: somebody has to look at the pictures first")
    seen = {r[0]: r[1:3] for path in looks for r in batches.read_tsv(path)}
    asis = [r for r in table("pictures.tsv") if r[2] == "as is"]
    now = drawn()
    same = {sha: seen[n] for n, sha in now.items() if n in seen}  # a sheet shows identical drawings once
    rows = [[n, sha, *(seen.get(n) or same.get(sha, ["unseen", "-"]))] for n, sha in now.items()]
    write("pictures.tsv", ("picture", "sha1 of the drawing", "verdict", "note"), [[c or "-" for c in r] for r in rows + asis])


def main(args):
    if args == ["--record"]:
        return record()
    with ProcessPoolExecutor(2) as pool:
        text, pics = pool.submit(story), pool.submit(pictures)
        lint = batches.main(["lint"])
        found = findings()
        (story_bad, story_stale), (pic_bad, pic_stale) = text.result(), pics.result()
    bad, stale = story_bad + found + pic_bad, story_stale + pic_stale
    print("\n".join(bad + stale))
    print(f"phase 6: {len(bad)} problems, {len(stale)} changed since their review")
    return 1 if lint or bad or (stale and args != ["--commit"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
