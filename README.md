# Yuugen Gaisha Chikyuu Boueitai English translation

Unofficial English fan translation of **Yuugen Gaisha Chikyuu Boueitai** (有限会社地球防衛隊; PlayStation, Media Rings,
1999): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| <Dialogue / story> | <Translated> |
| <Menus, items, skills, system messages> | <Translated> |
| <Title screen, logos, graphics with text> | <Translated / Left in Japanese> |
| <Name entry> | <Translated / Japanese kana only> |
| <Songs, voiced lines, credits roll> | <Left in Japanese> |

Known issues: <none known / see [Issues](../../issues)>.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

The current build reproduces the Japanese disc. It requires Python 3.12+, your own dump and
[mkpsxiso 2.30 for Windows](https://github.com/Lameguy64/mkpsxiso/releases/tag/v2.30).
Extract the win64 archive under `tools/mkpsxiso/` so both executables are in
`tools/mkpsxiso/mkpsxiso-2.30-win64/`. Install pytest to run the tests.
Each build refreshes `work/disc/tree/` from the dump, so keep edits outside that folder.

```sh
git clone https://github.com/mtlgames/yuugen-gaisha-chikyuu-boueitai-en
cd yuugen-gaisha-chikyuu-boueitai-en
# copy your dump to: rom/Yuugen Gaisha Chikyuu Boueitai (Japan).bin
#   (481,150,992 bytes, SHA-1 753921a92d84f93a1a3b6b6397a7813f65e15c0a; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/yuugen-gaisha-chikyuu-boueitai_en.bin + .cue
python -X utf8 tools/check.py                          # tests including disc round trip
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to its publisher and is included only so
the translation can be checked against it. Yuugen Gaisha Chikyuu Boueitai is (c) 1999 Media Rings Corporation and
Japan Art Media Co., Ltd.; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
