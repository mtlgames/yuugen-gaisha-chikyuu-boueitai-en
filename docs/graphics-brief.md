# Graphics brief - Yuugen Gaisha Chikyuu Boueitai (PlayStation)

You redraw Japanese text drawn as graphics in English for a fan patch, as rows of a table that `tools/gfx.py` turns into
pictures. Work only on the groups named in your dispatch, one at a time, each finished before the next.
Do all the work yourself; do not dispatch subagents. Read text files over 4 KB in parts (offset/limit).

## Read first
1. `work/gfx/<group>.txt` - your pictures: slots, sizes, what they say.
2. The pilots `gfx/basemap.tsv` and `gfx/cards.tsv`, `gfx/styles.txt`, and `python -X utf8 tools/gfx.py --help`.
3. `glossary.md` (names and terms exactly) and `docs/synopsis.md` for context.

## The table: `gfx/<group>.tsv`, six tab-separated columns, rows applied in order
`image  rect  fill  text  style  align`
- **image**: a slot number, or `929+930` for a 320-wide screen stored as two pictures side by side. `978:3` picks palette
  row 3 of a 4-bit atlas (`gfx.py show 978 --pal 3` tries palettes): use the palette whose colours look right for that label.
- **rect**: `x,y,w,h`. The fill covers it and the text must fit inside it. Make it cover every pixel of the Japanese.
- **fill**: `none`; `clear` (transparent; atlases with a see-through ground); `#rrggbb`; `row:X` each row takes the colour of
  column X (vertical gradients); `col:Y`; `h` / `v` blend between the pixels just outside the rect; `copy:X,Y` a same-sized clean
  patch; `ink:#rrggbb,#rrggbb:TOLERANCE:GROW` removes only pixels near these lettering colours and inpaints them
  (art or photos behind the text; tolerance is the summed RGB distance, 60-400; grow 1-3).
- **text**: ` / ` between lines, `-` for fill only. **align**: `l`, `c`, `r`.
- **style**: a name from `gfx/styles.txt` (shared file: don't edit) or from your own `gfx/<group>.styles.txt`, same format:
  `name font size ink outline(or -) [edge=px] [aa=0] [ink2=#bottom] [pitch=px] [v=t] [solid=1] [rot=1|3]`.
  Fonts: LiberationSansNarrow-Bold, LiberationSans-Bold, LiberationSans-Regular, LiberationSerif-Bold (`.ttf`). `solid=1` for
  sprites on a transparent ground (no blended edges). `rot=1` / `rot=3` for vertical labels. Text wider than its rect is
  squeezed to at most 70%, then the tool stops with an error.

## You may write only
`gfx/<group>.tsv`, `gfx/<group>.styles.txt`, and scratch files under `work/gfx/<group>/`. Don't edit `tools/`, the build,
`glossary.md` or another group's files; don't run the build or an emulator, and don't commit. If you need a change to
shared code, describe it in your report.

## Style
- One style per label class, matching the original's colour, weight, outline or glow, and position.
- Full words, no abbreviations. Condense (narrow font, smaller size) first. If it still doesn't fit, use a shorter synonym.
- At 12 px and below prefer LiberationSans-Bold or LiberationSansNarrow-Bold and look at the result zoomed.
- Buttons: ○ × △ □ must stay the original drawn symbols: leave them out of your rect and write only the words after them.
- Money units: 億 becomes `M`, 万円 becomes `K yen` (the game's numbers are changed to match). `+8万` is `+80K`, `+600万` is `+6M`.
- Numbers are drawn by the game into the gaps: keep those gaps empty and the units at the same place.

## Check every picture
`python -X utf8 tools/gfx.py draw <group>` writes `gfx/out/<group>/<image>.png` and `.jp.png`. Compare them with
`python -X utf8 "$(python tools/skill.py)/scripts/sheet.py" EN.png --compare JP.png --zoom 3 --out work/gfx/<group>/x.png`
and look at it: every letter readable, nothing left of the Japanese, no box edge damaged, no smear. Fix and redraw until it is
clean. Read images one or two at a time, or as a sheet of several small ones.

## Report (your final message)
Per group: pictures done, pictures not done and why, new terms (`JP<TAB>EN`), shared-code changes you need.
