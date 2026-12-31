# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` GLYPHS | Hand-drawn for this project, phase 5 | MIT, see LICENSE | yes | Dialogue, keyboard and static labels | Five columns in a six-pixel advance. Stems extended vertically to ten scanlines in 12×16 cells. |
| `fonts/LiberationSans-Bold.ttf`, `LiberationSans-Regular.ttf`, `LiberationSerif-Bold.ttf`, `LiberationMono-Bold.ttf` | github.com/liberationfonts/liberation-fonts, 2.1.5 | OFL 1.1, `fonts/Liberation-LICENSE.txt` | yes, as drawn pixels | Redrawn pictures (`tools/gfx.py`); Sans Bold: movie subtitles (`tools/movie.py`); Mono: the staff roll (`tools/credits.py`) | none |
| `fonts/LiberationSansNarrow-Bold.ttf` | github.com/liberationfonts/liberation-sans-narrow | GPLv2 with font exception, `fonts/LiberationSansNarrow-LICENSE.txt` | yes, as drawn pixels | Redrawn pictures, movie subtitles | none |
| `fonts/EastSeaDokdo-Regular.ttf` | github.com/google/fonts, ofl/eastseadokdo | OFL 1.1, `fonts/EastSeaDokdo-OFL.txt` | yes, as drawn pixels | Title logo | none |

The 8×8 renderer uses the original game's uppercase and digits in place. The marker patch adds no external font files.
