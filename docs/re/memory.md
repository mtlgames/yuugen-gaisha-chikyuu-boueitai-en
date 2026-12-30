# RAM Memory Map, Free Space, and Debug Hooks

All addresses are for `SLPS_020.24` (dump SHA-1 in `rom.sha1`).

## PS-X EXE Header (verified)
- File size: `698,368` bytes (`0xAA800`), 2048-byte (`0x800`) PS-X EXE header + `0xAA000` payload.
- Load address: `0x80010000 .. 0x800BA000` (`RAM = file_off - 0x800 + 0x80010000`).
- Entry point (`pc`): `0x80076C84`.
- Global pointer (`$gp`): `0x800B99F8` (set at `0x80076D04`).
- Last non-zero byte in EXE file: `0x0AA31F` (`0x800B9B1F`); BSS begins immediately at `0x800B9B20`.

## Full 2 MB Main RAM Map (verified by `lui` xref scan + startup disassembly)

| RAM Range | Size | Purpose | Evidence |
|---|---:|---|---|
| `0x80000000..0x8000FFFF` | 64 KB | PS1 BIOS / Kernel | Standard PS1 |
| `0x80010000..0x80013FFF` | 16 KB | EXE `.rodata`/jump tables/lib strings | Jump table `0x800102B8`, `\MOVIE.STR;1` `0x80010378`, save title `0x800106DC`, `0x80012548` |
| `0x80014000..0x80098277` | ~529 KB | EXE `.text` (game code + PSX SDK libs) | Disassembly verified |
| `0x80098278..0x800A0013` | ~32 KB | EXE static UI text, MPD table, window coords, movie table | Verified by table scan (`text.md`) |
| `0x800A0014..0x800B9B1F` | ~103 KB | EXE non-text data (trig tables, sprite UVs, battle packets) | Verified by scan |
| `0x800B9B20..0x800CCA5F` | ~76 KB | BSS (zeroed at startup `0x80076C84..0x80076CA4`) | Max static `lui 0x800D` ref is `0x800CCA60` |
| `0x800CCA64..0x800DFFFF` | ~77 KB | `malloc` heap (`InitHeap(0x800CCA64, ...)` at `0x80076D10`) | Note: `InitHeap` passes size to stack bottom, but fixed `0x800E0000` buffer sits immediately above; heap usage stays below `0x800E0000` |
| `0x800E0000..0x800FFFFF` | 128 KB | `MESS.MPD` / `DATA.MPD` chunk 2 active message buffer | Loaded by `mpd_read(..., 0x800E0000)` |
| `0x80100000..0x8010FFFF` | 64 KB | Battle map in `0x80100000..0x801087FF`: battle main `0x80045E94` sets `gp+0x278 = 0x00100000` (KUSEG, so a search for `lui 0x8010` misses it), `0x80051970` copies 0x8800 bytes there from `BATTLE.MPD`, `0x80051B10`/`B28` read it. The rest is never written. Our movie captions use the whole range while a movie plays | **verified** by disassembly and `tools/freeram.py`. No clash: both movies of the battle flow (`0x8004AA00`, called at `0x80046030` and `0x8004610C`) come before `0x80046380`, which always fills the map again |
| `0x80110000..0x80123FFF` | 80 KB | `EVENT.MPD` / `DATA.MPD` chunk 1 active event script buffer | `mpd_read(..., 0x28, 0x80110000)` |
| `0x80124000..0x8012EFFF` | 44 KB | **Free-space candidate** (between EVENT end and blk 98) | **guess** — verify with `watch.lua` before using |
| `0x8012F000..0x8012FFFF` | 4 KB | `MESS.MPD` block 98 copy (accessed via KUSEG `0x0012F000`) | Copied at `0x80056A9C..0x80056AD8` |
| `0x80130000..0x8013FFFF` | 64 KB | GPU ordering tables / packet buffers | `0x80013BA4`, `0x80013BB8`, `0x80018888` |
| `0x80140000..0x8014FFFF` | 64 KB | `SEQ.MPD` active music sequence buffer | `0x80018D7C` |
| `0x80150000..0x8016FFFF` | 128 KB | `DATA.MPD` chunk 0 (`50 KB`) | `0x8003BB04` |
| `0x80170000..0x8018FFFF` | 128 KB | Secondary MPD load buffer / MDEC frame buffer | `0x800181F4`, `0x8001B708` |
| `0x80190000..0x801AFFFF` | 128 KB | Scratch TIM / VAB / SEQ / CEL / BGD / MDEC ring buffer | 165 `lui 0x8019` refs; `0x801A0000`, `0x801A4000` |
| `0x801B0000..0x801BFFFF` | 64 KB | Partial TIM copy buffer | `0x80015324`, `0x80043A18` |
| `0x801C0000..0x801CFFFF` | 64 KB | Credits scroll speed table (`DATA.MPD` chunk 5) / map buffer | `0x8001B6AC`, `0x80043B6C` |
| `0x801D0000..0x801DFFFF` | 64 KB | Credits `CEL` (`0x801D0000`), Credits `BGD` (`0x801D8000`), MDEC | `0x80043B10`, `0x80043B20` |
| `0x801E0000..0x801EFFFF` | 64 KB | GPU packet buffer | `0x80013AD4` |
| `0x801F0000..0x801F7FFF` | 32 KB | **Free-space candidate** (0 `lui` refs; below stack) | **guess** — verify stack peak + `watch.lua` before using |
| `0x801F8000..0x80200000` | 32 KB | Stack (`$sp = 0x801FFFF0`, reserve `0x8000` at `0x800A2550`) | Verified at `0x80076CC8..0x80076CE8` |

### Code/Data Free Space Strategy for Phase 5
- `SLPS_020.24` has BSS immediately at `0x800B9B20`, so we should NOT naively extend `SLPS_020.24` without adjusting BSS.
- **Better options (verify in Phase 5):**
  1. Load a small custom code/data payload into `0x80100000` from an unused `EARTH.MPD` slot. Only for the length of a movie: a battle overwrites the first 0x8800 bytes. Only `0x80108800..0x8010FFFF` could hold something for good.
  2. With 1-byte English encoding, translated static strings inside `0x80098CFC..0x800A0014` will shrink significantly vs 2-byte Japanese, leaving several KB of slack right inside the EXE's own data section too (good for small tables/widths!).

## Key RAM Variables for Phase 2 Debug Tool (verified)
- `0x800B9D48` (`0x800C0000 - 0x62B8`): Main game mode / state (`uint16`).
- `0x800BB110` (`0x800C0000 - 0x4EF0`): Active `EVENT.MPD` script PC (`uint32 *`), call stack at `0x800BB16C`, stack depth at `0x800BB153`.
- `0x800BB12C` / `0x800BB12E`: idol activity plan budget (`u16` 億, `u16` 万円), read when the plan screen opens (`0x8003BDB4`).
- `0x800BA5E8` (`0x800C0000 - 0x5A18`): 7 `MsgWin` structs (`0x44` bytes each).
- `0x800B9B6C` (`0x174($gp)`): Current `mess_base` pointer table address (`0x800E0000` or EXE static table).
- `0x800BA3CC` (`0x800B9F00 + 0x4CC`): Player entered name (`0x0000`-terminated `uint16_t[]` glyph codes, substituted by `0xFFFB`).
- `0x800B9F00` (`0x800C0000 - 0x6100`): Core game state / save struct (contains player name at `+0x4CC`, date/week/funds/flags — to be mapped in full in Phase 2!).
- Key functions for Phase 2 warps & string viewer:
  - `mpd_read`: `0x800150E8`
  - `set_mess_base`: `0x80015730`
  - `open_mess_win`: `0x8001573C`
  - `play_movie`: `0x80017F80`
  - `credits_init` / `credits_run`: `0x80043A14` / `0x80043BD8`
