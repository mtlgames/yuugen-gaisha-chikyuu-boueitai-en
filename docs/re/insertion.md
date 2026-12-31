# Insertion (`tools/insert.py`, run by `tools/build.py`)

Gate: `python -X utf8 tools/phase7_check.py` (tests, review records, build, the built bytes against a second build and
`tools/verify.py`, the packed disc re-dumped, `romdiff.py --writes` on the build's write log, `boxes.py` on the English
export, polish notes closed). `tools/check.py` (pre-commit) runs an isolated English build through `verify.py` too
(`tests/test_build.py`): hook-site originals, jumps into patches, references to moved strings, allowed write ranges,
every pointer reaching its own record's bytes, keyboard grids, headings, save title fields, DATA title, EARTH slots
(twins too) against the redraws, original Japanese left in place (`verify.UNREACHABLE` holds the reasons), and any run of
two or more Japanese glyph codes, on both byte phases, anywhere in MESS.MPD, the title chunk or the EXE string pool. A run
passes only inside bytes `verify.explained` has matched to what the build means to put there, with the reason beside it.
The patched files are `tools/ledger.py` buffers: every destination span is logged as it is written (also when the bytes
are the original's), and a second write to a byte stops the build. Layered drawing happens in scratch copies; only
`gfx.LAYERS` groups may draw over each other. The log is `writes/<file>.txt` beside the tree.
A new patch site goes in `verify.CODE_SITES` (and `CODE_SHA1`). Every English build exports `width_en/text.tsv` beside
its tree (one character per drawn cell, number templates included) and fails on a line wider than any box it is mapped
to. `boxes.py` shot checks need `work/width/` from `tools/marker_check.py`. Verified in PCSX-Redux: boot, opening
movie, title, New Game, 47/47 warps, one in-game save.

| What | Where | Note |
|---|---|---|
| MESS blocks, block 98, title fallback | pools rebuilt per block; block 12 copied 69 times | unreachable Japanese becomes `[id]` |
| EXE strings | repacked into the space of the Japanese ones plus 48 bytes after the name-entry code | `x99824`, `x9abec` are written by code and stay in place |
| Number templates | `insert.TEMPLATES`, halfwords, 12 px a cell | digit cells must stay where the game writes |
| Condensed labels | page 2 cells past the 6 px letters (TIM 738) | 127 of 128 used: a new long label needs more cells |
| Small-font strips | kana cells 38-69 of TIM 975 | |
| Database headings | page 0 hiragana cells of TIM 736 | |
| Ability label rectangles | `0x8009D488`, `0x80010D44` | from `gfx/abilities.tsv` |
| Plan summary columns | `0x80011A58` (names, 36 px apart), `0x80011A74` (media, 40 px) | the original 32 px leaves no gap between names |
| Save title | copy code at `0x80019504`, `0x8006429C` patched | the original copies 21 bytes; 44 now |
| Change Pilot UI | `0x8004E458..0x8004E520` (license box) and `0x8004E760..0x8004E7DC` (8×8 stat numbers via `0x8005F240`) | stacks Required/License/Can board vertically; aligns 8×8 stats beside `KNOWLEDGE..ATHLETICS` |
| Movie subtitles, credits | painted into `MOVIE.STR` (`tools/film.py`, [graphics.md](graphics.md) section 2) | each frame keeps its size |
| Movie glosses, logo card | `tools/movie_hook.asm`; code and rectangles in EARTH slot 39, read to `0x80100000` | must end below `0x80110000` (event script) |

- The GPU reports "ready for a command" only between commands: wait once per rectangle, not once per word.
- `0x80100000..0x801087FF` is the battle's map, not free RAM. Captions may share it because every movie of the battle
  flow plays before the map is loaded again ([memory.md](memory.md)); never leave anything there for longer.
  `tools/freeram.py` fills the range with a pattern on the original disc and reports any other change.
