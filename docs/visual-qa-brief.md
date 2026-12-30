# Visual-QA reviewer brief - Yuugen Gaisha Chikyuu Boueitai (Earth Defenders Corp., PS1)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything.

## Inputs
- Sheets from the English build. Where the original disc has the same screen, it is beside the English one (EN | JP).
- `text/`: dialogue boxes, 30 pages a sheet. Another check has already compared every pixel of them with the script.
  A debug viewer draws every message in the plain dialogue box, also those the game shows in another window: vehicle
  notes, lists of places or answers (up to seven rows), location captions (`~ Break Room ~`), schedule and concert
  cards, headings, mail. For those, where the text sits, crosses the lower frame or meets the note icon says nothing:
  their real windows are in `scenes/`. Judge their wording and letters only. Rows that run three places together
  ("Harbor Beach Flower Park") are leftovers no script opens.
- `scenes/`: whole screens. Names starting `st_` show the strings of a table one after another in the place the game
  draws them, six frames a sheet, so odd combinations (a subject under another sender) are meant.
- `scenes/days_`: activity days, reached by a shortcut.
- `scenes/film_`: the movies, six frames a sheet in order. Song lyrics, credits and signs are captions over the film.
- `stress/`: every menu opened from a made-up save: `max_` (longest name, WWWWW, and top numbers), `min_` (a one-letter
  name, one idol, no money) and `old_` (a save from the original game).
- `pictures/`: the best frame found for each redrawn picture, beside the original picture itself (not a screenshot).

## Judge
An `issue` is any of:
- Japanese still visible, in text or in a picture;
- text overflowing a box, crossing a frame line, running off screen, or overlapping other text;
- text off-centre where the original centres it: an option in its selection box, a label, a button;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters, remains of the Japanese beside or under
  the English;
- broken line breaks: a word split over two lines, a page that breaks a sentence before a lone word or two;
- an empty box where text belongs, when the original has text there;
- a spelling mistake, or a name that differs from the glossary.

Give the exact place and quote the text. A defect that repeats across sheets is an `issue` on every sheet it shows on.
Don't report wording you would merely phrase differently, and don't call a thing wrong when the original has it too.

Standing non-bugs, `ok`:
- text still typing out, a box or menu mid-fade or mid-slide, a cursor mid-blink, a scene still loading after a warp;
- anything the original's side shows as well (overlaps, empty slots, NO DATA, blank stat rows);
- in `stress/old_`, the player's own name in Japanese kana: the old save holds it, and nothing else may be Japanese;
- a film frame between captions, or mid-fade; art or a caption the film shows only in part because a shot is changing;
- the player is called Tom; numbers are zero or odd because the tour jumps straight into scenes;
- `00M` and `0K` after a number are one tile each: "1 00M 2345 0K" reads 100M 23,450K yen. A lone `/` or `:` between
  empty cells waits for digits the game fills in;
- a last line of one word: the wrapper already avoids short ones where the line count allows;
- narrow, condensed lettering for long labels in small slots (for example "High-Speed Piercing Shell", "Counterterrorism");
- one message drawn across another window in the title, Extras or `days_` scenes when the original's side has the same;
- a dialogue page that ends with a comma or a dash and goes on in the next page of the same speaker;
- in `st_` sheets: a label beside a value it does not belong to, repeated frames, `- - -` rows;
- in `pictures/`: the English side is a screenshot, so it can be cropped, dimmed, faded, scaled or partly covered by the
  game's own windows. Judge only the lettering that shows. If none of the picture shows, say `issue` "picture not visible".
- art that was already English in the original (GAME OVER, LOG.OS, LIVE HOUSE and so on);
- newspaper body columns: the original prints meaningless filler kana there as a texture. Headlines, captions, mastheads
  and adverts must be English;
- `scenes/film_`: Japanese lettering filmed on signs, vehicles and robots. It moves with the camera, so a caption
  translates it instead ("SAFETY FIRST"). A sign with readable Japanese and no caption near it is an `issue`.

## Verdicts
One line per sheet: `id<TAB>ok|issue<TAB>what and where`.
