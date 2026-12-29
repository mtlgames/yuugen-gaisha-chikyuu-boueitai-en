"""Rebuild text pools from decoded records and pointers on the original disc."""
from collections import Counter
from pathlib import Path
from struct import pack, unpack_from
from tempfile import TemporaryDirectory
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build
import extract as ex


@pytest.fixture(scope="module")
def original():
    work = build.ROOT / "work"
    work.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=work) as tmp:
        tree = build.unpack(Path(tmp))
        rows = list(ex.extract(tree))
        yield tree, rows


def test_checked_in_script(original):
    _, rows = original
    assert len({r.id for r in rows}) == len(rows) == 15150
    assert Counter(r.kind for r in rows) == {
        "mess": 14482, "static": 642, "small": 21, "save": 2, "tiles": 3,
    }
    for name, text in ex.tsv(rows).items():
        actual = (build.ROOT / "script" / name).read_text(encoding="utf8").splitlines()
        for a, b in zip(actual, text.splitlines(), strict=True):
            # Translations and future layout metadata are editable.
            assert len(a.split("\t")) == len(actual[0].split("\t"))
            assert a.split("\t")[:7] == b.split("\t")[:7]


def test_message_pools(original):
    tree, rows = original
    rebuilt = bytearray(100 * ex.BLOCK)
    title = bytearray(ex.CHUNK)
    slots = set()
    unreferenced = Counter()
    for row in rows:
        if row.file == ex.EXE:
            continue
        if row.file == ex.DATA:
            dest, start = title, 2*ex.CHUNK
        else:
            block = row.offset // ex.BLOCK
            dest = rebuilt
            start = block * ex.BLOCK
            if block == 98:
                assert len(row.encode()) == 36
            elif not row.pointers:
                unreferenced[block] += 1
        raw = row.encode()
        offset = row.offset - start
        origin = start if dest is rebuilt else 0
        target = origin + offset
        assert dest[target:target+len(raw)] == bytes(len(raw))
        dest[target:target+len(raw)] = raw
        for p in row.pointers:
            assert start <= p < row.offset and p % 4 == 0
            assert (row.file, p) not in slots
            slots.add((row.file, p))
            dest[origin+p-start:origin+p-start+4] = pack("<I", ex.BUFFER + offset)
    assert len(slots) == 53255 + 1
    assert unreferenced == {1: 2, 2: 1, 7: 1, 24: 3, 25: 4, 28: 12}
    assert len(ex.COPIES) == 69
    for i in ex.COPIES:
        rebuilt[i*ex.BLOCK:(i+1)*ex.BLOCK] = rebuilt[12*ex.BLOCK:13*ex.BLOCK]
    assert rebuilt == (tree / ex.MESS).read_bytes()
    assert title == (tree / ex.DATA).read_bytes()[2*ex.CHUNK:3*ex.CHUNK]


def test_exe_coverage(original):
    tree, rows = original
    data = (tree / ex.EXE).read_bytes()
    # Clear all text and pointer ranges including internal alignment bytes.
    # Preserve only the six non-text data runs catalogued in extraction.md.
    opaque = [(0x9AA14, 0x9ABEC), (0x9B8DC, 0x9B9DC), (0x9B9F4, 0x9BFEC),
              (0x9C060, 0x9C098), (0x9C9C4, 0x9CC44), (0x9D184, 0x9F8D0)]
    rebuilt = bytearray(len(data))
    occupied = set()
    targets = ex.exe_targets(data)
    # Search at every byte boundary, including outside the known tables.
    actual = {i for i in range(len(data)-3) if data[i+3] == 0x80 and
              unpack_from("<I", data, i)[0] - ex.BASE in targets}
    assert len(actual) == 663
    assert actual == {p for refs in targets.values() for p, _ in refs}

    def put(pos, raw):
        indexes = range(pos, pos+len(raw))
        assert occupied.isdisjoint(indexes), hex(pos)
        occupied.update(indexes)
        rebuilt[pos:pos+len(raw)] = raw

    for a, b in opaque:
        put(a-0xf800, data[a-0xf800:b-0xf800])
    put(0x9A954-0xf800, pack("<III", 0x8009A874, 0x8009A898, 0x8009A92C))
    for r in rows:
        if r.file != ex.EXE:
            continue
        raw = r.encode()
        put(r.offset, raw)
        for p in r.pointers:
            put(p, pack("<I", ex.BASE+r.offset))
        if tail := ex.TAILS.get(r.offset+0xf800):
            put(r.offset+len(raw), tail)
    assert rebuilt[0x894fc:0x90814] == data[0x894fc:0x90814]
    for start in ex.SAVES:
        assert rebuilt[start:start+32] == data[start:start+32]
    assert data.count("（有）地球防衛隊".encode("shift_jis")) == 2


def test_staff_roll(original):
    tree, _ = original
    data = (tree / ex.DATA).read_bytes()
    rows = ex.credit_rows(data)
    assert sum(bool(v) for row in rows for v in row) == 1212
    assert ex.credit_chunks(rows) == data[3*ex.CHUNK:5*ex.CHUNK]


def test_readings(original):
    _, rows = original
    by_id = {r.id: r.jp for r in rows}
    assert by_id["title"] == "はじめから{n}つづきから{n}ミッション再開{n}おまけ{n}{keep}"
    assert by_id["x99ee0"] == "これでいいかしら？{keep}"
    assert [by_id[f"x{a:05x}"].strip("　") for a in ex.TILES] == ["ステータス", "プロフィール", "アビリティ"]
    assert by_id["x9a0c8"] == "{color3}ショー05{color0}"
    assert by_id["m98_0000"] == "ディダクティの基本装備".ljust(16, "　")
    assert by_id["m12_0000"].startswith("『プロローグを見る』")
    assert all("[" not in r.jp for r in rows if r.font != "legacy")
    assert "ポスター{end}" in by_id.values()
    assert "ひらがな{end}" in by_id.values()
    assert "仕切った道" in by_id["m20_0000"]
    assert "管理局に到着" in by_id["m30_0014"]
    assert "～喫茶店マチス～" in by_id["m09_0000"]
    assert "気象庁" in by_id["m06_0636"]
    assert "順調" in by_id["m22_0052"]
    assert "守るんだ" in by_id["m23_0000"]
    assert any("{NAME}" in r.jp for r in rows)
    assert any("{wait}{scroll}" in r.jp for r in rows)
    assert sum(r.jp.endswith("{wait_keep}") for r in rows) == 4


def test_unknown_code_keeps_following_text():
    data = bytes.fromhex("00 02 d5 ff 01 02 ff ff")
    row = ex.entry("unknown", ex.MESS, data, 0, "mess")
    assert row.jp == "あ[D5][FF]い{end}"
    assert row.encode() == data
