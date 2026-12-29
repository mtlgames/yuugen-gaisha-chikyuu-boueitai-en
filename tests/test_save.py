"""Unit tests for tools/debug/save.py memory card editor."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "debug"))
import save


def make_base_mcd(path: Path) -> Path:
    mcd = bytearray(save.MCD_SIZE)
    mcd[0:2] = b"MC"
    # Directory entry for block 1: BISLPS-02024 (2 blocks)
    struct.pack_into("<I", mcd, 0x80, 0x51)
    struct.pack_into("<I", mcd, 0x84, 0x4000)
    struct.pack_into("<H", mcd, 0x88, 1)
    mcd[0x8A : 0x8A + len(save.FILE_NAME)] = save.FILE_NAME
    # Continuation entry for block 2
    struct.pack_into("<I", mcd, 0x100, 0x53)
    struct.pack_into("<H", mcd, 0x108, 0xFFFF)
    # Seed valid slot 0 summary + tail token
    base = save.BLOCK_SIZE
    struct.pack_into("<I", mcd, base + save.SUMMARY_OFFSET, 0x10)
    mcd[base + save.SUMMARY_OFFSET + 0x20 : base + save.SUMMARY_OFFSET + 0x20 + len(save.SAVE_MAGIC)] = save.SAVE_MAGIC
    struct.pack_into("<I", mcd, base + save.SLOT_OFFSET + 0x57C, 0x10)
    save.fix_dir_checksums(mcd)
    path.write_bytes(mcd)
    return path


def test_edit_syncs_fields_checksums_and_tokens(tmp_path):
    src = make_base_mcd(tmp_path / "base.mcd")
    dst = tmp_path / "edited.mcd"

    rc = save.main([
        "edit", str(src), str(dst),
        "--slot", "1", "--copy-from", "0",
        "--week", "12", "--funds-oku", "99", "--funds-man", "9999",
        "--all-idols", "--max-stats", "--all-mails",
        "--name-codes", "0A16,0A16,0A16,0A16,0A16,0A16",
        "--extras",
    ])
    assert rc == 0

    mcd = dst.read_bytes()
    assert len(mcd) == save.MCD_SIZE
    base = save.BLOCK_SIZE
    soff = base + save.SLOT_OFFSET + 1 * save.SLOT_SIZE

    # Summary & tail token must match and be non-zero
    tok = struct.unpack_from("<I", mcd, base + save.SUMMARY_OFFSET + 4)[0]
    tail = struct.unpack_from("<I", mcd, soff + 0x57C)[0]
    assert tok != 0 and tok == tail

    # Summary week mirrors slot week
    assert struct.unpack_from("<H", mcd, base + save.SUMMARY_OFFSET + 0x14 + 2)[0] == 12
    assert struct.unpack_from("<H", mcd, soff + 0x400)[0] == 12

    # Funds, idols, mails, player name, and Extras flag
    assert struct.unpack_from("<2H", mcd, soff + 0x41C) == (99, 9999)
    assert list(mcd[soff + 0x40A : soff + 0x411]) == [1] * 7
    assert mcd[soff + 0x460 : soff + 0x470] == b"\xFF" * 16
    assert struct.unpack_from("<7H", mcd, soff + 0x4CC) == (0x0A16,) * 6 + (0,)
    assert mcd[base + save.EXTRAS_OFFSET : base + save.EXTRAS_OFFSET + len(save.SAVE_MAGIC)] == save.SAVE_MAGIC

    # Directory XOR checksums valid
    for i in range(16):
        frame = mcd[i * 0x80 : (i + 1) * 0x80]
        xor = 0
        for b in frame[:0x7F]:
            xor ^= b
        assert frame[0x7F] == xor


def test_missing_game_file_refused(tmp_path):
    blank = tmp_path / "blank.mcd"
    blank.write_bytes(b"\x00" * save.MCD_SIZE)
    with pytest.raises(SystemExit, match="BISLPS-02024"):
        save.main(["info", str(blank)])
