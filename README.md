# Yuugen Gaisha Chikyuu Boueitai English translation

Unofficial English fan translation of **Yuugen Gaisha Chikyuu Boueitai** (有限会社地球防衛隊; *Earth Defenders Corp.*,
PlayStation, Media Rings / Japan Art Media, 1999): the source text, redrawn graphics, and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow the README inside the zip. This
repository holds no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a
PlayStation memory card (`.mcd`) or screenshot helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story (14,017 lines across all 15 episodes, 21 missions, dates, and endings) | Translated |
| Menus, LOG.OS apps, mail, database, equipment, battle UI, and system messages | Translated |
| Title screen, logos, UI art, opening scroll, chapter cards, newspapers, blueprints, CD covers, battle signs | Translated |
| Name entry | Translated (`UPPER`, `LOWER`, `NUMBERS` English keyboard) |
| Full-motion videos (opening, commercial, launch sequences) | English subtitles and credits in place of the Japanese ones (original audio kept) |
| Ending credits roll | Translated |
| Voiced battle/cutscene lines and vocal songs | Japanese audio (opening theme song subtitled in English) |

### Known issues and notes
- **Cold boot required:** always cold-boot the patched disc. Do not load emulator savestates created on the Japanese
  disc. Existing Japanese memory card saves (`BISLPS-02024`) load normally, though a player name already saved on the
  Japanese disc stays in Japanese kana.
- **Tested emulator:** PCSX-Redux (`qa-3`) with a Japanese PlayStation BIOS (`SCPH-5500`).
- **Kept Japanese elements:** the calligrapher's red seal beside the title logo is kept as part of the artwork; tiny
  newspaper body columns keep the original game's meaningless filler kana texture (all headlines, captions, mastheads,
  and adverts are English); Japanese signs filmed inside the FMVs remain on the video frames and are translated via
  timed English captions (the 2.7-second recruitment poster in the commercial has condensed text).
- Three small unreadable Japanese graphics (Kumiko's CD cover logo, one newspaper advert, and a web-page director name)
  use best-effort English text.

## Base disc

Patch the single-track `.bin` image of the Japanese retail release (`SLPS-02024`, Redump) with `xdelta3` or
[Delta Patcher](https://github.com/marco-calautti/DeltaPatcher), and keep your own `.cue` sheet pointing to the patched
`.bin`:

- **File:** `Yuugen Gaisha Chikyuu Boueitai (Japan).bin` (1 data track)
- **Size:** 481,150,992 bytes
- **CRC32:** `C2A268B8`
- **MD5:** `7a98c2edc1e4c7eae266bd5b71bd90a8`
- **SHA-1:** `753921a92d84f93a1a3b6b6397a7813f65e15c0a`

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Graphics redraw tables, credits roll, and FMV caption definitions. |
| `fonts/` | Redistributable font files and licences (`docs/fonts.md`). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, graphics, movies, lint, QA, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `docs/screenshots/` | In-game screenshots of the English build. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

Requires Python 3.12+ (with `pillow`, `numpy`, `opencv-python`, and `pytest`), your own dump,
[mkpsxiso 2.30](https://github.com/Lameguy64/mkpsxiso/releases/tag/v2.30) under `tools/mkpsxiso/`,
[armips v0.11.0](https://github.com/Kingcom/armips/releases/tag/v0.11.0) under `tools/armips/`, and `xdelta3` (for
building the release patch).

```sh
git clone https://github.com/mtlgames/yuugen-gaisha-chikyuu-boueitai-en
cd yuugen-gaisha-chikyuu-boueitai-en
# copy your dump to: rom/Yuugen Gaisha Chikyuu Boueitai (Japan).bin
#   (481,150,992 bytes, SHA-1 753921a92d84f93a1a3b6b6397a7813f65e15c0a; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/yuugen-gaisha-chikyuu-boueitai_en.bin + .cue
python -X utf8 tools/check.py                          # tests, built-file verification, and text lint
python -X utf8 tools/release.py --version 1.0          # full release gate, xdelta3 patch, and zip
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Credits and licence

Tools and English translation: MIT (see [LICENSE](LICENSE)). Fonts used for redrawn graphics and credits are licensed
under SIL OFL 1.1 and GPLv2 with font exception (see [docs/fonts.md](docs/fonts.md)). The original Japanese text in
`script/` belongs to its publisher and is included only so the translation can be checked against it. Yuugen Gaisha
Chikyuu Boueitai is (c) 1999 Media Rings Corporation and Japan Art Media Co., Ltd.; this project is not affiliated with
them.

This is an unofficial fan translation. Do not share pre-patched ROMs or disc images.

The translation, reverse engineering, and QA tooling were made with extensive AI assistance (Claude by Anthropic, Codex
by OpenAI, and Gemini by Google). Corrections and bug reports are very welcome.
