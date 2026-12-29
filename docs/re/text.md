# Text Engines, Encoding, Control Codes, and Text Ranges

All findings below are **verified** by MIPS disassembly of `SLPS_020.24` and live decoding of strings from `MESS.MPD`, `DATA.MPD`, and `SLPS_020.24` (`work/recon/decode_probe.py`), plus in-game screenshots (`work/recon/title_probe/`).

## Overview of Text Renderers (verified)
Scanning `SLPS_020.24` for all font `tpage` calculations (`+ 0x19` and `0x1E`) and BIOS calls (zero `Krom2RawAdd` calls) proves there are **exactly four** text rendering paths in the game:

1. **Message / Dialogue Engine (`mess_update` at `0x80015820`)**
   - 7 concurrent window slots (`struct MsgWin` of `0x44` = 68 bytes each at `0x800BA5E8`), each pre-allocated `0x66` (102) `GsSPRITE`s (`36` bytes each) via `0x8001566C` at init (`0x80015484`).
   - `set_mess_base(uint32_t *table)` at `0x80015730` stores the active pointer table base in `0x174($gp)` (21 callers).
   - `open_mess_win(int slot, int msg_id, uint32_t packed_xy)` at `0x8001573C` (59 callers) loads `ptr = mess_base[msg_id]` and starts typing glyphs from the 12×16 font (`tpage 0x19..0x1D`, 12 px X advance, 16 px Y line height).
2. **Static UI String Renderer (`draw_static_str` at `0x80017838`, 74 callers)**
   - Renders length-prefixed 16-bit glyph strings immediately into a freshly `malloc`'d `GsSPRITE` array:
     ```c
     struct StaticStr {
         uint16_t count_codes;  // number of uint16 entries in codes[] (including 0xFFD0..0xFFD4)
         uint16_t count_glyphs; // number of visible glyphs (allocates count_glyphs * 36 bytes)
         uint16_t codes[count_codes];
     };
     ```
   - Uses the exact same 12×16 glyph encoding and `0xFFD0..0xFFD4` color codes as `mess_update`, advancing X by `12` px per glyph.
   - Freed via `0x800179A8` (`free` loop).
3. **Small 8×8 UI String Renderer (`draw_small_str` at `0x80017A28`, 27 callers)**
   - Reads `0xFF`-terminated 1-byte string indices (`strlen_ff` at `0x80017C10`).
   - Maps each byte `b` to `(u, v)` via the 74-entry 2-byte table at `0x80098278` (file `0x88A78`), drawing 8×8 `GsSPRITE`s from `tpage 0x1E` (`EARTH.MPD` slot 975) at `8` px X advance, CLUT `(0, 0x1E0 + color)`.
4. **Ending Credits Tilemap (`0x80043A14` / `0x80043BD8`)**
   - Uses PS1 `libgs` `CEL` (`DATA.MPD` chunk 3, 1,024 cells of 16×16) + `BGD` (`DATA.MPD` chunk 4, 20×225 tilemap = 320×3600 px scrolling staff roll; 1,212 non-zero tiles) referencing 4 font TIM pages (`EARTH.MPD` slots `987..990` at VRAM `0x2C0, 0x300, 0x340, 0x380` = tpages `0x0B..0x0E`).
5. **Memory Card Save Title (Shift-JIS, 2 copies in `SLPS_020.24`)**
   - `0x800106DC` (file `0x000EDC`) and `0x80012548` (file `0x002D48`): `（有）地球防衛隊` (`81 69 97 4C 81 6A 92 6E 8B 85 96 68 89 71 91 E0`), null-padded, alongside `BISLPS-02024` / `TIBOU_SAVE_SUM`.

## 16-bit Glyph Encoding (verified)
Every character in `mess_update` and `draw_static_str` is a 16-bit little-endian halfword (`code < 0xFFD0`):

```
page = (code >> 12) & 0x0F   // 0..4  -> GPU tpage = 0x19 + page (EARTH.MPD slots 736..740)
row  = (code >>  8) & 0x0F   // 0..15 -> texture v = row * 16
col  =  code        & 0xFF   // 0..20 -> texture u = col * 12
```

- Verified by disassembly at `0x80015E50..0x80015EB4`, `0x8001641C..0x80016480`, and `0x800178F8..0x80017958`.
- Across all of `MESS.MPD`, `1,643` distinct glyph codes appear (out of `5 × 16 × 21 = 1,680` cells); `max col = 20`, `max row = 15`, `max page = 4`.
- `0x0000` is page 0, row 0, col 0 = fullwidth space (`　`).
- Page 0 layout (verified against `work/recon/font/page_0.png`):
  - Row 0 (`0x0000..0x0014`): space, `0-9`, `、。，．・…ー～！？`
  - Row 1 (`0x0100..0x0114`): `「」『』“”×＋－÷＝△□☏↓／♥💧⁉%♪`
  - Rows 2–5 (`0x0200..0x0514`): Hiragana + `○×※ヶ`
  - Rows 6–9 (`0x0600..0x0914`): Katakana + `ⅠⅡⅢ`
  - Rows A–B (`0x0A00..0x0B14`): `A-Z`, `r`, `s`, `V`, `*{};★∞◎<>()'&`
  - Rows C–F (`0x0C00..0x0F14`): `:` + kanji
- Pages 1–4 (`0x1000..0x4F14`): Kanji (plus a few stray lowercase letters used in Japanese text: `h a t` at end of Page 1, `e l o w a y`, `t i f u`, `h d b` on Page 4).

## Control Codes (`0xFFD0..0xFFFF`, verified)
Dispatched by jump table at `0x800102B8` (48 entries for `0xFFD0..0xFFFF`, checked at `0x80015900..0x80015934`). **Every control code is a single 16-bit halfword with 0 argument bytes:**

| Code | Handler | Behavior | Observed count in `MESS.MPD` |
|---|---|---|---:|
| `0xFFD0..0xFFD4` | `0x80016298` | Set text color/CLUT index `0..4` (`clut_y = 0x1E0 + (code & 0xF)`). Also supported in `draw_static_str` (`0x800178A8..0x800178C8`). `0`=white, `1`=red/pink, `2`=blue, `3`=yellow (speaker names), `4`=green. | `0xFFD0`: 12,088; `0xFFD1`: 3; `0xFFD3`: 12,091 |
| `0xFFE0..0xFFE4` | `0x80016230` | Set typewriter delay speed `0..4` (bits 12..15 of `slot->flags`; forced to `0` if fast-forward bit 1 is set). | (used in EXE static `mess` tables) |
| `0xFFF8` | `0x80015938` | Wait for Circle (`pad & 0x20`), play SE 1, move cursor up 16 px (`cursor_y -= 16`, `cursor_x = start_x`), advance ptr. Displays 4-frame animated cursor while waiting. | 4,044 |
| `0xFFF9` | `0x80015A28` | Scroll-up step (slides existing glyphs up by `0x168($gp)` px/frame until 16 px scrolled, drops top row and shifts sprite array). Always appears in groups of 4 around `0xFFF8`. | 16,176 |
| `0xFFFA` | `0x80015D20` | Wait for Circle, play SE 1, finish keeping text on screen (`state = 4`, `done = 2`). | 4 |
| `0xFFFB` | `0x80015D68` | Insert player name: reads `0x0000`-terminated `uint16_t[]` glyph buffer at `0x800BA3CC` (`0x800B9F00 + 0x4CC`), draws each glyph at 12 px advance. | 1,371 |
| `0xFFFC` | `0x80015FCC` | Newline (`cursor_x = start_x`, `cursor_y += 16`). | 43,944 |
| `0xFFFD` | `0x80016008` | Wait for Circle, play SE 1, clear page (`char_count = 0`, reset cursor to `start_x/y`, clear fast-forward bit 1). | 2,430 |
| `0xFFFE` | `0x80016110` | End string immediately without button wait, keep text on screen (`state = 4`, `done = 2`). | 836 |
| `0xFFFF` | `0x8001613C` | Wait for Circle, then close/clear window (`state = 1`, `done = 2`, calls `0x80016754`). | 13,564 |
| All other `0xFFD5..0xFFF7` | `0x800162E8` | Treated as normal character (none appear in script). | 0 |

## Text Ranges and Pointer Formats (verified)

### 1. `MESS.MPD` (100 blocks × 128 KB)
- **Blocks `0..97, 99` (31 unique blocks across 99 slots):**
  - Loaded to `0x800E0000..0x800FFFFF` (128 KB max per block).
  - Begins with `uint32_le ptrs[N]` pointing directly to `0x800E0000 + offset`; `N = (ptrs[0] - 0x800E0000) / 4`.
  - Block breakdown:
    - `0..11`: 12 unique adventure/story blocks (used 32 KB..128.6 KB; block 6 is tightest at `128,628 / 131,072` = 98.1% full!).
    - `12..19, 37..97`: **69 identical copies** of one block (`hash=ae035869`, 1,025 ptrs, 1,022 unique, 111,364 B = prologue/common dialogue). Rebuild must update all 69 copies identically.
    - `20..36`: 17 unique mission/tactical/news blocks (used 9 KB..113 KB).
    - `99`: 193 ptrs (192 unique, 16,650 B) — Logos MailExpress emails.
  - The 31 unique blocks have **53,255 pointer slots**, **14,404 distinct targets** and **23 more messages without pointers**. See [extraction.md](extraction.md) for coverage and alternate font pages.
- **Block `98` (`sec 0x1880`, file `0xC40000`):**
  - Loaded by `0x80056A80` to `0x80190000`, first `0x1000` bytes copied to `0x0012F000`.
  - 70 fixed-size **36-byte** `StaticStr` records (35 pairs of 2-line robot/equipment descriptions, `count_codes = 16, count_glyphs = 16`, padded with `0x0000`). Indexed at `0x80056AEC` by `(id - 1) * 72`.

### 2. `DATA.MPD` Chunk 2 (`sec 0x32`, file `0x19000`)
- Loaded to `0x800E0000` (54 bytes used of 51,200): 1 pointer (`0x800E0004`) -> title menu string (`はじめから\nつづきから\nミッション再開\nおまけ\n[END_KEEP]`).

### 3. `SLPS_020.24` Static Tables (`0x80098CFC .. 0x800A0014`, file `0x894FC .. 0x90814`)
All EXE UI strings reside in this contiguous region (plus the 2 Shift-JIS save titles at `0x800106DC`, `0x80012548`):

- **`set_mess_base` pointer tables (null/code-terminated `mess` strings):**
  - `0x800991A8` (24 ptrs -> `0x80098CFC..0x800991A6`): Memory card prompts & errors
  - `0x80099680` (7 ptrs -> `0x80099208..0x8009967E`): Idol profile/status sheets
  - `0x80099850` (3 ptrs -> `0x800997D4..0x80099850`): Idol selection prompts
  - `0x80099BC8` (7 ptrs -> `0x800998CC..0x80099BC8`): Name entry keyboard grids (hiragana, katakana, alphabet/symbols)
  - `0x8009A140` (5 ptrs) & `0x8009A1EC` (1 ptr): Embedded inside the `0x8009A0DC` run (`0x80099DA8..0x80099E5B`, `0x80099804`)
  - `0x8009A17C` (4 ptrs) contains message prompts between two static tables.
  - `0x8009AA04` (4 ptrs -> `0x8009A960..0x8009AA04`): Mail inbox headers/status
- **`draw_static_str` pointer tables (`StaticStr` format):**
  - `0x80099760` (19 ptrs): Character names
  - `0x800997CC` (2 ptrs): UI labels
  - `0x800998B0` (7 ptrs): Weekdays / dates
  - `0x8009A0DC` (25 ptrs), `0x8009A154` (10 ptrs), `0x8009A18C` (3 ptrs), `0x8009A198` (5 ptrs), `0x8009A1AC` (16 ptrs) hold currency, equipment and UI labels.
  - `0x8009A37C` (42 ptrs), `0x8009A464` (6 ptrs): Schedule & training labels (`アイドル訓練`, etc.)
  - `0x8009A874` (56 ptrs + 3 subtable ptrs at `[56..58]` incl. `0x8009A92C` len 10): Sound/Movie/Extras UI (`PLAY:○ STOP:スタートボタン`)
  - `0x8009B6DC` (128 ptrs): Mail / database / mission titles (`タイトル000`...)
  - `0x8009B9EC` (2 ptrs): Short labels
  - `0x8009C10C` (12 ptrs), `0x8009C228` (19 ptrs), `0x8009C438` (34 ptrs), `0x8009C8C0` (65 ptrs, incl. 4 empty `0,0`), `0x8009D084` (64 ptrs): Unit/weapon/tactical menu strings (`93式...`, `NOTHING`, etc.)
  - `0x8009F93C` (12 ptrs), `0x8009FA04` (6 ptrs), `0x8009FA24` (2 ptrs), `0x8009FAE4` (11 ptrs), `0x8009FF74` (37 ptrs), `0x800A0008` (3 ptrs) include tactical controls (`L1・R1:方向転換`) and `LOGOS SAFEモード起動`.
- **`draw_small_str` 8×8 pointer tables (`0xFF`-terminated 1-byte indices):**
  - `0x8009AC24` (8 ptrs -> `0x8009ABEC..0x8009AC1C`): `AD201X`, ` X／ X`, `TOTAL`, `NO`, `ひらがな`, `カタカナ`, `英数`, `TITLE`
  - `0x8009C014` (9 ptrs -> `0x8009BFEC..0x8009C010`): `ハルカ`, `ミキ`, `ジーナ`, `アオイ`, `ミチル`, `ユカリ`, `クミコ`, `FREE`, spaces
  - `0x8009C04C` (5 ptrs -> `0x8009C038..0x8009C044` + `0x8009C010`): `テレビ`, `ラジオ`, `雑誌`, `ポスター`, spaces
- **Non-text tables in the same neighborhood (DO NOT EXTRACT AS TEXT):**
  - `0x8009851C..0x80098CF8` (`0x80098A68`, `0x80098C78`): window border `LINE_F2` coordinate tables
  - `0x8009AA14..0x8009AA67`: `MOVIE.STR` table (7 × 12 bytes)
  - `0x8009AAF8..0x8009AB80` (`0x8009AB38`, `0x8009AB68`): index permutation tables
  - `0x8009D6D0..0x8009F8CF` (`0x8009DE08`, `0x8009E008`, `0x8009E03C`, `0x8009E1A4`, `0x8009E6D4`, `0x8009F190`): tactical map/battle sprite animation data
  - `0x800A02FC..0x800B9B1F` (`0x800A17B4` etc.): sprite UV structs, trig tables, battle packets

### 4. `DATA.MPD` Chunks 3 & 4 (`sec 0x4B`, `0x64`)
- Credits `CEL` (1,024 cells, 8,200 B used) + `BGD` (20×225 uint16 tilemap, 8,997 B used).
