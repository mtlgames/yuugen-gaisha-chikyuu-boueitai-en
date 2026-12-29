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
