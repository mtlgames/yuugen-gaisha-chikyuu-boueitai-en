# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` GLYPHS | Hand-drawn for this project, phase 5 | MIT, see LICENSE | yes | Dialogue, keyboard and static labels | Five columns in a six-pixel advance. Stems extended vertically to ten scanlines in 12×16 cells. |

The 8×8 renderer uses the original game's uppercase and digits in place. The marker patch adds no external font files.
