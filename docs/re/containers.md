# Disc Layout and `.MPD` Containers

All findings are for the Japan release dump `rom/Yuugen Gaisha Chikyuu Boueitai (Japan).bin` (`SLPS_020.24`, SHA-1 in `rom.sha1`).

## Prior work (verified)
- Web search confirmed **no public English translation patch**, community extractor, or disassembly exists for *Yuugen Gaisha Chikyuu Boueitai* (`SLPS-02024`, Media Rings / Japan Art Media, April 1999).
- Official English spellings found directly inside the game's own assets (`MOVIE.STR` streams 0-1 and `EARTH.MPD` slots 972, 980): **EARTH DEFENDERS CORP.**, **G.E.O. — Guard of Earth's Only One !!**, and character names **HARUKA, MIKI, JEENA, AOI, MICHIRU, YUKARI, KUMIKO, MOTOKO**.

## Compression (verified)
- **None.** Every `.MPD` archive and `SLPS_020.24` stores raw uncompressed PS1 data (TIM, CEL, BGD, SEQ, VAB, 16-bit text scripts, and event bytecode). Verified by reading all 81 callers of `mpd_read` (`0x800150e8`) and inspecting headers across every file on the disc.

## Disc file inventory (verified)
Unpacked via `dumpsxiso` to `work/disc/tree/` (`work/disc/layout.xml`):

| File | Size (bytes) | Sectors | Format / Stride | Notes |
|---|---:|---:|---|---|
| `SLPS_020.24` | 698,368 | 341 × 2048 | PS-X EXE | Base `0x80010000`, text size `0xAA000` (`0x80010000..0x800BA000`), entry `0x80076C84`, `$gp = 0x800B99F8`. No overlays. |
| `SYSTEM.CNF` | 69 | 1 × 2048 | Text | `BOOT = cdrom:\SLPS_020.24;1` |
| `EARTH.MPD` | 114,352,128 | 55,836 × 2048 | 1,692 × 33-sector (`0x10800` B) TIM slots | Every slot starts with `b"TIM\x00"` + `uint32_le(slot_index)` followed by a standard PS1 TIM (`0x00000010`). 1,484 8bpp (`flag=0x9`) + 208 4bpp (`flag=0x8`). 1,528 unique + 164 exact duplicates. |
| `MESS.MPD` | 13,107,200 | 6,400 × 2048 | 100 × 64-sector (`0x20000` B, 128 KB) blocks | Blocks `0..97, 99` load to `0x800E0000` (pointer table + 16-bit glyph strings; 31 unique blocks, 69 identical copies of block 12). Block `98` (`sec 0x1880`) loads to `0x80190000` then copies `0x1000` B to `0x0012F000` (70 × 36-byte fixed `StaticStr` records). |
| `EVENT.MPD` | 8,192,000 | 4,000 × 2048 | 100 × 40-sector (`0x14000` B, 80 KB) blocks | Loads to `0x80110000`. Event bytecode paired with `MESS.MPD` slots; 39 unique blocks. No inline text strings. |
| `DATA.MPD` | 307,200 | 150 × 2048 | 6 × 25-sector (`0xC800` B, 50 KB) chunks | Chunk 0 (`sec 0x00` -> `0x80150000`): game parameter tables. Chunk 1 (`sec 0x19` -> `0x80110000`): title/demo event. Chunk 2 (`sec 0x32` -> `0x800E0000`): title menu message block. Chunk 3 (`sec 0x4B` -> `0x801D0000`): credits `CEL`. Chunk 4 (`sec 0x64` -> `0x801D8000`): credits `BGD`. Chunk 5 (`sec 0x7D` -> `0x801C0000`): credits scroll timing. |
| `DEFTIM.MPD` | 270,336 | 132 × 2048 | 4 × 33-sector TIM slots | 2 all-zero (black) + 2 all-one solid clear TIMs (256×240 + 64×240 pairs). No text. |
| `MCELBGD.MPD` | 2,322,432 | 1,134 × 2048 | 21 sets × 54 sectors (18 `CEL` + 2×18 `BGD`) | Tactical map cell/background layers (`CEL\0`, `BGD\0`). No text. |
| `MAPDT.MPD` | 43,008 | 21 × 2048 | 21 × 1-sector `DAT\0` maps | Tactical grid data. No text. |
| `ATARI.MPD` | 49,152 | 24 × 2048 | 16 `atr\0` + 8 `DAT\0` (1-sector each) | Collision/hit data. No text. |
| `SEQ.MPD` | 2,359,296 | 1,152 × 2048 | 36 × 32-sector `SEQ\0` + `pQES` | PS1 MIDI music sequences. |
| `VAB.MPD` | 17,825,792 | 8,704 × 2048 | 34 × 256-sector `VAB\0` + `pBAV` | PS1 soundbanks. |
| `MOVIE.STR` | 91,629,600 | 39,225 × 2336 | 7 concatenated 320×240 MDEC STR streams | Mode 2 Form 2 (2336 B/sec). Indexed by 12-byte table at `0x8009AA14` in `SLPS_020.24`. |
| `DUMMY.STR` | 68,281,280 | 29,230 × 2336 | Unused padding copy | Never referenced in `SLPS_020.24` (`b"DUMMY"` absent). First ~4.5 MB matches `MOVIE.STR`. |
| `EARTH.XA` | 135,600,128 | 58,048 × 2336 | XA ADPCM audio | Interleaved channels 0, 4, 8, 12 (voiced dialogue / songs). |

## MPD Loader (`0x800150E8`, verified)
- Filename table in `SLPS_020.24` at `0x8009830C` (file `0x88B0C`), 12 entries × `0x2C` (44) bytes (`char name[20]` + `CdlFILE` filled at boot by `CdSearchFile`):
  - `0`: `\EARTH.MPD;1`
  - `1`: `\EVENT.MPD;1`
  - `2`: `\MESS.MPD;1`
  - `3`: `\MCELBGD.MPD;1`
  - `4`: `\MAPDT.MPD;1`
  - `5`: `\ATARI.MPD;1`
  - `6`: `\SEQ.MPD;1`
  - `7`: `\VAB.MPD;1`
  - `8`, `9`, `11`: `\DEFTIM.MPD;1`
  - `10`: `\DATA.MPD;1`
- Signature: `mpd_read(int file_idx, int sector_offset, int sector_count, void *dst_ram)` at `0x800150E8` (81 callers across `SLPS_020.24`).
- Caches last `(file_idx, sector_offset)` at `0x158($gp)` and `0x800B9B54`; skips CD read if both match.
- Calls `CdPosToInt(&table[file_idx].pos) + sector_offset`, `CdIntToPos`, `CdControl(CdlSetloc)`, `CdRead(sector_count, dst_ram, 0x80)`, loops `CdReadSync(1, ...)` and retries on `-1`.

## `MOVIE.STR` Table (`0x8009AA14`, verified)
Loaded by `play_movie(int movie_id)` at `0x80017F80` (4 callers: `0x800357B4`, `0x80044224`, `0x80045D24`, `0x8004AA00`). Table entry = `{uint32 sector_offset, uint32 frame_count, uint32 flag}`:

| ID | Sector Offset | Frames (~15 fps) | Content |
|---:|---:|---:|---|
| 0 | `0` (`0x0000`) | 1,165 (~78s) | Opening anime + vocal theme + burned-in Japanese credits (`EARTH DEFENDERS CORP.`) |
| 1 | `14,615` (`0x3917`) | 254 (~17s) | GEO recruitment commercial (`G.E.O. Guard of Earth's Only One !!`, `君も隊員にならないか？`, recruitment poster) |
| 2 | `17,831` (`0x45A7`) | 363 (~24s) | Base launch/hangar cutscene (`安全第一` background sign) |
| 3 | `22,411` (`0x578B`) | 378 (~25s) | Mecha launch / satellite dish sequence |
| 4 | `27,177` (`0x6A29`) | 243 (~16s) | Didacty Unit 1 activation |
| 5 | `30,265` (`0x7639`) | 288 (~19s) | Unit activation (hangar) |
| 6 | `33,913` (`0x8479`) | 421 (~28s) | Unit activation (dark mech) |
