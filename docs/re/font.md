# Font Architecture and English Engine Plan

All findings below are **verified** from disassembly (`0x80015514..0x800155C4`, `0x80013F84..0x80013FEC`, `0x80043A50..0x80043B00`) and extracted TIM textures (`work/recon/font/`, `work/recon/slots/`).

## 1. Main 12×16 Dialogue & UI Font (verified)
- **Source:** `EARTH.MPD` slots `736..740` (sectors `0x5EE0, 0x5F01, 0x5F22, 0x5F43, 0x5F64`, 33 sectors each).
  - Loaded once at startup by `0x80015484` (`slti $v0, $v0, 5` loop at `0x80015514..0x80015588`).
  - **Event font swaps.** EVENT.MPD opcode `0x44` references slots 742–746 and restores 739/740. An EXE-only search misses these references. Keep English glyphs off pages 3 and 4 unless the swaps are handled. See [extraction.md](extraction.md).
- **Format:** 4bpp PS1 TIM (`flag = 0x8`), 256×256 px (`64×256` 16-bit VRAM words).
  - Uploaded to VRAM X = `0x240 + page * 64` (`576, 640, 704, 768, 832`), Y = `0x100` (`256`) -> GPU texture pages `0x19, 0x1A, 0x1B, 0x1C, 0x1D`.
  - CLUT uploaded from the last loaded page (slot 740) to VRAM `(0x20, 0x1E0)`, 16 colors × 16 rows. Rows `0..4` hold the 5 text colors (white, pink/red, blue, yellow, green), all anti-aliased against black (`0x0000` at color index 1; index 0 is transparent or white? Note `pal0[0] = 0x7FFF`, `pal0[1] = 0x0000`, `pal0[2..15]` grayscale/color shades — check exact alpha/transparency bit when generating English glyphs!).
- **Grid:** 21 columns × 16 rows = 336 glyphs/page × 5 pages = 1,680 slots; each cell is **12×16 px** (`u = col * 12`, `v = row * 16`).
- **Sprite allocation limit (important for Phase 5!):**
  - `mess_update` allocates `0x66` (**102**) `GsSPRITE`s per window slot (`0x800154AC`, `addiu $a1, $zero, 0x66`). English text has ~2× as many characters per page as Japanese; in Phase 5 we must check if 102 glyphs/page is ever exceeded (and raise `0x66` if needed — heap has ~77 KB free, and raising 102 -> 192 costs only 7 × 90 × 36 = 22 KB, or allocate per-slot dynamically!).
  - `draw_static_str` allocates `count_glyphs * 36` dynamically from the header, so it has no fixed glyph count cap (only screen width!).

## 2. Small 8×8 HUD/Menu Font (verified)
- **Source:** `EARTH.MPD` slot `975` (`sec 0x7DAF`, loaded at `0x80013F88`).
  - Note: slots `976, 982, 983` are similar/identical 8×8 font copies (`982 == 983 == 976`); verify in Phase 5 whether any scene loads `976` (`sec 0x7DD0` had no direct EXE immediate ref).
- **Format:** 4bpp PS1 TIM, 256×256 px, loaded to VRAM `(0x380, 0x100)` (`tpage 0x1E`), CLUT `(0, 0x1E0)`.
- **Glyph rows:** top 56 px (`y = 0..55`) hold 8×8 glyphs (`0-9`, punctuation, hiragana, katakana, `A-Z`, `英数`, etc.); lower rows hold UI window borders and name-entry elements.
- **Mapping:** `0x80098278` holds 74 `(u, v)` byte pairs indexed by `draw_small_str` (`0x80017A28`). Already has full `A-Z` at indices `11..36` and `0-9` at `0..9`! We can add lowercase `a-z` / extra punctuation if needed by reusing unused kana cells in slot 975 and extending/patching `0x80098278`.

## 3. Ending Credits 16×16 Font (verified)
- **Source:** `EARTH.MPD` slots `987..990` (`sec 0x7F3B`, 4 pages, loaded by `0x80043A50..0x80043B00`).
- **Format:** 4bpp PS1 TIM, 256×256 px (16×16 grid = 256 glyphs/page), VRAM X = `0x2C0, 0x300, 0x340, 0x380`, Y = `0` (`tpages 0x0B..0x0E`), CLUT `(0x20 + page*16, 0x1E0)`.
- Indexed by `DATA.MPD` chunk 3 (`CEL`) and chunk 4 (`BGD`, 20×225 tiles).

## 4. Phase 5 English Font / VWF Strategy (preliminary design, to be spiked in Phase 5)
Because BOTH `mess_update` (`0x80015820`) and `draw_static_str` (`0x80017838`) render individual `GsSPRITE` quads per character with a simple `cursor_x += 12` (`addiu $v0, $v0, 0x0c` at `0x80015F70` and `0x80016548`, and `index * 12` at `0x800178D0..0x800178E4`), implementing a **true proportional VWF** (with 1-byte or 2-byte ASCII/extended glyph codes on Page 0) is extraordinarily clean:
- Keep Page 0's glyph grid (`12×16` cells) for an anti-aliased proportional English font (uppercase, lowercase, digits, punctuation — ~96 glyphs fit easily in Page 0 rows 0–4 or alongside existing ASCII/digits, with 12 px max cell width and per-glyph advance width table `width[code]` of 4–10 px!).
- Hook `mess_update` (3 places: normal char `0x80016548`, `{NAME}` char `0x80015F70`, and sprite `w` if needed) and `draw_static_str` (`0x800178CC..0x800178E8`, replace `index * 12` with running `cursor_x += width[code]`) to advance X by `width[code]`!
- Also check **block 6 of `MESS.MPD`** (`128,628 / 131,072` bytes = 98.1% full!): at 2 bytes/char, English (~1.8× character count of Japanese) would overflow 128 KB in block 6 and block 0 (`93.4%`)!
  - **Clean solution (for Phase 5 spike):** Support **1-byte ASCII** (`0x20..0x7E` or `0x01..0x7F`) in `mess_update` and `draw_static_str`! With 1 byte per English character (instead of 2 bytes per Japanese character), English text will actually be **SMALLER** than the original Japanese in every single `MESS.MPD` block AND in `SLPS_020.24` (easily fitting in-place with zero buffer overflow)!
  - Watch out for 2-byte alignment of `lhu` on MIPS R3000: if we use 1-byte ASCII mode, read with `lbu` instead of `lhu` (with a 2-byte escape or high-bit `0x80..0xFF` for control codes/special glyphs), so odd addresses never cause an `AdEL` exception!
- Also remember **Name Entry (`0x80099BC8`)**: replace the Japanese keyboard pages with full uppercase + lowercase English letters + digits + symbols, and verify save/reload roundtrip of `{NAME}` (`0x800BA3CC`).
