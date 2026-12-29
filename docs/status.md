# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: not started. Phase 1 (research and recon) passed 2026-12-30.
- **Done:**
  - Phase 0 (setup): repo wired, PCSX-Redux qa-3 + scph5500 + mkpsxiso 2.30, boot smoke route green.
  - Phase 1 (research and recon): full RE notes written in `docs/re/` (`containers.md`, `text.md`, `font.md`, `memory.md`, `graphics.md`) and official English names recorded in `glossary.md`.
    - Confirmed no earlier translation patch exists and **zero compression** is used anywhere on the disc.
    - Mapped all `.MPD` containers (`mpd_read` at `0x800150E8`), `MOVIE.STR` (7 streams, table at `0x8009AA14`), and `DUMMY.STR` (unused padding).
    - Disassembled all 4 text engines: `mess_update` (`0x80015820`), `draw_static_str` (`0x80017838`), `draw_small_str` (`0x80017A28`), and ending credits `CEL`/`BGD` (`0x80043A14`, `DATA.MPD` chunks 3–4 + `EARTH.MPD` 987–990), plus 2 Shift-JIS memcard save titles in `SLPS_020.24`.
    - Verified 16-bit glyph encoding `(page<<12)|(row<<8)|col` into `EARTH.MPD` slots `736..740` (5× 4bpp 256×256 TIMs, 21×16 grid of 12×16 px glyphs, 1,643 used) and all 11 control codes `0xFFD0..0xFFFF` (0-arg halfwords).
    - Mapped all text ranges: `MESS.MPD` (100×128 KB blocks = 31 unique `mess` blocks with 14,404 unique strings + 69 duplicate copies of blk 12 + blk 98 with 70 fixed 36 B `StaticStr`s), `DATA.MPD` chunk 2 (title menu), `SLPS_020.24` (`0x80098CFC..0x800A0014` static `mess`/`StaticStr`/`8×8` tables).
    - Completed full static graphics-text survey across all 1,692 `EARTH.MPD` TIMs, `DATA.MPD` credits, and `MOVIE.STR` (`docs/re/graphics.md`).
    - Confirmed title option 3 is `ミッション再開` (Resume Mission from memcard SAFE mode, NOT a mission select).
- **Next:** phase 2: build the debug tool (`tools/debug/warp.lua`, `tools/debug/scenes.tsv`, save editor / `--sav-cases`, and string viewer calling `set_mess_base`/`open_mess_win`) so `scene_states.py regen` reaches every scene, UI screen, chapter card, movie, and ending credits from a cold boot. Key RAM hooks already found in `docs/re/memory.md` (`0x800B9D48` game mode, `0x800BB110` event PC, `0x800B9F00` save struct, `0x80015730`/`0x8001573C` text viewer, `0x80017F80` movies, `0x80043A14` credits).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
