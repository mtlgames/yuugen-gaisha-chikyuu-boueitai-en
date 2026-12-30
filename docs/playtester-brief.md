# Playtester brief - Yuugen Gaisha Chikyuu Boueitai (Earth Defenders Corp., PS1)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (`build/yuugen-gaisha-chikyuu-boueitai_en.cue`), BIOS (`tools/bios/scph5500.bin`), a session dir of your own,
  and a goal. Always set `EMU_SLOTS=12` in the shell environment so PCSX-Redux doesn't wait behind other projects.
- Optional: `--sav` (a stage save; preferred, it survives rebuilds) or `--state` to start near the scene.
- Turn budget (default 60–80 calls). Stop at the goal or the budget, whichever comes first.
- `glossary.md` for official names and terms.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
$env:EMU_SLOTS="12"; python -X utf8 tools/skill.py play.py SESSION --rom build/yuugen-gaisha-chikyuu-boueitai_en.cue --bios tools/bios/scph5500.bin --state work/states/<scene>.sstate --wait 30
$env:EMU_SLOTS="12"; python -X utf8 tools/skill.py play.py SESSION circle --wait 60
$env:EMU_SLOTS="12"; python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 150 --every 60
$env:EMU_SLOTS="12"; python -X utf8 tools/skill.py play.py SESSION --back 2
```
Each call prints one PNG path (upscaled x2). Read that PNG, then decide the next press. Never read a PNG in the same
batch of tool calls as the command that makes it.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`.
- Long dialogue and cutscenes: batch `circle` presses with `--gap 150` and `--every 60` so no page goes unread.
- `--back` then a replay reuses step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `triangle`, `start`, then `--back`.

## Watch for (each shot)
- Japanese left on screen (except the artist's red seal on the title screen, tiny meaningless filler kana in newspaper
  body columns, and filmed signs in FMVs that have an English caption);
- garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word, a page ending mid-sentence,
  an empty box where text belongs;
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question;
- freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Yuugen Gaisha Chikyuu Boueitai)
- **Controls (Japanese PS1 layout):** `circle` confirms / advances dialogue, `cross` cancels / backs out, `start` skips
  movies or opens/advances title, `triangle` ends selection / opens battle menu / confirms formation or schedule week,
  `square` resets schedule or exits without a plan, `l1`/`r1` switch tabs/files/menus, `r2` switches save slots or
  vibration.
- **Title screen:** `start` skips the opening movie and brings up the menu (`New Game`, `Continue`, `Resume Mission`,
  `Extras` when unlocked).
- **Name entry:** `circle` types letter, `cross` deletes, `l1`/`r1` switch tabs (`UPPER`, `LOWER`, `NUMBERS`), select
  `END` to confirm.
- **LOG.OS Desktop:** 4 hexagonal icons — Mail, System (Save/Load & Config), Schedule (set idol week, `triangle` starts
  the week), Database (Status / Profile / Abilities / Vehicles).
- **Tactical battle:**
  - Before deployment: Formation screen (`circle` picks squad/vehicle/pilot/equipment, `triangle` finishes formation and
    starts the mission; `start`/`circle` advances briefing dialogue).
  - On the map: `up`/`down`/`left`/`right` moves cursor, `circle` selects a friendly unit or confirms destination/target,
    `cross` cancels, `triangle` opens the map/turn menu (End Turn, Mission Info, Save/SAFE, etc.).
  - After selecting a unit: Action menu (`Move`, `Equipment`, `Rescue`, `Objective`, `Wait`). Move a unit next to a
    victim/target or use Equipment, then select `Wait` or end the turn.
- **Money display:** `00M` and `0K¥` are single tiles (e.g. `5 00M 2500 0K¥` = 525 million yen). This is intentional.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.sstate`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how to end a turn), for the next playtester.
