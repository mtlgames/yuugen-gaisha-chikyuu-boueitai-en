"""An English build in its own folder passes every check of tools/verify.py, and the checks notice damage."""
import sys
from pathlib import Path
from struct import pack

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build
import extract as src
import gfx
import insert
import verify


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    disc = tmp_path_factory.mktemp("english")
    original = verify.read(build.unpack(disc / "original"))
    tree = build.unpack(disc / "stage")
    insert.insert(tree)
    return original, verify.read(tree)


def test_english_build_is_clean(files):
    assert verify.problems(*files) == []


def damaged(files, name, at, raw):
    original, built = files
    data = bytearray(built[name])
    data[at:at + len(raw)] = raw
    return verify.problems(original, {**built, name: bytes(data)})


def test_zeroed_mess_pointer(files):
    row = next(r for r in verify.records(build.DISC / "tree") if r.file == src.MESS and r.pointers)
    found = damaged(files, src.MESS, row.pointers[0], pack("<I", 0))
    assert f"{row.id}: pointer in block {row.offset // src.BLOCK} does not reach its text" in found


def test_changed_movie_table(files):
    at = 0x8009AA14 - verify.FILE
    found = damaged(files, src.EXE, at, bytes((files[1][src.EXE][at] ^ 1,)))
    assert any("outside the allowed ranges" in p for p in found)


def test_missing_redraw(files):
    start = 927 * verify.SLOT
    found = damaged(files, "EARTH.MPD", start, files[0]["EARTH.MPD"][start:start + verify.SLOT])
    assert any("927+928" in p and "original" in p for p in found)


def test_japanese_left_in_a_record(files):
    row = next(r for r in verify.records(build.DISC / "tree") if r.id == "x9b9dc")  # "Unread"
    original, built = files
    pos = int.from_bytes(built[src.EXE][row.pointers[0]:row.pointers[0] + 4], "little") - verify.FILE
    found = damaged(files, src.EXE, pos, row.encode())
    assert any(p.startswith("x9b9dc: pointer does not reach its text") for p in found)


def test_pointer_to_another_record(files):
    exe = files[1][src.EXE]
    found = damaged(files, src.EXE, 0x8C1EC, exe[0x8C1F0:0x8C1F4])  # "Read" copied over "Unread"
    assert any("does not reach its text" in p for p in found)


def test_japanese_twin_picture(files):
    start = 714 * verify.SLOT  # the duplicate of 713, the EARTH sign
    found = damaged(files, "EARTH.MPD", start, files[0]["EARTH.MPD"][start:start + verify.SLOT])
    assert "EARTH.MPD: slot 714 is not the approved redraw" in found


def test_null_keyboard_grid(files):
    found = damaged(files, src.EXE, 0x8A3C8, bytes(4))
    assert any("does not reach its grid" in p for p in found)


@pytest.mark.parametrize("at", (0x10C5C, 0x0EDC))  # a tile heading, a save title field
def test_damaged_heading_or_save_title(files, at):
    assert damaged(files, src.EXE, at, bytes(8)) != []


def test_japanese_after_the_title(files):
    row = next(r for r in verify.records(build.DISC / "tree") if r.file == src.DATA)
    tail = len(row.encode()) - 10
    found = damaged(files, src.DATA, row.offset + tail, row.encode()[tail:])
    assert any(p.startswith(f"{row.id}: ") for p in found)


def test_jump_into_a_patch_and_stale_reference(files):
    original, built = files
    exe = bytearray(original[src.EXE])
    at = 0x80014000 - verify.FILE
    exe[at:at + 4] = pack("<I", 2 << 26 | (0x80016410 & 0x0FFFFFFF) >> 2)  # j into the sprite code patch
    row = next(r for r in verify.records(build.DISC / "tree") if r.id == "x9b9dc")
    exe[at + 4:at + 8] = pack("<I", row.offset + verify.FILE)  # a pointer the extractor doesn't know
    found = verify.problems({**original, src.EXE: bytes(exe)}, built)
    assert any("jumps into the patched range at 0x80016410" in p for p in found)
    assert any(p.startswith("x9b9dc: moved, but") for p in found)
