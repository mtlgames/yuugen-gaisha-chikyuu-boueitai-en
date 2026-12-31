Yuugen Gaisha Chikyuu Boueitai (Earth Defenders Corp.) - English Translation v{VERSION}
========================================================================================

Unofficial English fan translation for PlayStation (SLPS-02024, Media Rings / Japan Art Media, 1999).
Source and issue tracker: https://github.com/mtlgames/yuugen-gaisha-chikyuu-boueitai-en

No game data or pre-patched disc image is included. Apply the .xdelta patch to your own dump of the
Japanese disc.

How to apply
------------
1. Verify your Japanese dump matches the base disc hashes below (single-track .bin, Redump).
2. Patch the .bin file with Delta Patcher (https://github.com/marco-calautti/DeltaPatcher) or xdelta3:
     xdelta3 -d -s "Yuugen Gaisha Chikyuu Boueitai (Japan).bin" "Yuugen_Gaisha_Chikyuu_Boueitai_EN_v{VERSION}.xdelta" "Yuugen Gaisha Chikyuu Boueitai (English).bin"
3. Keep your original .cue file (update its FILE line to match the patched .bin filename if renamed).
4. Cold-boot the patched disc. Do not load savestates made on the Japanese disc.

Checksums
---------
Base disc (.bin, SLPS-02024, Redump):
  {BASE}
  MD5 7a98c2edc1e4c7eae266bd5b71bd90a8

Patched disc (.bin):
  {PATCHED}

Translation status
------------------
- Dialogue and story (14,017 lines across all 15 episodes, 21 missions, dates, endings): Translated
- Menus, LOG.OS apps, mail, database, equipment, battle UI, system messages: Translated
- Title screen, logos, UI art, opening scroll, chapter cards, newspapers, blueprints, CD covers, signs: Translated
- Name entry: Translated (UPPER / LOWER / NUMBERS English keyboard)
- Full-motion videos: English subtitles and credits in place of the Japanese ones (original audio kept)
- Ending credits roll: Translated
- Voiced lines and songs: Original Japanese audio (opening theme song subtitled in English)

Emulator and compatibility notes
--------------------------------
- Tested in PCSX-Redux (qa-3) with a Japanese PlayStation BIOS (SCPH-5500).
- Always cold-boot the patched disc; savestates from the Japanese disc are not compatible.
- Existing Japanese memory card saves (BISLPS-02024) load normally; a player name saved on the
  Japanese disc remains in Japanese kana.

Known issues
------------
- Tiny newspaper body columns keep the original game's meaningless filler kana texture (headlines,
  captions, mastheads, and adverts are English).
- Japanese signs filmed inside FMVs stay on the video frames and are translated with timed English
  captions (the 2.7-second recruitment poster in the commercial has condensed text).
- The calligrapher's red seal beside the title logo is kept as part of the original artwork.
- Three unreadable small Japanese graphics (Kumiko's CD cover logo, one newspaper advert, and a web
  page director name) use best-effort English text.

Credits and licence
-------------------
Tools and English translation: MIT. Graphics/credits fonts: Liberation Fonts (OFL 1.1),
Liberation Sans Narrow (GPLv2 with font exception), East Sea Dokdo (OFL 1.1).
Yuugen Gaisha Chikyuu Boueitai is (c) 1999 Media Rings Corporation and Japan Art Media Co., Ltd.
This is an unofficial fan translation; do not share pre-patched ROMs or disc images.

Made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google).
Please report bugs or typos on GitHub.
