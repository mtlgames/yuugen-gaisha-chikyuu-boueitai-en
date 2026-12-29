# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build pending. Phase 4 passed on 2026-12-30.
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
  - Phase 2 (debug tool): passed (`47/47 ok` via `scene_states.py regen`: 45 scenes + 2 edited saves, zero duplicate/wrong proof shots).
    - `tools/debug/warp.lua` + `tools/debug/scenes.tsv`: cold-boot warp patching `DATA.MPD` chunk 1 at `0x80110000` with exec hooks (`0x8004420C` Extras unlock, `0x80014718` New Game save seed, `0x80036364` `op 0x5A` event jump, `0x80046040` Mission Results shortcut) + dynamic resolvers for `ep01_card..ep15_card`, `movie_0..movie_6`, `battle_m01..battle_m21`, `basemap_00..basemap_17`, and opt-in `FAST=1` cheat.
    - `tools/debug/save.py` + `tools/debug/save_layout.md` (+ `tests/test_save.py`): PS1 memory card (`BISLPS-02024`, 2 blocks) editor syncing directory XOR checksums, summary magic (`Programed by Kitamu-`), slot integrity tokens (`summary.slot_token[s] == slot[+0x57C]`), and Extras unlock; verified via `--sav-cases "work/saves/test_*.mcd"` (`test_rich.mcd`, `test_longname.mcd`).
    - `tools/debug/viewer.lua`: renders any `MESS.MPD` block/ID range (`BLK`, `FROM_ID`, `TO_ID`) or static EXE `mess` table (`TABLE_ADDR`) in the game's own dialogue box via `op 0x31` hook (`0x800345DC`), handles multi-page (`0xFFF8`/`0xFFFD`) and `0xFFFE`-terminated strings, and logs `TEXT <hex_ptr>` for `textcover.py`.
  - Phase 3 (identity build) passed. `tools/build.py` verifies the single-track BIN, refreshes `work/disc/tree/` and `layout.xml` with dumpsxiso, then runs mkpsxiso 2.30. The rebuilt BIN matches all 481,150,992 bytes (SHA-1 `753921a92d84f93a1a3b6b6397a7813f65e15c0a`). PCSX-Redux boot smoke passed in `work/qa/smoke/`.
    - `tests/test_identity.py` packs an isolated tree, compares the whole BIN, checks the CUE and verifies that a temporary edit to `SYSTEM.CNF` reaches the same offset on disc. Keep this test on untouched assets when adding translation steps between `unpack` and `pack`.
  - Phase 4 (extraction) passed. `python -X utf8 -m pytest -q tests/test_extract.py` passed all six tests. `tools/extract.py` produced 15,147 records in 34 TSVs, including 23 messages with no pointer. Tests rebuild MESS, DATA chunks 2–4 (including the graphical staff roll), EXE text and pointer tables, and both save titles. See [extraction.md](re/extraction.md) for regeneration and coverage.
    - Japanese readings are provisional. Only the repeated block 12 has unresolved bytes (817 rows). All 69 copies round-trip. Check reachability before translation. EVENT.MPD swaps font pages 3 and 4 using TIMs 742–746.
- **Next:** Phase 5. Spike the English font and text engine, check the 102-sprite window limit and block 6 capacity, classify UI grids and blank records, then build and boot ID markers. Measure every text group's box in-game with screenshots and run the width gate.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
