# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [containers.md](containers.md) | Disc layout, `.MPD` containers, `mpd_read`, `MOVIE.STR`, `DUMMY.STR`, `EARTH.XA`, zero compression | verified |
| [text.md](text.md) | All 4 text engines (`mess_update`, `draw_static_str`, `draw_small_str`, credits `CEL`/`BGD`), 16-bit glyph encoding, control codes `0xFFD0..0xFFFF`, all text ranges & pointer tables | verified |
| [extraction.md](extraction.md) | Script format, round trips, alternate fonts and the repeated prologue | byte coverage verified, glyph readings provisional |
| [font.md](font.md) | Original 12×16 main font, 8×8 small font and 16×16 credits font | verified, English spike supersedes preliminary plan |
| [markers.md](markers.md) | English rendering, insertion constraints, measurement routes and coverage | marker disc tested in PCSX-Redux |
| [memory.md](memory.md) | PS-X EXE sections, full 2 MB RAM map, free-space candidates (`0x80100000` etc.), Phase 2 debug hook addresses | verified (free RAM candidates are guess until `watch.lua`) |
| [insertion.md](insertion.md) | Where the English build writes: strings, lettering, save title, movie caption hook | verified by `tools/phase7_check.py` and boot |
| [graphics.md](graphics.md) | Full static graphics-text survey across all 1,692 `EARTH.MPD` TIMs, `DATA.MPD` credits, and 7 `MOVIE.STR` streams | verified |
