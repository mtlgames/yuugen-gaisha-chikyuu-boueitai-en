"""Save editor for Yuugen Gaisha Chikyuu Boueitai (PS1, SLPS_020.24).

Starts from a genuine game-written PS1 memory card (.mcd) containing BISLPS-02024
(never zeros), edits save slot 0..3 fields, keeps summary/integrity tokens in sync,
and optionally toggles Extras (おまけ) unlock.

Usage:
  python -X utf8 tools/debug/save.py info work/saves/base.mcd
  python -X utf8 tools/debug/save.py edit work/saves/base.mcd work/saves/test_rich.mcd \
      --slot 0 --week 12 --funds-oku 99 --funds-man 9999 --all-idols --max-stats --all-mails --extras
  python -X utf8 tools/debug/save.py edit work/saves/base.mcd work/saves/test_longname.mcd \
      --slot 0 --name-codes 0A16,0A16,0A16,0A16,0A16,0A16 --week 5 --idols 0,1,2,3,4
"""
import argparse
import struct
import sys
from pathlib import Path

MCD_SIZE = 131072
BLOCK_SIZE = 0x2000
SAVE_MAGIC = b"Programed by Kitamu-\x00"
SLOT_OFFSET = 0x300
SLOT_SIZE = 0x580
SUMMARY_OFFSET = 0x200
EXTRAS_OFFSET = 0x1F80
FILE_NAME = b"BISLPS-02024"


def find_save_block(mcd: bytearray) -> int:
    """Return byte offset in .mcd of the first block of BISLPS-02024."""
    for slot in range(1, 16):
        frame = mcd[slot * 0x80 : (slot + 1) * 0x80]
        flag = struct.unpack_from("<I", frame, 0)[0]
        name = frame[0x0A:0x1E].split(b"\x00")[0]
        if flag == 0x51 and name == FILE_NAME:
            return slot * BLOCK_SIZE
    raise SystemExit("BISLPS-02024 not found in memory card; start from a game-written .mcd")


def fix_dir_checksums(mcd: bytearray) -> None:
    """Recompute standard PS1 XOR checksums on directory frames 0..15."""
    for i in range(16):
        off = i * 0x80
        xor = 0
        for b in mcd[off : off + 0x7F]:
            xor ^= b
        mcd[off + 0x7F] = xor


def cmd_info(args) -> int:
    mcd = bytearray(Path(args.mcd).read_bytes())
    if len(mcd) != MCD_SIZE:
        raise SystemExit(f"Expected {MCD_SIZE}-byte .mcd, got {len(mcd)}")
    base = find_save_block(mcd)
    magic = mcd[base + SUMMARY_OFFSET + 0x20 : base + SUMMARY_OFFSET + 0x35].split(b"\x00")[0]
    extras = mcd[base + EXTRAS_OFFSET : base + EXTRAS_OFFSET + 0x15].split(b"\x00")[0]
    print(f"File: {args.mcd} (BISLPS-02024 at 0x{base:X})")
    print(f"  Summary magic: {magic!r}")
    print(f"  Extras flag  : {extras!r} ({'UNLOCKED' if extras == b'Programed by Kitamu-' else 'locked'})")
    for s in range(4):
        tok = struct.unpack_from("<I", mcd, base + SUMMARY_OFFSET + s * 4)[0]
        wk = struct.unpack_from("<H", mcd, base + SUMMARY_OFFSET + 0x14 + s * 2)[0]
        soff = base + SLOT_OFFSET + s * SLOT_SIZE
        tail = struct.unpack_from("<I", mcd, soff + 0x57C)[0]
        oku, man = struct.unpack_from("<2H", mcd, soff + 0x41C)
        idols = list(mcd[soff + 0x40A : soff + 0x411])
        name = [f"{x:04X}" for x in struct.unpack_from("<6H", mcd, soff + 0x4CC) if x != 0]
        status = "EMPTY" if tok == 0 else ("OK" if tok == tail else f"CORRUPT(tok={tok:#x}!=tail={tail:#x})")
        print(f"  Slot {s}: {status} week={wk} funds={oku}oku {man}man idols={idols} name={name}")
    return 0


def cmd_edit(args) -> int:
    mcd = bytearray(Path(args.src).read_bytes())
    if len(mcd) != MCD_SIZE:
        raise SystemExit(f"Expected {MCD_SIZE}-byte .mcd, got {len(mcd)}")
    base = find_save_block(mcd)
    s = args.slot
    if not (0 <= s <= 3):
        raise SystemExit("--slot must be 0..3")

    soff = base + SLOT_OFFSET + s * SLOT_SIZE

    # If copying from another slot (e.g., populating slot 1..3 from slot 0)
    if args.copy_from is not None:
        src_off = base + SLOT_OFFSET + args.copy_from * SLOT_SIZE
        mcd[soff : soff + SLOT_SIZE] = mcd[src_off : src_off + SLOT_SIZE]

    if args.week is not None:
        struct.pack_into("<H", mcd, soff + 0x400, args.week)
    if args.funds_oku is not None:
        struct.pack_into("<H", mcd, soff + 0x41C, args.funds_oku)
    if args.funds_man is not None:
        struct.pack_into("<H", mcd, soff + 0x41E, args.funds_man)
    if args.all_idols:
        for i in range(7):
            mcd[soff + 0x40A + i] = 1
    elif args.idols is not None:
        wanted = {int(x) for x in args.idols.split(",") if x.strip() != ""}
        for i in range(7):
            mcd[soff + 0x40A + i] = 1 if i in wanted else 0
    if args.max_stats:
        for i in range(7):
            ioff = soff + i * 0x20
            mcd[ioff + 0] = 250  # stamina
            mcd[ioff + 1] = 250  # energy
            mcd[ioff + 2] = 0    # stress
            for st in range(8):
                struct.pack_into("<H", mcd, ioff + 6 + st * 2, 999)
    if args.all_mails:
        for i in range(16):
            mcd[soff + 0x460 + i] = 0xFF
            mcd[soff + 0x470 + i] = 0x00
    if args.name_codes is not None:
        codes = [int(x, 16) for x in args.name_codes.split(",") if x.strip()]
        if len(codes) > 7:
            raise SystemExit("Player name max 7 glyph codes (null-terminated in 8 u16s)")
        for i in range(8):
            struct.pack_into("<H", mcd, soff + 0x4CC + i * 2, codes[i] if i < len(codes) else 0)
    if args.set_flag:
        for spec in args.set_flag:
            b_str, bit_str, val_str = spec.split(":")
            byte_i, bit_i, val = int(b_str, 0), int(bit_str, 0), int(val_str, 0)
            if val:
                mcd[soff + 0x200 + byte_i] |= (1 << bit_i)
            else:
                mcd[soff + 0x200 + byte_i] &= ~(1 << bit_i)
    if args.extras:
        mcd[base + EXTRAS_OFFSET : base + EXTRAS_OFFSET + len(SAVE_MAGIC)] = SAVE_MAGIC

    # Ensure intro-seen flag bit is set so loading enters LOG.OS cleanly
    mcd[soff + 0x3FA] |= 0x80

    # Sync summary magic, week, and integrity token (slot_token[s] == slot[+0x57C] != 0)
    mcd[base + SUMMARY_OFFSET + 0x20 : base + SUMMARY_OFFSET + 0x20 + len(SAVE_MAGIC)] = SAVE_MAGIC
    tok = struct.unpack_from("<I", mcd, base + SUMMARY_OFFSET + s * 4)[0]
    if tok == 0:
        tok = struct.unpack_from("<I", mcd, soff + 0x480)[0] or 0x10
    struct.pack_into("<I", mcd, base + SUMMARY_OFFSET + s * 4, tok)
    struct.pack_into("<I", mcd, soff + 0x57C, tok)
    wk = struct.unpack_from("<H", mcd, soff + 0x400)[0]
    struct.pack_into("<H", mcd, base + SUMMARY_OFFSET + 0x14 + s * 2, wk)

    fix_dir_checksums(mcd)
    out = Path(args.dst)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(mcd)
    print(f"wrote {out} (slot {s}, week={wk}, tok={tok:#x})")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="Inspect slots and checksums of a .mcd file")
    p_info.add_argument("mcd")

    p_edit = sub.add_parser("edit", help="Edit a save slot in a game-written .mcd file")
    p_edit.add_argument("src", help="Base game-written .mcd")
    p_edit.add_argument("dst", help="Output .mcd")
    p_edit.add_argument("--slot", type=int, default=0, help="Target save slot 0..3 (default 0)")
    p_edit.add_argument("--copy-from", type=int, help="Copy base data from another slot 0..3 first")
    p_edit.add_argument("--week", type=int, help="Week/date index (+0x400)")
    p_edit.add_argument("--funds-oku", type=int, help="Funds upper digits (0..9999 oku)")
    p_edit.add_argument("--funds-man", type=int, help="Funds lower digits (0..9999 man)")
    p_edit.add_argument("--all-idols", action="store_true", help="Activate all 7 idols")
    p_edit.add_argument("--idols", help="Comma-separated idol indices 0..6 to activate")
    p_edit.add_argument("--max-stats", action="store_true", help="Set stamina/energy=250, stress=0, stats=999")
    p_edit.add_argument("--all-mails", action="store_true", help="Unlock all 128 Logos MailExpress emails")
    p_edit.add_argument("--name-codes", help="Comma-separated hex 16-bit glyph codes for player name (e.g. 0A16,0A16,0A16)")
    p_edit.add_argument("--set-flag", action="append", help="Set/clear event flag byte:bit:0|1 (repeatable)")
    p_edit.add_argument("--extras", action="store_true", help="Unlock Extras (おまけ) on title screen")

    a = ap.parse_args(argv)
    return cmd_info(a) if a.cmd == "info" else cmd_edit(a)


if __name__ == "__main__":
    sys.exit(main())
