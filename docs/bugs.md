# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2026-12-31 playtest - yuugen-gaisha-chikyuu-boueitai_en.cue sha1 ec641603f70a
Evidence: `work/playtest/pt_opening-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 435065e659ed) step 0024-0034 - text - Name Entry (`UPPER` and `LOWER` tabs) - Fixed row stride at `0x8002D4F0` in `tools/latin.py` (`sll $v0, $a1, 4` -> `sll $v0, $a1, 3`, `row * 18` instead of `row * 34`); verified in Unicorn (`tests/test_engine.py`) and live in PCSX-Redux (`TomAx` with row-1 lowercase `x`).
- [x] (fixed in 435065e659ed) step 0015-0016 - text - Desk CG background (General Affairs Office, also seen at step 0038-0039) - Redrew `EARTH.MPD` `1504+1505` in `gfx/signs.tsv` (`月 日` -> `/`, `億 / 万円` -> `00M / 0K¥`), added to `docs/re/graphics.md` and `tools/tour.py`, approved in `docs/review/pictures.tsv`.
- [x] (fixed in 435065e659ed) step 0039 - text - General Affairs Office dialogue (Haruka) - Removed stray leading spaces after `/` in `script/m00.tsv` (`m00_0701`) and re-reviewed Chapter 01.
- [x] (fixed in 435065e659ed) step 0043 - text - Infirmary dialogue (Miki) - Removed stray leading space after `/` in `script/m00.tsv` (`m00_0033`) and re-reviewed Chapter 01.
- [x] (fixed in 435065e659ed) step 0048 - text - General Affairs Office dialogue (Jeena) - Removed stray leading spaces after `/` in `script/m00.tsv` (`m00_0706`) and re-reviewed Chapter 01.
- [x] (ruled: not a bug) step 0045 - wording - Infirmary dialogue (Dr. Moegi) - Faithful translation of `……こういう用件でなければ気軽に来てもらって構いません。話し相手くらいにはなりますよ。` (`m00_0042`: "...As long as it isn't for something like this, feel free to drop by anytime. I can at least be someone to talk to."); the preceding sentence explains the context.

## 2026-12-31 playtest - yuugen-gaisha-chikyuu-boueitai_en.cue sha1 ec641603f70a
Evidence: `work/playtest/pt_logos-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (ruled: original game behavior) step 0024-0025 - text - Database (Vehicles) - Verified identical on the Japanese disc (`観客動員数` / `回収利益` with the same overflowing ambulance graphic and no numbers).
- [x] (ruled: original game behavior) step 0040-0042 - text - Schedule (Activity Submenu) - Verified on the Japanese disc: the submenu's blue left border overlaps the leftmost pixel column of the first glyph (`発声練習`, `音感練習`, `演技練習`, `礼儀作法`) identically in the original game, because the sliding-window renderer sets text X directly on the frame edge.
- [x] (ruled: original game behavior) step 0016-0025 - wording - Database (Vehicles) - Verified identical on the Japanese disc (`ステータス` remains displayed on the Vehicles file).
- [x] (ruled: original game behavior) step 0028-0031 - wording - System (Save/Load) - Verified identical on the Japanese disc (empty slots display `NO`).

## 2026-12-31 playtest - yuugen-gaisha-chikyuu-boueitai_en.cue sha1 ec641603f70a
Evidence: `work/playtest/pt_midlate-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (ruled: synthetic warp state) step 0037-0050 - blocker - Mission 7 Squad Formation (`battle_formation_m07.sstate`) - Debug warp `battle_formation_m07` jumps directly to Mission 7 from a minimal New Game save with only 4 pilots recruited (Mission 7 requires 6). Real saves have full squads; `tools/tour.py` `field_m07` (via `deploy.lua`) verifies Mission 7's pre-battle captioned movie and battlefield deployment.
- [x] (fixed in 435065e659ed) step 0010-0046 - text - Change Pilot (`Board`) screen - Patched `0x8004E458..0x8004E520` in `tools/latin.py` to stack `Required:` (`y=13`), the license name (`x=214, y=24`), and `Can board.`/`Cannot board.` (`y=35`) cleanly inside the top-right box; verified live in PCSX-Redux and added `battle_board` to `tools/tour.py`.
- [x] (fixed in 435065e659ed) step 0010-0046 - text - Change Pilot (`Board`) screen - Patched `0x8004E760..0x8004E7DC` in `tools/latin.py` to call the game's 8×8 number drawer (`0x8005F240`) at `x=256, y=97/105/113/121` beside the four full stat names (`KNOWLEDGE / INTUITION / ANALYSIS / ATHLETICS`) in `atlas_963`; verified live in PCSX-Redux.
- [x] (ruled: original game behavior) step 0015-0016 - text - Mission 7 Briefing (`Formation -> Briefing`) - Briefing text (`m26_1999`) is a single auto-paged block in the original Japanese (`{page}...{end}` with 6-line auto-paging); no manual page break is supported by the briefing layout.
- [x] (fixed in 435065e659ed) step 0034-0051 - text - Vehicle Loadout screen (`PILOT` box, bottom left) - Changed pilot names in `gfx/atlas.tsv` (`965`/`966`) from `LiberationSansNarrow-Bold 12` to `LiberationSans-Bold 10` (`pilot`/`pilot_grey` in `gfx/atlas.styles.txt`); verified `Taka` renders cleanly with separated letters live in PCSX-Redux.
- [x] (ruled: original game behavior) step 0000 - wording - Squad Formation screen - Faithful translation of `○:兵装選択` (`Weapons`, matching `atlas_964` in the original game).
- [x] (fixed before the v1.0 release) text - location banners (`~ Conference Room ~` after a schedule week) - 61 place names were centred for the wide dialogue window and stood 24 px right of centre; every one is now centred for the narrow banner (`tools/layout.py`), and `m00_1999` is shortened to fit it. The visual QA had once passed it as "mid-transition".
