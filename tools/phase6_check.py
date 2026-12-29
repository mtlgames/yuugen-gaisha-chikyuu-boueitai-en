"""Is the translation still complete and reviewed? python -X utf8 tools/phase6_check.py [--commit | --look DIR | --record [FILE ..]]

Checks what `batches.py check` (the recorded phase 6 command) can't see. The records are in docs/review/:
    story.tsv     every story chapter: the text an independent reviewer passed (tools/story_review.py)
    findings.tsv  every Critical/Important finding of the 60 batch reviews: its line changed since, or why it stayed
    pictures.tsv  every surveyed picture, movie and the staff roll: the drawing somebody looked at for leftover Japanese
                  and its number of English labels, or why it isn't redrawn ("as is")
--commit: text or pictures changed since their review are listed but don't fail (tools/check.py, so that a fix can be
          committed before it is reviewed again). A missing picture, label or caption always fails.
--look:   draws everything without a current approval into DIR and starts DIR/verdicts.tsv: look at each file, then write
          ok or issue over "unseen" (movies: watch `tools/movie.py preview`).
--record: rewrites findings.tsv from work/review/ and files such verdicts.tsv in pictures.tsv. A verdict counts only for
          the pixels it was given for. For a picture that shouldn't be drawn any more delete its row by hand.
"""
import hashlib
import re
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

import batches
import credits
import extract
import gfx
import movie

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
    bad += [f"story: {c}: the verdict is {r[1]!r}" for c, r in known.items() if c in now and r[1] not in ("ok", "fixed")]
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


def art():
    """{name: (pixels, English labels)} of every picture with all groups applied, the staff roll and each movie's captions."""
    work = bytearray(gfx.original())
    gfx.apply(work)
    labels = Counter()
    for g in gfx.groups():
        for _, cells in gfx.rows(g):
            labels[cells[0]] += cells[3] != "-"
    out = {n: (gfx.Picture(work, n).rgb, labels[n]) for n in sorted(labels)}
    out["staff roll"] = credits.roll(), len(credits.lines())
    caps = movie.captions()
    for m in sorted({c.movie for c in caps}):
        rows = [c for c in caps if c.movie == m]
        out[f"movie {m}"] = "\n".join(map(str, rows)).encode(), len(rows)
    return out


def digest(pixels):
    return hashlib.sha1(pixels if isinstance(pixels, bytes) else pixels.tobytes()).hexdigest()


def drawn():
    return {n: (digest(pixels), labels) for n, (pixels, labels) in art().items()}


def slots(picture):
    body = picture.split(":")[0]
    return {int(n) for n in body.split("+")} if body[0].isdigit() else set()


def section(n):
    return SURVEY.read_text(encoding="utf8").split(f"\n## {n}.")[1].split("\n## ")[0].splitlines()


def surveyed():
    """Slots of section 1 of the survey: every table row and every list line under it."""
    out = set()
    for line in section(1):
        field = line.split("|")[2] if line.startswith("| ") else line.split(":** ")[1] if ":** " in line else ""
        for a, b in re.findall(r"(\d+)(?:–(\d+))?", " ".join(re.findall(r"`([\d–, ]+)`", field))):
            out |= set(range(int(a), int(b or a) + 1))
    return {s for s in out if s < gfx.SLOTS}


def moving():
    """The Japanese of section 2 (movies) without a caption, and that of the original staff roll without an English line."""
    seen = {(int(c[1]), c[3].strip()) for c in (line.split("|") for line in section(2)) if len(c) == 5 and c[1].strip().isdigit()}
    have = {(c.movie, c.jp) for c in movie.captions()}
    bad = [f"movies: movie {m}: no caption for {jp}" for m, jp in sorted(seen - have)]
    bad += [f"movies: movie {m}: {jp} isn't in the survey" for m, jp in sorted(have - seen)]
    english = {row for row, _, _ in credits.lines()}
    roll = extract.credit_rows((ROOT / "work/disc/tree/DATA.MPD").read_bytes())
    # The English may sit one row off: a long name goes under its role.
    bad += [f"staff roll: nothing for row {y}" for y, row in enumerate(roll) if any(row) and not english & {y - 1, y, y + 1}]
    return bad + [f"movies: {p}" for p in movie.problems(movie.captions())]


def pictures():
    now, known = drawn(), {r[0]: r[1:] for r in table("pictures.tsv")}
    kept = {n for n, r in known.items() if r[1] == "as is"}
    have = set().union(*map(slots, [*kept, *now]))  # an approval of a drawing that is gone covers nothing
    for first, rest in gfx.twins(gfx.original()).items():
        if have & {first, *rest}:
            have |= {first, *rest}
    bad = [f"pictures: slot {s} is in the survey but neither drawn nor explained" for s in sorted(surveyed() - have)]
    bad += [f"pictures: {n}: never looked at" for n in now if n not in known]
    bad += [f"pictures: {n}: approved, but nothing draws it any more" for n in known if n not in now and n not in kept]
    bad += [f"pictures: {n}: {now[n][1]} English labels, {r[3]} when somebody looked at it"
            for n, r in known.items() if n in now and n not in kept and now[n][1] < int(r[3])]
    bad += [f"pictures: {n}: {r[1]}: {r[2]}" for n, r in known.items() if r[1] not in ("ok", "as is") or (r[1] == "as is" and r[2] == "-")]
    return bad + moving(), [f"pictures: {n}: redrawn since somebody looked at it"
                            for n in now if n in known and known[n][0] != now[n][0]]


def approved(now, looks):
    """{name: (verdict, note)}: looks are (picture, sha1, verdict, note); identical drawings share a verdict."""
    exact = {(r[0], r[1]): tuple(r[2:4]) for r in looks if r[2] != "unseen"}
    same = {sha: v for (_, sha), v in exact.items()}
    return {n: exact.get((n, sha)) or same[sha] for n, (sha, _) in now.items() if sha in same}


def look(folder):
    now = art()
    done = approved({n: (digest(p), k) for n, (p, k) in now.items()}, table("pictures.tsv"))
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for n, (pixels, _) in now.items():
        if n not in done:
            rows.append(f"{n}\t{digest(pixels)}\tunseen\t-\n")
            if not isinstance(pixels, bytes):
                Image.fromarray(pixels).save(folder / f"{n.replace('+', '_').replace(':', 'p').replace(' ', '_')}.png")
    (folder / "verdicts.tsv").write_text("".join(rows), encoding="utf8", newline="\n")
    print(f"{len(rows)} to look at in {folder}")


def record(files):
    reasons = {(r[0], r[1]): r[3] for r in table("findings.tsv")}
    rows = [[*key, old, reasons.get(key, "-")] for key, old in sorted(majors().items())]
    write("findings.tsv", ("review", "id", "digest of the rejected English", "why it stayed (if it did)"), rows)
    now, old = drawn(), table("pictures.tsv")
    new = [r for f in files for r in batches.read_tsv(Path(f))]
    for r in new:
        if r[1] != now.get(r[0], ("",))[0]:
            print(f"{r[0]}: redrawn or gone since that look, verdict ignored")
    good = approved(now, old + new)
    was = {r[0]: r for r in old}
    rows = [[n, sha, *good[n], str(labels)] if n in good else was.get(n) or [n, sha, "unseen", "-", str(labels)]
            for n, (sha, labels) in now.items()]
    rows += [r for r in old if r[0] not in now]  # "as is", and approved drawings that are gone: pictures() reports those
    write("pictures.tsv", ("picture", "sha1 of the drawing", "verdict", "note", "English labels"), rows)


def main(args):
    if args[:1] == ["--record"]:
        return record(args[1:])
    if args[:1] == ["--look"]:
        return look(Path(args[1]))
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
