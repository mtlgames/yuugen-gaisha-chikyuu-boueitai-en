# Extracting the Japanese script

Run `python -X utf8 tools/extract.py` to verify the disc, unpack it and write 34 UTF-8 TSVs in `work/script/`. Use `--out script` to regenerate the tracked copies before translation. The writer refuses to replace a file with a populated final column. Once English work starts, merge changes by ID from the scratch output.

Run `python -X utf8 -m pytest -q tests/test_extract.py` for the phase check. It unpacks the original BIN in a temporary directory and checks the first seven fields against the tracked rows. It also reconstructs the source ranges described below. See [text.md](text.md) for the engine addresses.

## TSV conventions

Each of the 15,150 rows represents one physical string in a distinct pool. Three of them (`x10c5c`, `x10c94`, `x10ccc`, kind `tiles`) are the headings of the database pages, stored as rows of 8×8 tile numbers. Identical text at different addresses keeps separate IDs. All references to a shared address belong to the same row.

- `id` uses the first decimal message slot in the block, or `u` plus the block-relative hex offset for a string with no pointer. Block 98 uses the record number. EXE IDs use the low five digits of the RAM address, except for the two save titles, which use file offsets.
- `file`, `offset` and comma-separated `pointers` identify the source file, start of the record (including its header) and locations of all pointer **slots**. Both offsets and slot locations are hexadecimal byte offsets in that file. For repeated blocks use the canonical block 12 offsets.
- `kind` selects `mess`, `static`, `small` or `save`. The static header is rebuilt from the code and visible glyph counts. Keep the fixed 36-byte stride of block 98 and the 32-byte Shift-JIS save fields.
- `font` selects a table. A suffix such as `+470b` selects a specific cell where multiple cells have the same transcription. These suffixes belong to the original encoding. They do not add visible characters.
- `jp` preserves spaces, punctuation and controls. Split only on tabs. `en` is empty for translation. Handle the keyboard grids and blank records as UI layout in the marker pass.

The halfword controls in code order are `{color0}` through `{color4}`, `{speed0}` through `{speed4}`, `{wait}`, `{scroll}`, `{wait_keep}`, `{NAME}`, `{n}`, `{page}`, `{keep}` and `{end}`. Only `{wait_keep}`, `{keep}` and `{end}` terminate a message. Small text uses byte FF for `{end}`. Save fields use `{pad}` for each zero byte. Unknown bytes are written as `[XX]` in disc order.

## Coverage verified on the original disc

- **MESS.MPD** rebuilds all 100 blocks from zero. Walking each distinct pool to the last nonzero byte covers 14,404 pointer targets plus 23 strings with no slot. Blocks 1, 2, 7, 24, 25 and 28 have 2, 1, 1, 3, 4 and 12 such strings respectively. All 53,255 pointer slots in the distinct tables land at record starts. Blocks 12–19 and 37–97 are 69 identical instances **including** block 12. Copy the rebuilt block to every instance. Block 98 has 70 static records.
- **DATA.MPD** chunk 2 holds one title message. Its 再開 codes are 1112 and 1F01, different from the EXE copy at 80098D98. Chunks 3 and 4 are the graphical staff roll. `credit_rows` reads all 225 rows of 20 tile IDs. `credit_chunks` rebuilds the 1,024 CEL entries and BGD including blank tiles and padding. The credits still need graphics work.
- **SLPS_020.24** has 663 slots pointing to 646 distinct records. The test searches every byte offset for additional pointers to those records. Two slots point to 8009A0B4 (Show 04). The unreferenced Show 05 at 8009A0C8 is preserved separately. Two more records hold the save title. The test regenerates the table at 8009A954 that points into the Extras pointer table. Four records have nonzero material following their declared length. Preserve the extra FC FF FE FF after 8009C608 and 8009C628 and 00 0C after 8009C778 and 8009FA4C.

The EXE test reconstructs file offsets `[894FC,90814)` with zero alignment fill. It copies only these non-string intervals unchanged (hex RAM addresses with 800 prefix omitted, end exclusive).

| Start | End | Contents or observed structure |
|---|---|---|
| 9AA14 | 9ABEC | Movie table, index permutations and parameters |
| 9B8DC | 9B9DC | 256 single-byte values following the mail table |
| 9B9F4 | 9BFEC | Numeric halfword arrays |
| 9C060 | 9C098 | Coordinate and layout constants |
| 9C9C4 | 9CC44 | Fixed-stride parameter records |
| 9D184 | 9F8D0 | Padding and tactical graphics/animation data |

## Reading confidence and follow-up

The tests prove byte coverage and sample readings. They cannot establish the reading of every low-resolution glyph, confirm reachability, or detect text assembled by game code or baked into artwork.

`tbl/main.txt` follows TIMs 736–740 in row order, 21 glyphs per row. `tbl/alternate.txt` holds replacement pages. In EVENT.MPD look for `44 00 <TIM little endian> C0 40 08 00` for page 3 and `D0 40` for page 4. The script also reloads 739 and 740. Event numbers and MESS numbers can differ. The following assignments are inferred from loads and readings in the affected blocks.

| TIM | Page | MESS blocks |
|---|---|---|
| 742 | 3 | 20, 21, 27, 28 |
| 743 | 3 | 30 |
| 744 | 4 | 6, 9, 10, 11 |
| 745 | 3 | 22, 29, 31–36 |
| 746 | 3 | 23–26 |

After unpacking, `python -X utf8 tools/glyph_context.py 744 4a 440d` shows usage counts and neighboring glyphs for hex prefixes. With NumPy installed, `python -X utf8 tools/glyph_context.py 744 compare` suggests shared cells by comparing TIM pixels. Check uncertain readings against the original art and context.

Block 12 appears to be an earlier prologue with a different kanji order. No matching complete font or direct EVENT opcode 5A load was identified. The `legacy` table has provisional readings inferred from context. 817 of its 1,022 rows still contain byte escapes. All are retained. Verify reachability in the marker pass before deciding how to handle them. No other script file currently has byte escapes.
