# Translation tooling notes

- `references/pipeline.md` — `boxes.py` counts cells by Unicode east-asian width: export game symbols as one ASCII placeholder per cell drawn, or a narrow glyph such as the droplet fails as two.
- `references/platform-ps1.md` — EVENT.MPD opcode 44 swaps font pages using TIM indices absent from the EXE. Check event data before declaring alternate sheets unused.
- `references/pipeline.md` — Walking MESS pools independently of their pointer tables recovered 23 complete unreferenced messages. Preserve them until reachability is known.
- `references/platform-ps1.md` — Trace direct stores to text as well as pointers. The schedule writes twelve halfwords to the date template before opening the window.
- `references/platform-ps1.md` — Static labels can double as numeric sprite arrays. Reducing their glyph count may send later digit writes outside the allocation. Preserve count, page and pitch for the numeric cells.
- `references/emulator-qa.md` — A raw event jump can request a slot beyond its message bank. Check the table length before using a jump to prove reachability.
- `references/platform-ps1.md` — Drawing over FMV by writing GP0 directly: GPUSTAT bit 26 clears after a command word until the whole command is in, so wait once per command (PCSX-Redux hangs otherwise).
- `references/platform-ps1.md` — A hook's RAM blob is read in whole sectors: size the read to the blob, a spare 33-sector TIM slot read whole ran into the event buffer and only showed as a black screen after New Game.
- `references/emulator-qa.md` — `emu.py` waits silently for one of 8 machine-wide slots; other projects' tours can hold them all. `EMU_SLOTS=N` raises the limit.
- `references/platform-ps1.md` — Take a movie's frame rate from the disc, not from a guess of 15: seconds of XA audio, sectors / 150 and the frame number in the sector header must agree (this game: 12). ffmpeg's psxstr demuxer with `-fps_mode passthrough` writes one PNG per header frame.
- `references/translation.md` — Run `qa_gate.py init` on `work/qa/story/manifest.tsv` *before* generating story review reports, not only during `--record`: otherwise `init` stamps the manifest `changed` time *after* the report's mtime, and `qa_gate.py verdict` (which preserves the report's mtime) fails `qa_gate.py check` with `NO VERDICT` even though the report reviewed the exact current chapter SHA-1.
