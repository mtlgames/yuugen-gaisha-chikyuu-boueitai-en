"""Story pass over whole chapters by an independent agent: python -X utf8 tools/story_review.py [chapter number ...]

    default: chapters whose text docs/review/story.tsv has not recorded as reviewed

Writes work/qa/story/reports/<chapter>.md. Its last line carries the SHA-1 of the chapter text the reviewer was given;
`--record` files every report that still matches its chapter in docs/review/story.tsv (tools/phase6_check.py reads it).
"""
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "work/qa/story"
TABLE = ROOT / "docs/review/story.tsv"
HEAD = "# chapter\tsha1 of the chapter text the reviewer read\tverdict\tassessment\n"

RULES = """
## This run
Everything you need is in this prompt: the brief, the glossary, the style reference, the synopsis, the authored-text
rules, the settled wordings and the whole chapter. Don't open files.
Control codes: the Japanese shows them; the English doesn't need them. ` / ` is a fixed row break, ` || ` a page break;
the build adds wrapping, speaker labels and closing codes. Choice rows hold 36 characters. The speaker labels listed
under "Relabelled lines" are corrected in the build. Alternative lines follow each other where the game branches.
The special character ㍋ is drawn as "00M" and ㌔ as "0K", so money prints in full.
Read every line of the final text. Report real problems only. Do not report wording you would merely phrase differently,
nor a suggestion listed under "Settled wordings".

After the Assessment, end the report with a line `FIXES`, then one line per Critical or Important issue:
C or I, a tab, the id, a tab, the complete replacement English for that id in the authored form (same number of ` / `
rows and the same {codes} as the current English). Then a line `MINORS` and one line per Minor: id, a tab, the note.
Leave a block empty when there is nothing to put in it. Last line: `END`.
"""


def read(path):
    return (ROOT / path).read_text(encoding="utf8")


def sha(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def recorded():
    lines = TABLE.read_text(encoding="utf8").splitlines() if TABLE.exists() else []
    return {c[0]: c[1:] for c in (line.split("\t") for line in lines if line and line[0] != "#")}


def review(path):
    out = S / "reports" / f"{path.stem}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    chapter, digest = path.read_text(encoding="utf8"), sha(path)
    ids = set(re.findall(r"^>> (\S+)", chapter, re.M))
    settled = [line for line in read("docs/polish.md").splitlines() if "(kept" in line and line.split()[2] in ids]
    text = "\n\n".join([read("docs/story-reviewer-brief.md"), RULES, "## glossary.md\n" + read("glossary.md"),
                        "## style-reference.md\n" + read("docs/style-reference.md"),
                        "## synopsis.md\n" + read("docs/synopsis.md"),
                        "## Relabelled lines\n" + read("tbl/relabel.tsv"),
                        "## Settled wordings\n" + "\n".join(settled), "## CHAPTER\n" + chapter])
    skill = subprocess.run([sys.executable, "tools/skill.py"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    for _ in range(2):
        p = subprocess.run([sys.executable, "-X", "utf8", f"{skill}/scripts/review_agent.py", "codex", "--out", str(out)],
                           cwd=ROOT, input=text, text=True, encoding="utf8", capture_output=True)
        if p.returncode == 0 and out.exists() and "FIXES" in (body := out.read_text(encoding="utf8")):
            out.write_text(f"{body.rstrip()}\nREVIEWED {digest}\n", encoding="utf8", newline="\n")
            print(path.stem, body.split("\nFIXES")[-1].split("\nMINORS")[0].count("\t") // 2, "fixes", flush=True)
            return True
    print(path.stem, "FAILED", p.returncode, (p.stderr or p.stdout)[-300:], flush=True)
    return False


def gate(*args):
    """The skill's story gate: work/qa/story/manifest.tsv and verdicts/."""
    return subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "qa_gate.py", *args], cwd=ROOT).returncode == 0


def file_minors(notes):
    """Add the notes docs/polish.md doesn't hold yet, open or ticked."""
    path = ROOT / "docs/polish.md"
    old = path.read_text(encoding="utf8")
    add = [f"- [ ] {key} - {note}\n" for key, note in notes if f"] {key} - {note}" not in old]
    path.write_text(old.rstrip("\n") + "\n" + "".join(add), encoding="utf8", newline="\n")
    print(f"{len(add)} new notes in {path.name}")


def record():
    rows, notes, manifest = recorded(), [], "work/qa/story/manifest.tsv"
    filed = gate("init", manifest, "work/qa/story/chapters", "--glob", "*.txt")
    for path in sorted((S / "chapters").glob("*.txt")):
        report = S / "reports" / f"{path.stem}.md"
        body = report.read_text(encoding="utf8") if report.exists() else ""
        fixes, _, minors = body.split("\nFIXES")[-1].partition("\nMINORS")
        verdict = re.search(r"### Assessment\s+(\w+)[\s:-]*(.*)", body)
        if not body.rstrip().endswith(f"REVIEWED {sha(path)}") or not verdict:
            print(f"{path.stem}: not reviewed in its current wording")
            continue
        rows[path.stem] = [sha(path), "fix" if fixes.strip() else verdict[1], verdict[2].replace("\t", " ")]
        notes += [line.split("\t", 1) for line in minors.split("\nEND")[0].splitlines() if "\t" in line]
        filed &= gate("verdict", f"work/qa/story/reports/{path.stem}.md", f"work/qa/story/verdicts/{path.stem}.tsv")
    TABLE.parent.mkdir(exist_ok=True)
    TABLE.write_text(HEAD + "".join("\t".join([k, *v]) + "\n" for k, v in sorted(rows.items())), encoding="utf8", newline="\n")
    print(f"{len(rows)} chapters in {TABLE.name}: " + ", ".join(sorted({v[1] for v in rows.values()})))
    file_minors(notes)
    return gate("check", manifest, "work/qa/story/verdicts") and filed


def main(args):
    subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "chapters"], cwd=ROOT, check=True)
    if args == ["--record"]:
        return record()
    gate("init", "work/qa/story/manifest.tsv", "work/qa/story/chapters", "--glob", "*.txt")
    done = recorded()
    chapters = sorted((S / "chapters").glob("*.txt"))
    want = [c for c in chapters if c.stem[:2] in args] if args else [c for c in chapters if done.get(c.stem, [""])[0] != sha(c)]
    with ThreadPoolExecutor(10) as pool:
        return all(list(pool.map(review, want)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(0 if main(sys.argv[1:]) else 1)
