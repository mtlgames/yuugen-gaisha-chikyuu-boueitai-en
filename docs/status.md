# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon: not started. Phase 0 (setup) passed 2026-12-30. `tools/build.py` still copies the dump unchanged.
- **Done:** repo wired (hook, guard, `rom.sha1`), PCSX-Redux qa-3 + scph5500 BIOS + mkpsxiso 2.30 in `tools/`, emulator self-check ok (boots, input, Lua), boot route `tools/routes/boot.txt` reaches the opening narration.
- **Seen so far (screenshots only, nothing traced):**
  - Disc: one track, `SLPS_020.24` (698,368 bytes) plus `ATARI DATA DEFTIM EARTH EVENT MAPDT MCELBGD MESS SEQ VAB` `.MPD`, `EARTH.XA`, `MOVIE.STR`, `DUMMY.STR`. Guess from the names: text in `MESS.MPD` / `EVENT.MPD`.
  - Title menu: はじめから / つづきから / ミッション選択 (the last one may be a built-in mission select: look at it first for the phase 2 debug tool).
  - Opening movie has burned-in Japanese credits and song lyrics (`MOVIE.STR` likely): graphics-text survey rows, and a subtitle job.
  - The movie's own credit reads "EARTH DEFENDERS CORP.": candidate for the official English company name and title.
- **Next:** phase 1: search for earlier patches, identify the `.MPD` container, text encoding, font, pointers and control codes; write `docs/re/`; survey graphics text. `work/disc/tree/` holds the unpacked disc.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
