# Translation tooling notes

- `references/platform-ps1.md` — EVENT.MPD opcode 44 swaps font pages using TIM indices absent from the EXE. Check event data before declaring alternate sheets unused.
- `references/pipeline.md` — Walking MESS pools independently of their pointer tables recovered 23 complete unreferenced messages. Preserve them until reachability is known.
- `references/platform-ps1.md` — Trace direct stores to text as well as pointers. The schedule writes twelve halfwords to the date template before opening the window.
- `references/platform-ps1.md` — Static labels can double as numeric sprite arrays. Reducing their glyph count may send later digit writes outside the allocation. Preserve count, page and pitch for the numeric cells.
- `references/emulator-qa.md` — A raw event jump can request a slot beyond its message bank. Check the table length before using a jump to prove reachability.
- `references/platform-ps1.md` — Take a movie's frame rate from the disc, not from a guess of 15: seconds of XA audio, sectors / 150 and the frame number in the sector header must agree (this game: 12). ffmpeg's psxstr demuxer with `-fps_mode passthrough` writes one PNG per header frame.
