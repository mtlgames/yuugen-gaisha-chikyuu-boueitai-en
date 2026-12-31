# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 come from the owner's standing answers in the unattended run's prompt, except where a row says otherwise.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-30 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-30 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-30 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-30 | Abbreviations | engine work first (default), abbreviate | Skill default, not ruled by the owner: full names and terms, engine work first. |
| D5 | 2026-12-30 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-30 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. |
| D7 | 2026-12-30 | Review agent for independent reviews | claude, codex, opencode, antigravity | `codex` through the skill's `review_agent.py` (the harness's setting; it wins over this file). |
| D8 | 2026-12-30 | Publishing | release on GitHub, stop before | Commit and push to main; never run `gh release create` or change the repo's visibility. The run ends at a built, verified release zip. |
| D9 | 2026-12-31 | Newspaper body columns | redraw, keep | Agent's default, not ruled by the owner: kept. They are filler kana with no meaning (ひこんだにかなぬ...). Headlines, captions, mastheads and adverts are English; the smudged small print in the mastheads is taken out. |
| D10 | 2026-12-31 | Japanese filmed on signs, vehicles and robots in the movies | repaint each frame, caption, keep | Agent's default, not ruled by the owner: captioned in English, the film itself stays. Subtitles, credits and the two text panels of the recruitment poster: replaced by D11. |
| D11 | 2026-12-31 | Subtitles of the movies | dark panels drawn over the film at runtime; edit the film | Ruled by the user ("i don't like the black background the text, edit the video to have the sub looks more naturally"): the burned-in Japanese is taken out of the frames and outlined English painted in its place (`tools/film.py`). Signs keep their outlined glosses (D10). `MAX_CARRY_MB` stays 16. |
| D12 | 2026-12-31 | Publishing v1.0 | publish, wait | Ruled by the user ("prepapre release as v1.0, publish then clean up"): v1.0 with the new movies goes out as a GitHub release, replacing the unpublished v1.0 zip. Replaces D8 for this release; the repo's visibility wasn't mentioned and stays as it is until the user says so (D13). |
| D13 | 2026-12-31 | Repo visibility | public, private | Ruled by the user ("ok" to making it public): the repo is public, so anyone can download v1.0. |