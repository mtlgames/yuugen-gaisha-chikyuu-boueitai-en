# Graphics-Text Survey

Complete static sweep of all 1,692 TIM slots in `EARTH.MPD` (1,528 unique + 164 duplicates; metadata in `work/recon/earth_meta.tsv`), `DEFTIM.MPD` (4 blank clear TIMs, no text), `MCELBGD.MPD` (tactical map terrain, no text), `DATA.MPD` credits `CEL`/`BGD`, and all 7 streams in `MOVIE.STR`.

Per decision `D5` (`docs/decisions.md`): translate all graphics text (titles, menus, banners, cards); the Japanese calligraphy title logo stays only if it has no official English version (note: `MOVIE.STR` stream 0 contains the official English title **"EARTH DEFENDERS CORP."**, while `slot 927/928` carries Akio Jissoji's calligraphy logo `有限会社 地球防衛隊` — flag for Phase 6 redraw design). Per `D3`, credits are translated to English.

## 1. UI, Menus, HUD, Narration, and Chapter Cards (`EARTH.MPD`, verified)

Phase 5 marker sweep confirmed the live title options use the artwork. The fallback string can be viewed separately. Labels that survive script replacement come from these places: the database headings (状態, 経歴, アビリティ) are 8×8 tile rows in the EXE (`script/exe.tsv` `x10c5c`, `x10c94`, `x10ccc`), the 18 ability names are painted in the menu palette of `975` (`gfx/abilities.tsv`, [table below](#ability-labels)), the weekday cells are in `978` and the mission HUD labels in `977` (`gfx/atlas.tsv`). Look at the filled ability screen once the assets are in the build.

All slots in `EARTH.MPD` live at fixed 33-sector (`0x10800`-byte) intervals (`sector = slot * 33`). 320×240 full screens are stored as consecutive `(256×240, 64×240)` TIM pairs; update **both** halves and **every duplicate slot** listed below.

| Category | `EARTH.MPD` Slots | Format | Text / Content | Duplicates / Notes |
|---|---|---|---|---|
| **Title screen & menu overlay** | `927–928` | 8bpp 256×240 + 64×240 | Calligraphy logo `有限会社 地球防衛隊`, copyright `℗地球防衛隊 ©1999 MEDIA RINGS...`, menu sprites (`PRESS START BUTTON`, `はじめから`, `つづきから`, `ミッション再開`, `おまけ`). | Verified live in `work/recon/title_probe/f002110.png` (slot 928 renders the actual title menu buttons; also translate `DATA.MPD` chunk 2). |
| **Opening narration scroll** | `404–407` | 4bpp 240×240 (×4) | Opening story scroll (`西暦２０１６年、千葉県第二東京…` through `本人さえ知らない。`). `404+406` = page 1 (left/right), `405+407` = page 2 (left/right). | Verified live in `work/qa/smoke/final.png`. |
| **LOG.OS UI backgrounds** | `929–930` | 8bpp 256×240 + 64×240 | `部隊編成` (Unit Formation screen BG) | — |
| | `931–932` | 8bpp 256×240 + 64×240 | `作戦終了 / MISSION COMPLETE / 作戦成功率 / 資金 / 収入 / 支出 / 計 / 億 / 万円` (Mission Results) | — |
| | `933–934` | 8bpp 256×240 + 64×240 | `Log SYSTEM` (`L1:セーブ・ロード画面へ X:戻る R1:サウンドの切換 R2:振動の切り替え`) | — |
| | `935–936` | 8bpp 256×240 + 64×240 | `これでいいかしら？ / 開始日 期間 内容 会場 広報 出場` (Activity confirmation) | — |
| | `937–938` | 8bpp 256×240 + 64×240 | `LOG OS... Application / 億 万円` (Desktop) | — |
| | `939–940` | 8bpp 256×240 + 64×240 | `LOGON NAME / NAME ENTRY / ○決定 X削除` (Name Entry BG) | — |
| | `941–942` | 8bpp 256×240 + 64×240 | `結果報告 / 知識 直感 分析力 運動力 発声 音感 演技力 魅力 人気 売り込み / 億 万円 / ○:終了` | — |
| | `945–946` | 8bpp 256×240 + 64×240 | `Logos MailExpress / 未読 / X:戻る` | — |
| | `947–948` | 8bpp 256×240 + 64×240 | `Log Schedule / △:週の開始 □:設定の初期化 / L1・R1:リストの切り替え X:戻る` | — |
| | `949–950` | 8bpp 256×240 + 64×240 | `R1:スキップ` (Briefing/video frame) | — |
| | `951–952` | 8bpp 256×240 + 64×240 | `アイドル候補の選択 / ○:選択 X:落選 △:選択終了 / 最初は3人のアイドル候補を選択してください` | — |
| | `953–954` | 8bpp 256×240 + 64×240 | `Log SYSTEM` Save/Load (`L1:設定画面へ X:戻る R1:セーブ・ロードの切り替え R2:スロットの切り替え / スロット`) | — |
| | `955–956`, `973–974` | 8bpp 256×240 + 64×240 | `Log Database / L1・R1:ファイル変更 X:戻る` (2 variants) | — |
| | `957–958` | 8bpp 256×240 + 64×240 | `経費残高 / アイドル活動プラン / ○:決定 △:選択終了 / 開始日 期間 内容 規模 会場 広報 出場 / プラン経費 / プランを設定せずに終了` | — |
| | `959–960` | 8bpp 256×240 + 64×240 | `経費残高 / 装備品開発 / ○:選択 X:解除 △:開発終了 / 開発費` | — |
| | `971–972` | 8bpp 256×240 + 64×240 | `ノルマ達成度 / アイドル評価 / 防衛隊評価` (bar labels `HARUKA..KUMIKO` already English) | — |
| | `985–986` | 8bpp 256×240 + 64×240 | `Log SYSTEM` Title Load (`X:戻る R2:スロットの切り替え / スロット`) | — |
| **LOG.OS icon/button atlases** | `978` | 4bpp 256×256 | `体力 気力 知識 発声 直感 音感 分析 演技力 運動 魅力`, `月火水木金土日`, `監督` (loaded at `0x80013D2C`, `0x80035EB0`) | English labels (`Mail/System/Schedule/Database/SAVE/LOAD`) already present |
| | `979` | 4bpp 256×256 | `監督中`, `開発`, `モノラル`, `ステレオ`, `振動`, `M オ ク レ`, `○:決定`, `○:選択・解除 X:抜ける`, `一 二 三 合` (loaded at `0x80013D90`, `0x80035F14`) | — |
| **Formation / Deployment UI** | `963–966` | 4bpp 256×256 (×4) | `装備変更`, `処分`, `派遣`, `装備品`, `部隊選択`, `兵装選択`, `戻る`, pilot name list (`ハルカ..ダイ`), `アイドル班`, `実働班`, `△ボタンで編成を終了します。` (loaded at `0x8004A1F4`) | — |
| **Tactical battle HUD atlas** | `977` | 4bpp 256×256 | `牽引中`, `移動中`, `行動力`, `機体名`, `搭乗者名`, `耐久`, `弾数`, status tags (loaded at `0x8004FFB0`) | — |
| **Extras (`おまけ`) menu** | `981` | 4bpp 256×256 | `サウンド`, `ムービー`, `歌`, `もどる` (loaded at `0x8004548C`) | — |
| **Training/activity result popups** | `712–735` | 8bpp 256×256 (24 slots) | Stat-change overlays: `ストレス down!`, `発声/音感/演技力/魅力/運動/直感/知識/分析力/人気/売り込み/活動規模 up!`, `資金 +8万..+600万` | `714 == 713` (duplicate: update both) |
| **Base location map cards** | `1338–1355`, `1372` | 8bpp 256×240 (19 slots) | `地球防衛隊基地全景` + 16 room banners (`～地球防衛隊 正面入口～`, `～休憩室～`, `～ミッションルーム～`, `～社長室～`, `～総務室～`, `～会議室～`, `～オペレーションルーム～`, `～電算室～`, `～整備ガレージ～`, `～ロボット格納庫～`, `～実働班控え室～`, `～ウェルズ社受け付け～`, `～地球防衛隊 廊下～`, `～地球防衛隊 屋上～`, `～医務室～`, `～地球防衛隊 菜園～`), plus `1372` with `現在地` tags | `1339 == 1338`, `1354 == 1347` (duplicates: update all) |
| **Chapter title cards (Ep 1–15)** | `1444–1458` | 4bpp 256×240 (15 slots) | `第1話 設立！アイドル班！！` .. `第15話 南海の孤島 最終決戦！` (320px wide cards wrapped with the right 64px strip placed in the lower band of the 256×240 TIM) | Verify exact UV split in Phase 5/6 |
| **Ep 1 title card (8bpp variant)** | `1405–1412` | 8bpp 256×240 + 64×240 | `第1話 設立！アイドル班！` over mecha background | 4 identical copies: `(1405,1406) == (1407,1408) == (1409,1410) == (1411,1412)` |
| **TV news broadcast animations** | `1424–1443`, `1459–1489` | 8bpp 160×120 (51 slots) | News chyron overlays (`高速道路の恐怖!! トラックを救った地球防衛隊!?`, `バスを救う!?`) + `CNV 新東京テレビ` logo | 51 animation frames sharing a small set of identical overlay rects — scriptable batch redraw |
| **Newspapers & TV news stills** | `1421–1422`, `1520–1575`, `1660–1665` | 8bpp 256×240 + 64×240 | Newspaper headlines (`あっぱれ地球防衛隊`, `大渋滞で住民孤立`, `topics space`, `全焼！大惨事`, `無念の万博会場大破！`, `地球防衛隊 大活躍!!`, `恐怖の10時間 都内沈黙`, `防衛隊アイドルを襲う!!`) + TV news stills (`ロボット盗ま...`, `深夜の...`, `CNV 新東京テレビ`) | 28 duplicate slots in `1520–1575` (`earth_meta.tsv` maps every duplicate to its `first_slot`) |
| **Schematics & `極秘` blueprints** | `1654–1657`, `1666–1691` | 8bpp 256×240 + 64×240 | `1654–1655`: `高圧放電車` vehicle display; `1656–1657`, `1666–1691`: blueprints stamped `極秘` (alongside existing English `TOP SECRET`) | — |
| **Idol CD album covers** | `540–546` | 8bpp 180×180 (7 slots) | Single covers (`初恋`, `心のアルバム`, `影法師`, `週に一度のシンデレラ`, etc.; some already English) | — |
| **Ending credits** | `987–990` + `DATA.MPD` ch 3–4 | 4bpp 256×256 (×4) + `CEL`/`BGD` | 16×16 credits glyph sheets + 20×225 scrolling staff roll tilemap | Translate via English glyphs in `987–990` + rebuilt `CEL`/`BGD` (`D3`) |
| **Fonts (text engine)** | `736–740` and `742–746` (12×16), `975` (8×8) | 4bpp 256×256 | Engine glyph sheets and event page swaps (`font.md`). Check other copies before reusing them. | Handled by Phase 5 font/VWF pipeline |

### Ability labels
Two EXE tables point at the 18 labels of `975`, in the same order: `0x8009D488` (4 bytes: u, v, 16-bit width) and `0x80010D44` (8 bytes: u, v, width, height 16, four zeros). The redraw moves every label, so insertion has to write the new rectangle to both tables.

| # | Japanese | Original u,v,w | Redraw u,v,w | English |
|---:|---|---|---|---|
| 0 | 運動 | 0,192,24 | 226,192,30 | Athletics |
| 1 | 射撃 | 24,192,24 | 222,224,29 | Shooting |
| 2 | 情報処理 | 48,192,48 | 69,208,54 | Data Processing |
| 3 | 自動二輪免許 | 96,192,72 | 140,224,42 | Bike License |
| 4 | 普通免許 | 168,192,48 | 123,208,53 | Regular License |
| 5 | 大型免許 | 48,240,48 | 50,224,47 | Large License |
| 6 | 歌唱 | 0,208,24 | 228,208,24 | Singing |
| 7 | 演技 | 108,208,24 | 68,240,21 | Acting |
| 8 | 礼儀作法 | 132,208,48 | 39,240,29 | Manners |
| 9 | 車両整備 | 180,208,48 | 157,192,69 | Vehicle Maintenance |
| 10 | 作業用重機免許 | 24,208,84 | 79,192,78 | Heavy Machine License |
| 11 | 対外交渉 | 0,224,48 | 0,240,39 | Negotiation |
| 12 | 機械工学 | 48,224,48 | 0,192,79 | Mechanical Engineering |
| 13 | 基礎医学 | 96,224,48 | 0,224,50 | Basic Medicine |
| 14 | 危険物処理 | 144,224,60 | 0,208,69 | Hazardous Materials |
| 15 | 毒物処理 | 204,224,48 | 176,208,52 | Toxic Materials |
| 16 | 格闘 | 0,240,24 | 182,224,40 | Martial Arts |
| 17 | 護身術 | 216,192,36 | 97,224,43 | Self-Defense |

The sheet also holds 経理 at 228,208. No entry of either table points at it; the redraw puts Singing there.

### Already English or Environmental / Unused (no translation needed unless noticed in QA)
- **Already English:** `548–549` and `1403–1404` (`GAME OVER`), `944` (`G.E.O`), `967–970` (`Arm 00..63`), `980` (portrait sheet `HARUKA/MIKI/YUKARI/AOI/KUMIKO/JEENA/MICHIRU/MOTOKO/NO DATA`).
- **Signs in backgrounds:** `408` (building roof nameplate), `550–553` and `1385` (hangar `安全第一`/`火気厳禁` plaques), and `1504–1505` (desk CG showing LOG.OS monitor with `月 日` and `億 / 万円`, found in Phase 9 playtest) are redrawn in `gfx/signs.tsv`; `244` (concert banner) already reads `WELL COME!!`.
- **Found by the phase 8 sweep of every slot not listed above:** `282` (canopy again), `518` (`課長` desk plate), `1112` and `1384` (`作業中`), `1373–1376`, `1387–1388` and `1396` (plates on the robots behind the chapter titles, and in `1375+1376` the bus, `千葉新都市交通`; its two white shoulder plates are blurred past reading and stay) are in `gfx/signs.tsv`. `gfx/battle.tsv` has `919` (the evacuation shouts of a battle: `0x80073FC0` loads effect sheet `911 + effect number`, so no code or script holds the slot itself; `0x8006F3A4` and `0x8006F8CC` start the two lines of a crew member, animations `0x50`–`0x67` of the table at `0x800A17B4`, each a sprite of 128×16 px), `818` (`ようこそ ちばへ` road sign) and `613, 629, 645, 661, 677, 693, 709` (`ほっ` of a crew member on a break).
- **Left as they are, reasons in `docs/review/pictures.tsv`:** shop signs and banners a few pixels high on the battle maps, half-hidden scenery, developers' notes between the tiles, and pictures no picture opcode (`0x44`, `0x45`) of EVENT.MPD loads.
- **Unused dev placeholder strips (19 slots):** `39, 53, 68, 109, 173, 183, 190, 191, 194, 195, 196, 200, 202, 203, 204, 206, 208, 214, 216` (`240×16` debug labels like `ハルカ14:予備ポーズ1`). The two picture opcodes of EVENT.MPD, `0x44` and `0x45`, load 853 different slots in 16,302 uses over all 100 blocks and none of these 19. Loads computed in the EXE were not traced, so report one if it ever shows up in QA.

## 2. FMV Streams (`MOVIE.STR`, verified)
All streams run at 12 frames a second: in each of the seven, the length of the 18.9 kHz stereo XA audio, the sector count at 150 sectors a second and the frame count agree (stream 1: 21.44 s, 3,216 sectors, 257 frames).

- **Stream 0 (Opening, 1,165 frames, ~97s):** Vocal theme song + burned-in Japanese credits (`制作総指揮 EARTH DEFENDERS CORP.`, `アニメーション制作 株式会社フェニックス・エンタテインメント`, etc.).
- **Stream 1 (GEO Commercial, 254 frames, ~21s):** English `G.E.O. Guard of Earth's Only One !!` / `JOIN UP NOW!`, plus Japanese `君も隊員にならないか？` and recruitment poster (`防衛隊隊員募集 / めざせアイドル！！`).
- **Streams 2–6 (Mecha / launch sequences):** No title cards in sampled frames (Stream 2 has in-world hangar sign `安全第一`). Transcribed with VAD off: no speech, only the transcriber's silence phrases.
- **Subtitles:** text and timing in `gfx/movie.tsv`. Subtitles, credits and the poster's two panels are painted into the film (decision D11); glosses and the logo card are drawn over it at runtime.
  - `tools/film.py`: the Japanese stands still while the film moves, so its strokes are what stays white in every frame of a caption. They are filled from the frame before or after when the shot is static, else inpainted; then the English goes on with the original's outline, fades (measured per frame) and blur-ins. The first and last frame of a blur (an unreadable smear) stay as they were.
  - `tools/mdec.py`: bitstream version 3, standard MPEG-1 AC table and quantizer matrix, DC as steps per plane. Only changed blocks are coded again. All of a frame's changed stretches together take exactly the bits they had, and what lies between moves by whole 16-bit words, so frame and sector sizes stay and xdelta copies the rest. Odd bits are made up by escape codes (same value, 22 bits) and codes of level 0. The first word of the bitstream is the number of words the MDEC reads and has to match.
  - `play_movie` (`0x80017F80`) decodes 16-bit strips (16×240, uploaded by the MDEC callback `0x800182C8`) into the back buffer, so GPU primitives can go on top. The frame is complete after the wait `0x8001859C`; the display flips at `0x800180B8..0x800180F8`.
  - The frame number is word 2 of the sector header, `v1` at `0x800184E0`. `0x180($gp)` is only the end flag. `s4` holds the movie id.
  - The posters and signs inside the footage (`防衛隊員募集`, `君こそアイドルだ!!`, `安全第一`) are glossed beside the moving sign (`gloss` rows).
  - The poster of stream 1 is on screen for 32 frames (187–218, 2.7 s), too short to read every word of it in any language. Heading and panels keep one short text for the whole shot, conditions included, each at 17 letters a second or less, and the last slogan starts after they are gone. `tools/movie.py` checks speed, fit and overlap; `preview` shows the result at playback speed.

Every Japanese text in the streams, with the first frame that shows it (the poster rows of stream 1 list the panels once). `tools/phase6_check.py` compares this table with `gfx/movie.tsv`.

| Stream | From | Japanese |
|---:|---:|---|
| 0 | 1 | 監修・演出 / 実相寺 昭雄 |
| 0 | 40 | メカデザイン・美術設定 / 小林 誠 |
| 0 | 98 | 安全第一 |
| 0 | 111 | 制作総指揮 |
| 0 | 137 | 安全第一 / （有）地球防衛隊 |
| 0 | 161 | いつも清潔に |
| 0 | 163 | アニメーション制作 / 株式会社フェニックス・エンタテインメント |
| 0 | 214 | 主題歌「Believe My Heart」 / 作詞：松本 剛 / 作曲・編曲：川島 伸二 / 歌：千鶴伽/MARIO |
| 0 | 301 | 有限會社 地球防衛隊 |
| 0 | 338 | 問いかけた　心に / まだ見えぬ　正義のバイブル |
| 0 | 427 | 防衛隊隊員募集 / 君こそアイドルだ！！ |
| 0 | 466 | ひとつの笑顔　取り戻すたび / 答えを胸に　刻んでゆく |
| 0 | 600 | つくろう あかるい社会 |
| 0 | 612 | 奇跡を生む機体に　輝くシンボル / Sign of "GEO", One and only hope |
| 0 | 680 | 頭上注意 |
| 0 | 774 | 生まれた理由を　考え過ぎても / Believe my heart チャンスを逃すだけ |
| 0 | 814 | 出口 |
| 0 | 862 | ノルナ |
| 0 | 915 | 自分のいる場所　確かめられたら / Believe my heart 翼が持てるから |
| 0 | 1083 | 企画・制作 |
| 1 | 45 | 救難救助活動に / 命をかける隊員たち |
| 1 | 92 | （有）地球防衛隊 |
| 1 | 131 | 君も隊員にならないか？ |
| 1 | 170 | アイドル候補生同時募集！ |
| 1 | 187 | 防衛隊隊員募集 / 君こそアイドルだ！！ |
| 1 | 187 | 防衛隊員募集 / 1. 陸上班 / 2. 海上班 / 3. 航空班 / 4. 一般事務 / 年齢 25才まで / 休暇 原則として無 |
| 1 | 187 | 明るく前向きな / あなたに送る / 未来を約束した / 新プロジェクト / スタート！！ |
| 1 | 219 | 地球を守るのは君だ！ |
| 1 | 219 | ノルナ |
| 2 | 193 | 安全第一 |
| 3 | 28 | 安全第一 |
| 3 | 179 | （有）地球防衛隊 |
| 3 | 216 | 安全第一 |
| 4 | 132 | 安全第一 / 高電圧注意 |

The calligraphy logo at 301–327 is covered by a white card with the English brush logo of the title screen (decision D5; flag `logo` in `gfx/movie.tsv`), its ink fading in and out with the Japanese. The film cross-fades to the next shot over 321–327; the card stays opaque there and cuts to the shot at 328.

Seen and left without a caption, all in stream 0: the big hangar sign at 681 (it reads SAFETY FIRST itself; the yellow one under it, cut off after `頭上`, is glossed), the logo card at 1141 (EARTH DEFENDERS CORP. is on it), the small panels of the poster at 427–465 (half hidden behind the girls and the lyrics; translated in stream 1) and `ノルナ` a few pixels high on the robot in other shots. Streams 5 and 6 show no text.

## 3. Redraw coverage (Phase 6)
`docs/review/pictures.tsv` lists every surveyed picture, the captions of each movie and the staff roll: the SHA-1 of the drawing somebody looked at for leftover Japanese and its number of English labels, or the reason it isn't redrawn. `tools/phase6_check.py` compares it with this survey and with what `gfx/` draws now: a picture, label, caption or staff roll line that disappears fails. To approve a change: `--look DIR`, look at the files, fill in `DIR/verdicts.tsv`, `--record DIR/verdicts.tsv`. And `tests/test_gfx.py` checks the duplicates. The pencil notes on the blueprints are translated (`gfx/plans_notes.tsv`); the ones under the red stamp of `1682–1683` can't be read and are cleared.
- Guessed, because the Japanese can't be read: the logo of CD cover `546` (ends in イト, drawn as STARLIGHT), the advert in `1421` and `1522`, and the name (Jissoji) and the half-covered second entry on the web page `1528`.
- The news captions and the newspaper type of 7 to 11 px keep their smoothing. Without it, compared at 2× and 5× after palette conversion, the caption outlines turn ragged and the tilted newspaper lines lose strokes ("SAFETY QUESTIONED", "PEOPLE").
