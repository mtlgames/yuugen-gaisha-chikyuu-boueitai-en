# Yuugen Gaisha Chikyuu Boueitai (PS1) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`        -> build/yuugen-gaisha-chikyuu-boueitai_en.bin + .cue (checks the dump against `rom.sha1` first)
- Markers:  `python -X utf8 tools/marker_check.py` -> separate _en_marker.bin + .cue, width shots in work/width/ (docs/re/markers.md)
- Check:    `python -X utf8 tools/check.py`  (tests; the pre-commit hook runs this; new clone: `git config core.hooksPath tools/hooks`)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/yuugen-gaisha-chikyuu-boueitai_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- States:   `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom build/yuugen-gaisha-chikyuu-boueitai_en.cue --warp tools/debug/warp.lua --out work/states --debugger --jobs 4 --sav-cases "work/saves/test_*.mcd" --sav-route "1500 -;10 start;500 -;10 start;120 -;8 down;30 -;10 circle;450 -;10 circle;200 -;10 circle;200 -;10 circle;400 -" --sav-flag 800BA30A=01`
- Release:  `python -X utf8 tools/release.py --version X.Y` (build, checks, QA gates, xdelta3 patch + verify + audit + zip; never publish without the user)

## Paths
- Original disc: `rom/Yuugen Gaisha Chikyuu Boueitai (Japan).bin` + `.cue` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). One data track.
- Emulator: PCSX-Redux QA fork in `tools/pcsx/` (gitignored; version and URL in its `SOURCE.txt`; pinned `qa-3`), BIOS `tools/bios/scph5500.bin`, disc tool `tools/mkpsxiso/` (v2.30). Restore: `fetch_emu.py pcsx --version qa-3`, `fetch_emu.py mkpsxiso --version v2.30`, `fetch_emu.py armips --version v0.11.0` (movie hook, `tools/armips/`), `fetch_emu.py psx-bios`.
- Unpacked disc: `work/disc/tree/`, layout `work/disc/layout.xml` (scratch, from `dumpsxiso`). Savestates: `work/states/`. Debug tools: `tools/debug/` (`warp.lua`, `scenes.tsv`, `save.py`, `save_layout.md`, `viewer.lua`).
- Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: use the plugin's `translate-retro-game:<type>` agents (Codex: `.codex/agents/`, opencode: `.opencode/agents/`), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Reproduce in the emulator, fix, commit with `Fixes #N`, update `docs/status.md`.
- Circle confirms, cross cancels (Japanese layout): `--mash-key circle`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
