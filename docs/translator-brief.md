# Translator brief - Yuugen Gaisha Chikyuu Boueitai (PlayStation, 1999)

You translate part of the Japanese script of Earth Defenders Corp. into English for a fan patch: a near-future workplace
comedy, dating sim and rescue-mission game. The player {NAME} is the male chief of an Idol Squad whose girls sing and
pilot rescue robots.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents and do not machine-generate text with scripts.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and example pairs. Match these voices.
2. `docs/synopsis.md` - who is who, reveals to protect, what each script bank is.
3. `build/terms_<batch>.txt` - binding glossary rows for this batch; the Style rules section of `glossary.md` (top 25 lines).

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. ` / ` = line break in the box, ` || ` = the player presses a button and the
next page appears. Rows run in script order: use neighbours for context. Parallel rows give the same moment to
different girls: same facts, each in her own voice.

| form | what it is | what you write |
|---|---|---|
| dlg | dialogue or narration | plain running text. The build adds the speaker's name, wraps the lines and pages the text. Put ` || ` where a pause or beat belongs (normally where the Japanese has it). Don't write ` / ` unless a line break matters |
| rows | choices, menus, cards | one English row per Japanese row, separated by ` / `, in the same order. Each row at most `limit` characters, 36 for a choice |
| caption | place name card | `~ Break Room ~` |
| fixed | mail (4 lines of 36), objectives (2 of 33), item notes (2 of 26), vehicle notes (4 of 36) | running text that fits that box after wrapping; ` / ` for a wanted break; no ` || ` |
| briefing | mission briefing | running text, ` || ` between paragraphs |

An empty speaker with ` / ` rows is usually a list of {NAME}'s replies (form `rows`). An empty speaker in form `dlg` is
narration, a thought, a voice, or the previous speaker going on: work it out from the neighbours.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc, not a script)
`id<TAB>English`, every input id once, same order, one line per row. ASCII only: straight quotes, `...`, `-`, plus the
symbols 💧 ♪ ♥ ○ × △ □ which the font has. Keep the 💧 ♪ ♥ marks of the Japanese.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line with `python -X utf8 tools/batches.py fit "text" --id <id>`.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Concise: aim for the same number of pages as the Japanese. A dialogue page holds 3 lines of 36 characters under the
  name, 4 lines on later pages; about 90 characters read well on one page.
- Keep the speaker audible (style reference). A line any speaker could have said is a mistake. Vary the openings:
  not every line starts with "Well," or "Hey,".
- Names and terms exactly as in the glossary. Never abbreviate to fit. If a line can't fit without losing meaning, keep
  the meaning and report `LONG: id`.
- Honorifics stay (-san, -kun, -chan, -senpai). {NAME}班長 -> Chief {NAME}. 班長 alone -> Chief.
- Copy every `{NAME}` and colour code (`{color3}left road{color0}` marks a key word: put it round the matching English
  words). No a/an right before {NAME}, no suffix glued on except an honorific ({NAME}-kun).
- Dialogue has no quotation marks around it: 「 only marks speech. Use "..." for quotes inside speech.
- ⁉ and ！？ -> `!?`, ・・・ and …… -> `...`. Mission radio lines are short and urgent.
- The Japanese column was read off a pixel font, so a kanji can be misread. Translate what the context needs. Known
  misreads: 岸 for 洋 (岸食 = 洋食), 滲 for 漁, 惨/唇 for 賞/盾 (惨状 = 賞状, 後ろ唇 = 後ろ盾), 麻洲 = 麻痺, 刃設 = 創設,
  1砂 = 1秒, 清き = 沸き, 歯り = 祟り, 捨物/捨設 = 建物/建設, 額う = 飼う, 狙る = 絞る, 審見 = 露見, 濃って = 浸って,
  震/駐 = 罠, 遂行 can be 尾行, 儘まない = 怯まない, お勧め = お咎め, 結那 = 結婚, 旦沢 = 旦那, 印 = 吉, 催定 = 推定, 阪抗 = 抵抗,
  大阪の = 大抵の, 岸画 = 洋画, 費やされる can be 癒される, 水着の泉 = 水着の跡, 漏涙 = 漏洩, 江闇 = 盲点, 旋風 = 潮風, 霊って = 曇って, 添う = 喰う, 畑け = 賭け, 鐘 = 瞳, 陰 = 役.
- Original typos and wrong speaker labels exist: translate the intended line.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
