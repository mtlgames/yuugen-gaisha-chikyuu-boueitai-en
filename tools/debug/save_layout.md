# Save File & Memory Card Layout (`SLPS_020.24`)

Verified by MIPS disassembly of `SLPS_020.24` (`0x800194A4..0x8001B4DC`, `0x800142BC..0x80014734`, `0x80044890..0x8004538C`, `0x80064000..0x800647A0`) and live inspection of a game-written `memcard1.mcd` (`work/recon/p_mksave/memcard1.mcd`).

## PS1 Memory Card File (`BISLPS-02024`)
- Standard 128 KB PS1 memory card (`.mcd`), 15 data blocks (`0x2000` bytes each, starting at card offset `0x2000`).
- Directory entry (frame 1 at `0x0080..0x00FF` on a clean card):
  - `+0x00` (`u32`): `0x00000051` (in-use first block; continuation block at next frame has `0x00000053`, `next = 0xFFFF`)
  - `+0x04` (`u32`): `16384` (`0x4000` bytes = 2 blocks)
  - `+0x08` (`u16`): next block index (`1` when occupying blocks 1 & 2)
  - `+0x0A` (`char[20]`): `"BISLPS-02024\0..."`
  - `+0x7F` (`u8`): standard PS1 directory frame XOR checksum (`xor` of bytes `0x00..0x7E`)

## `BISLPS-02024` Payload (`0x4000` bytes, e.g. card offset `0x2000..0x5FFF`)

| File Offset | Size | RAM Mirror | Contents |
|---|---:|---|---|
| `0x0000..0x01FF` | `0x200` (512 B) | `0x800BAD58` / `0x800C06D0` | PS1 `SC` header (`53 43 13 02`), Shift-JIS title `（有）地球防衛隊` at `+0x04`, 16-color icon CLUT at `+0x60`, 3-frame 16×16 icon pixels at `+0x80..0x1FF` |
| `0x0200..0x02FF` | `0x100` (256 B) | `0x800B9E00` | **Summary header** (`slot_val[4]`, `slot_week[4]`, magic `"Programed by Kitamu-"`) |
| `0x0300..0x087F` | `0x580` (1,408 B) | `0x800B9F00` | **Save Slot 0** (Slot 1 in UI) |
| `0x0880..0x0DFF` | `0x580` (1,408 B) | `0x800B9F00` | **Save Slot 1** (Slot 2 in UI) |
| `0x0E00..0x137F` | `0x580` (1,408 B) | `0x800B9F00` | **Save Slot 2** (Slot 3 in UI) |
| `0x1380..0x18FF` | `0x580` (1,408 B) | `0x800B9F00` | **Save Slot 3** (Slot 4 in UI) |
| `0x1900..0x1F7F` | `0x680` | `0x800B9F00` | Mid-mission SAFE-mode save (`0x580` B at `0x1900`) |
| `0x1F80..0x1FFF` | `0x80` (128 B) | temp `malloc` | **Extras (`おまけ`) unlock flag**: `"Programed by Kitamu-\0"` unlocks 4th title menu option (`0x80044890`); `"Nandattey-- by Taka\0"` or zeros keeps it hidden |
| `0x2400..0x337F` | `0xF80` | `0x800BD068`.. | Mid-mission SAFE-mode battle unit & map buffers (`0x2400`, `0x2F00`, `0x3100`, `0x3300`) |

## Summary Block (`+0x0200`, `0x800B9E00`) & Integrity Check (verified)
- `+0x00..+0x0F` (`u32[4]`): `slot_token[0..3]` — non-zero means slot is occupied; copied from `save_struct[+0x480]` on save (`0x8001AA54`).
- `+0x10..+0x13` (`u32`): reserved (`0`).
- `+0x14..+0x1B` (`u16[4]`): `slot_week[0..3]` — copy of `save_struct[+0x400]` (displayed as date in Save/Load slot list).
- `+0x20..+0x34` (`char[]`): `"Programed by Kitamu-\0"` (verified by `strcmp` at `0x8001A014`).
- **Load integrity check (`0x8001B328..0x8001B334`):** compares `*(u32*)(slot + 0x57C)` against `summary.slot_token[slot]`. If they differ (or token is `0`), load fails with corrupted-data state `0x64`. There is no byte-wise CRC over the `0x580` payload — matching `summary.slot_token[slot] == slot[+0x57C]` (non-zero) and keeping `summary.slot_week[slot] == slot[+0x400]` is exact.

## Core Save Struct (`0x580` bytes, `0x800B9F00`)

| Offset | Type | Field | Notes |
|---|---|---|---|
| `+0x000..+0x0DF` | `7 × 0x20 B` | Idol stat records | Order: `0=Haruka, 1=Miki, 2=Jeena, 3=Aoi, 4=Michiru, 5=Yukari, 6=Kumiko`. Inside each `0x20`-byte record: `+0x00 u8` stamina (体力), `+0x01 u8` energy (気力), `+0x02 u8` stress, `+0x06..+0x14 u16[8]` stats (knowledge/intuition/analysis/athletics/vocals/pitch/acting/charm; displayed `val / 10` or direct per stat). |
| `+0x200..+0x3FF` | `u8[512]` | Event bitflags | 4,096 story/event bits (`op 0x03` / `op 0x23`). `+0x3FA` (byte 506) bit 7 (`0x80`) = opening intro seen. `+0x3FC` = title choice (`1`=New Game, `2`=Continue). `+0x3FE` bit 5 (`0x20`) = battle victory flag. |
| `+0x400` | `u16` | `week` | Game week/date counter (`0` = AD 2016 Apr 1). Mirrored in `summary +0x14 + slot*2`. |
| `+0x40A..+0x410` | `u8[7]` | `active_idols` | `1` = idol recruited/active on LOG.OS Schedule & Database, `0` = inactive. |
| `+0x41A` | `u16` | `bankrupt` | `0` = normal, non-zero = bankrupt display. |
| `+0x41C` | `u16` | `funds_oku` | Funds upper digits (`億`, 100 millions, `0..9999`). |
| `+0x41E` | `u16` | `funds_man` | Funds lower digits (`万円`, 10 thousands, `0..9999`). |
| `+0x460..+0x46F` | `u8[16]` | `mail_received` | 128-bit bitmask of unlocked Logos MailExpress emails. |
| `+0x470..+0x47F` | `u8[16]` | `mail_read` | 128-bit bitmask of already-read emails (`0` = unread). |
| `+0x480` | `u32` | `play_ticks` | Counter copied to `summary.slot_token[slot]` and `+0x57C` when saving. |
| `+0x484..+0x4BB` | `u8[56]` | Weekly schedule | 7 idols × 8 bytes (Mon–Sun training/activity assignments). |
| `+0x4C4` | `u32` | `idol_count_or_cap` | Initialized to `7` on New Game. |
| `+0x4CC..+0x4DB` | `u16[8]` | `player_name` | `0x0000`-terminated 16-bit glyph codes (`0xFFFB` substitution). Default: `0x020F, 0x0400, 0x0202, 0x0000` (`たろう`). |
| `+0x4E9` | `u8` | `mission_id` | Last/active tactical mission (`1..21`). |
| `+0x4F4` | `s16` | `weekly_state` | Mode 8 state (`5` = Weekly Results `結果報告`). |
| `+0x4F8`, `+0x4FA` | `s16, s16` | `day_cur`, `day_prev` | Current day of week (`0..6`, `7` triggers Weekly Results). |
| `+0x57C` | `u32` | `integrity_token` | Must equal `summary.slot_token[slot]` (non-zero). |
