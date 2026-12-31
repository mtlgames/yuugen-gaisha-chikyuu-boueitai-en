"""Turn authored English into the game's control-coded text (docs/re/layout.md).

The `en` column holds plain text: ` || ` starts a new page, ` / ` forces a line break, colour codes and {NAME} are
copied from the Japanese. render() adds the speaker line, wraps, pages and appends the closing code.
"""
import re
from functools import cache

import condensed
import extract as src
import latin
import marker

BREAK, PAGE = " / ", " || "
CODE = re.compile(r"\{\w+\}")
NAME = "{NAME}"
HEAD = re.compile(r"^((?:\{page\}|\{n\})*)\{color3\}[　 ]*([^{}　]+?)(?:\{color0\})?\{n\}(?=[　 ]*[「『(（])")
CHOICES = {"choice", "choice4", "places"}
DIALOGUE = {"story", "storyTop", "portrait", "portraitTop", "stack", "news", "notice", "toast"}
# group: (columns, rows) of the boxes that wrap but never page
FIXED = {"mail": (36, 4), "objective": (33, 2), "developmentDetail": (26, 2), "vehicleInfo": (36, 4)}
# StaticStr fields whose lines may be drawn as condensed strips when the 6 px font is too wide (tools/condensed.py)
STRIPS = {"stat", "attack", "schedule", "locked", "equipmentPrompt", "subject", "weapon", "development"}
SMALL = re.compile(r"[0-9A-Z :.\-/]*")


@cache
def boxes():
    out = {}
    for line in (src.ROOT / "docs/boxes.tsv").read_text(encoding="utf8").splitlines():
        if line and not line.startswith("#"):
            group, _, limit, *_ = line.split("\t")
            out[group] = int(limit)
    return out


@cache
def groups():
    """id -> box groups, from docs/groups.tsv (written by this file's --groups from the marker measurements)."""
    return {i: g.split(",") for i, g in (line.split("\t") for line in
            (src.ROOT / "docs/groups.tsv").read_text(encoding="utf8").splitlines())}


@cache
def speakers():
    return dict(line.split("\t") for line in (src.ROOT / "tbl/speakers.tsv").read_text(encoding="utf8").splitlines())


@cache
def relabel():
    """tbl/relabel.tsv: id, the real speaker, why. Lines the Japanese puts under the wrong name."""
    return dict(line.split("\t")[:2] for line in (src.ROOT / "tbl/relabel.tsv").read_text(encoding="utf8").splitlines())


def visible(text):
    return CODE.sub("", text)


def speaker(eid, jp):
    m = HEAD.match(jp) if set(groups().get(eid, ())) & DIALOGUE else None
    return relabel().get(eid, m[2]) if m else ""


def form(eid, jp):
    g = set(groups().get(eid, ()))
    if not g:
        return "none"
    if eid.startswith("m98") or not g & (CHOICES | DIALOGUE | set(FIXED) | {"briefing"}):
        return "rows"
    if g & set(FIXED):
        return "fixed"
    if "briefing" in g:
        return "briefing"
    if g & CHOICES:
        return "rows"
    if speaker(eid, jp):
        return "dlg"
    shown = [s for s in map(visible, re.split(r"\{(?:n|page|wait|scroll)\}", jp)) if s.strip("　 ")]
    if len(shown) == 1 and re.fullmatch(r"[　 ]*～.+～[　 ]*", shown[0]):
        return "caption"
    if "{wait}" not in jp and "{page}" not in jp and any(
            re.match(r"[　 ]{4}", s) or re.search(r"[　 ]{2}", s.strip("　 ")) for s in shown):
        return "rows"
    if "観客動員数" in jp:
        return "rows"
    return "dlg"


def view(eid, jp):
    """The Japanese as translators see it: the authored form's separators, no speaker line, no closing code."""
    if m := HEAD.match(jp) if speaker(eid, jp) else None:
        jp = jp[m.end():]
    jp = re.sub(r"\{(?:end|keep|wait_keep|pad|speed\d)\}", "", jp)
    jp = re.sub(r"(?:\{n\})*(?:\{wait\}|\{page\})", PAGE, jp)
    jp = re.sub(r"\{(?:n|scroll)\}[　 ]*", BREAK, jp)
    jp = re.sub(r"[　 ]*/(?:[　 ]*/)+[　 ]*(?!\|)", BREAK, jp)
    jp = re.sub(r"(?: / )*(?: \|\| )(?: / )*", PAGE, jp)
    return re.sub(r"^(?: \|\| | / |[　 ])+|(?: \|\| | / |[　 ])+$", "", jp)


def limit(eid):
    """Columns of the narrowest box this text appears in."""
    g = groups().get(eid, ())
    return min((boxes()[x] for x in g), default=0)


def condensed_fits(eid, line):
    """Whether a line too long for the normal font fits its box as a condensed strip."""
    g, size = set(groups().get(eid, ())), 8 if "small" in kind_of(eid) else 12
    if not g & (STRIPS | {"medium", "tinyName"}) or set(visible(line)) - set(condensed.GLYPHS) - {" "}:
        return False
    line = re.sub(r"\{(?!color)\w+\}", "", line)
    return sum(condensed.cells(line, size)) * size <= limit(eid) * (8 if size == 8 else 6)


def length(text):
    return len(visible(text.replace(NAME, "W" * 5)))


def fill(text, columns):
    """Greedy wrap to lines no longer than columns(row); a word longer than its row stays whole (a problem later).
    "Chief" and the player's name stay together."""
    out = []
    for part in text.split(BREAK):
        line = ""
        for word in re.findall(r"\S*Chief \{NAME\}\S*|\S+", part):
            if line and length(line) + 1 + length(word) > columns(len(out)):
                out.append(line)
                line = word
            else:
                line = f"{line} {word}" if line else word
        out.append(line)
    return out


def wrap(text, columns):
    """fill(), narrowed when the last line would be a lone short word."""
    best = fill(text, columns)
    if len(best) > 1 and length(best[-1]) < 8:
        for less in range(1, 14):
            trial = fill(text, lambda row: columns(row) - less)
            if len(trial) != len(best):
                break
            if length(trial[-1]) >= 8:
                return trial
    return best


def earlier(words, n):
    """Where to cut a sentence that fills its page up to word n and leaves only a word or two for the next one:
    after a comma or a dash if the second half has one, else where at least 20 letters go over."""
    if length(" ".join(words[n:])) >= 20:
        return n
    cuts = [i for i in range(len(words) // 2, n + 1) if length(" ".join(words[i:])) >= 20 and words[i - 1] != "/"]
    return next((i for i in reversed(cuts) if re.search(r"(?:[,;:]|--|\.\.\.)$", words[i - 1])), cuts[-1] if cuts else n)


def pages(text, first, rows, columns, spare=0):
    """[[line]]: authored pages, split further at sentence ends when one is too tall. The first page holds
    `first` text rows. columns(row on screen). spare: sprite cap per page, 0 for none."""
    out = []
    for authored in text.split(PAGE):
        rest = re.split(r"(?<=[.!?~\"')♪♥💧])(?<! [A-Z]\.)\s+(?![/a-z])", authored.strip())  # "P. Dick" stays whole
        while rest:
            cap = first if not out else rows
            offset = rows - cap

            def fits(t):
                lines = wrap(t, lambda row: columns(row + offset))
                return len(lines) <= cap and (not spare or sum(map(length, lines)) <= spare)

            n = next((n for n in range(len(rest), 0, -1) if fits(" ".join(rest[:n]))), 0)
            if n:
                chunk, rest = " ".join(rest[:n]), rest[n:]
            else:  # one sentence taller than the page: cut between words
                words = rest[0].split(" ")
                n = next((n for n in range(len(words) - 1, 0, -1) if fits(" ".join(words[:n]).removesuffix(" /"))), 0)
                if not n:
                    chunk, rest = rest[0], rest[1:]
                else:
                    n = earlier(words, n) if len(rest) == 1 else n
                    chunk, rest = " ".join(words[:n]).removesuffix(" /"), [" ".join(words[n:]).removeprefix("/ "), *rest[1:]]
            out.append(wrap(chunk, lambda row: columns(row + offset)))
    return out


def skeleton(jp, rows, centre=0):
    """Put one English row into each visible line of the Japanese, keeping blank rows, indents and other codes."""
    parts = re.split(r"(\{(?:n|page|wait|scroll|end|keep|wait_keep|speed\d)\})", jp)
    rows = iter(rows)
    for i, part in enumerate(parts):
        if i % 2 == 0 and visible(part).strip("　 "):
            row = next(rows)
            indent = len(part) - len(part.lstrip("　 "))
            parts[i] = " " * ((centre - length(row)) // 2 if centre else 2 * indent if not row.startswith(" ") else 0) + row
        elif i % 2 == 0:
            parts[i] = "".join(CODE.findall(part))
    return "".join(parts)


def slots(jp):
    return sum(bool(visible(s).strip("　 ")) for s in re.split(r"\{(?:n|page|wait|scroll)\}", jp))


@cache
def render(eid, jp, en):
    """The control-coded English, in the notation of the jp column."""
    kind = form(eid, jp)
    if kind == "rows":
        rows = [r.rstrip() for r in en.split(BREAK)]
        if len(rows) != slots(jp):
            raise ValueError(f"needs {slots(jp)} rows separated by ' / ', has {len(rows)}")
        return skeleton(jp, rows)
    if kind == "caption":
        return skeleton(jp, [en], 28)  # every ～place～ is indented for the narrow banner, whatever its group
    if "toast" in groups()[eid] and slots(jp) == 1:  # "Rescued": each window is placed so that its Japanese is centred
        width = max(2 * len(visible(s).strip("　 ")) for s in re.split(r"\{n\}", jp))
        return skeleton(jp, [" " * max(0, round((width - length(en)) / 2)) + en])
    close = re.search(r"\{(?:end|keep|wait_keep)\}$", jp)
    close = close[0] if close else ""
    if kind == "fixed":
        columns, rows = FIXED[groups()[eid][0]]
        lines = wrap(en, lambda row: columns)
        if len(lines) > rows:
            raise ValueError(f"{len(lines)} lines, box holds {rows} of {columns}")
        return "{n}".join(lines) + close
    if kind == "briefing":
        body = pages(en, 12, 12, lambda row: 30, latin.SPRITES)
        return "{page}" + "{page}".join("{n}".join(p) for p in body) + close
    g = set(groups()[eid])
    columns, rows = limit(eid), 3 if "stack" in g else 4
    name = speaker(eid, jp)
    lead = HEAD.match(jp)[1] if name else re.match(r"(?:\{page\})?", jp)[0]
    body = pages(en, rows - bool(name), rows, lambda row: columns - 3 if row == rows - 1 else columns)
    out = lead + (f"{{color3}}{speakers()[name]}{{color0}}{{n}}" if name else "") + "{n}".join(body[0])
    used = bool(name) + len(body[0])
    for page in body[1:]:
        if "{wait}" in jp and rows == 4:  # scroll the old rows out, as the Japanese does
            out += "{n}" * (5 - used) + "{wait}" + "".join("{scroll}" + s for s in (page + [""] * 4)[:4])
            used = 4
        else:
            out += "{page}" + "{n}".join(page)
    return out + close


def encode(coded):
    """Bytes for a mess string: ASCII, latin.SYMBOLS and the low byte of each control."""
    raw = bytearray()
    for part in re.split(r"(\{\w+\})", coded):
        if CODE.fullmatch(part):
            raw.append(marker.CTRL[part[1:-1]])
        else:
            raw.extend(latin.byte(c) for c in part)
    return bytes(raw)


def problems(eid, jp, en):
    """Layout faults of one authored line."""
    kind = form(eid, jp)
    if kind == "none":
        return []
    if re.search(r"(?<! )(?:\|\||/ )|(?:\|\|| /)(?! )", en) or en != en.rstrip():
        return ["separators are ' / ' and ' || ' with one space each side; no trailing spaces"]
    if kind in ("rows", "caption", "fixed") and PAGE in en:
        return ["this box has no second page"]
    try:
        coded = render(eid, jp, en)
        if "small" in kind_of(eid) and not SMALL.fullmatch(en):
            return ["small font: capitals and digits only"]
        raw = encode(coded)
    except (ValueError, KeyError) as e:
        return [str(e)]
    out = []
    if (peak := marker.sprite_peak(raw)) > latin.SPRITES:
        out.append(f"{peak} characters on screen, limit {latin.SPRITES}")
    columns = 28 if kind == "caption" else 30 if kind == "briefing" else \
        FIXED[groups()[eid][0]][0] if kind == "fixed" else limit(eid)
    for line in re.split(r"\{(?:n|page|wait|scroll)\}", coded):
        if length(line) > columns and not condensed_fits(eid, line):
            out.append(f"{length(line)} wide, limit {columns}: {visible(line)!r}")
    return out


@cache
def kind_of(eid):
    return "small" if set(groups().get(eid, ())) & {"tinyName", "mini", "medium", "keyTab", "year"} else "mess"


def _groups():
    """docs/groups.tsv from work/width/text.tsv (tools/marker_check.py)."""
    found = {f"x{a:05x}": ["heading"] for a in src.TILES}  # the marker build leaves them alone
    for line in (src.ROOT / "work/width/text.tsv").read_text(encoding="utf8").splitlines():
        key, group = line.split("\t")[:2]
        found.setdefault(key.split("#")[0], []).append(group)
    (src.ROOT / "docs/groups.tsv").write_text("".join(f"{k}\t{','.join(v)}\n" for k, v in found.items()),
                                              encoding="utf8", newline="\n")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--groups"]:
        _groups()
