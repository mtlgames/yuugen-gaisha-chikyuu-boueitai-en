# Graphics-Text Survey

Complete static sweep of all 1,692 TIM slots in `EARTH.MPD` (1,528 unique + 164 duplicates; metadata in `work/recon/earth_meta.tsv`), `DEFTIM.MPD` (4 blank clear TIMs, no text), `MCELBGD.MPD` (tactical map terrain, no text), `DATA.MPD` credits `CEL`/`BGD`, and all 7 streams in `MOVIE.STR`.

Per decision `D5` (`docs/decisions.md`): translate all graphics text (titles, menus, banners, cards); the Japanese calligraphy title logo stays only if it has no official English version (note: `MOVIE.STR` stream 0 contains the official English title **"EARTH DEFENDERS CORP."**, while `slot 927/928` carries Akio Jissoji's calligraphy logo `有限会社 地球防衛隊` — flag for Phase 6 redraw design). Per `D3`, credits are translated to English.

## 1. UI, Menus, HUD, Narration, and Chapter Cards (`EARTH.MPD`, verified)

Phase 5 marker sweep confirmed the live title options use the artwork. The fallback string can be viewed separately. Check the Japanese skill list in `work/marker/measure/logos_database_profile.png`, the database tabs and weekday cells in `work/width/week/final.png` and the mission HUD labels during redraw. Those labels survived script replacement. Trace their atlas or code-built sprite sources in phase 6.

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
| **TV news broadcast animations** | `1424–1443`, `1459–1489` | 8bpp 160×120 (51 slots) | News chyron overlays (`高速道路の恐怖!! トラックを救った地球防衛隊!?`, `バスを救う!?`) + `CNV 関東テレビ` logo | 51 animation frames sharing a small set of identical overlay rects — scriptable batch redraw |
| **Newspapers & TV news stills** | `1421–1422`, `1520–1575`, `1660–1665` | 8bpp 256×240 + 64×240 | Newspaper headlines (`あっぱれ地球防衛隊`, `大渋滞で住民孤立`, `topics space`, `全焼！大惨事`, `無念の万博会場大破！`, `地球防衛隊 大活躍!!`, `恐怖の10時間 都内沈黙`, `防衛隊アイドルを襲う!!`) + TV news stills (`ロボット盗ま...`, `深夜の...`, `CNV 関東テレビ`) | 28 duplicate slots in `1520–1575` (`earth_meta.tsv` maps every duplicate to its `first_slot`) |
| **Schematics & `極秘` blueprints** | `1654–1657`, `1666–1691` | 8bpp 256×240 + 64×240 | `1654–1655`: `高圧放電車` vehicle display; `1656–1657`, `1666–1691`: blueprints stamped `極秘` (alongside existing English `TOP SECRET`) | — |
| **Idol CD album covers** | `540–546` | 8bpp 180×180 (7 slots) | Single covers (`初恋`, `心のアルバム`, `影法師`, `週に一度のシンデレラ`, etc.; some already English) | — |
| **Ending credits** | `987–990` + `DATA.MPD` ch 3–4 | 4bpp 256×256 (×4) + `CEL`/`BGD` | 16×16 credits glyph sheets + 20×225 scrolling staff roll tilemap | Translate via English glyphs in `987–990` + rebuilt `CEL`/`BGD` (`D3`) |
| **Fonts (text engine)** | `736–740` and `742–746` (12×16), `975` (8×8) | 4bpp 256×256 | Engine glyph sheets and event page swaps (`font.md`). Check other copies before reusing them. | Handled by Phase 5 font/VWF pipeline |

### Already English or Environmental / Unused (no translation needed unless noticed in QA)
- **Already English:** `548–549` and `1403–1404` (`GAME OVER`), `944` (`G.E.O`), `967–970` (`Arm 00..63`), `980` (portrait sheet `HARUKA/MIKI/YUKARI/AOI/KUMIKO/JEENA/MICHIRU/MOTOKO/NO DATA`).
- **Tiny in-world environmental background signs (keep unless requested):** `244` (distant concert banner), `408` (building roof nameplate), `550–553` & `1385` (hangar `安全第一`/`火気厳禁` plaques).
- **Unused dev placeholder strips (19 slots in `0–243`):** `39, 53, 68, 109, 173, 183, 190, 191, 194, 195, 196, 200, 202, 203, 204, 206, 208, 214, 216` (`240×16` debug labels like `ハルカ14:予備ポーズ1` — verify never displayed in-game).

## 2. FMV Streams (`MOVIE.STR`, verified)
- **Stream 0 (Opening, 1,165 frames, ~78s):** Vocal theme song + burned-in Japanese credits (`制作総指揮 EARTH DEFENDERS CORP.`, `アニメーション制作 株式会社フェニックス・エンタテインメント`, etc.).
- **Stream 1 (GEO Commercial, 254 frames, ~17s):** English `G.E.O. Guard of Earth's Only One !!` / `JOIN UP NOW!`, plus Japanese `君も隊員にならないか？` and recruitment poster (`防衛隊隊員募集 / めざせアイドル！！`).
- **Streams 2–6 (Mecha / launch sequences):** No title cards in sampled frames (Stream 2 has in-world hangar sign `安全第一`). Transcribed with VAD off: no speech, only the transcriber's silence phrases.
- **Subtitles:** runtime captions, text and timing in `gfx/movie.tsv`. Re-encoding `MOVIE.STR` would carry tens of MB of footage and fail `patchaudit.py`.
  - `play_movie` (`0x80017F80`) decodes 16-bit strips (16×240, uploaded by the MDEC callback `0x800182C8`) into the back buffer, so GPU primitives can go on top. The frame is complete after the wait `0x8001859C`; the display flips at `0x800180B8..0x800180F8`.
  - The frame number is word 2 of the sector header, `v1` at `0x800184E0`. `0x180($gp)` is only the end flag. `s4` holds the movie id.
  - The in-world posters and signs (`君こそアイドルだ!!`, `安全第一`) stay as art.

## 3. Redraw coverage (Phase 6)
Every surveyed text slot is redrawn or a duplicate that `gfx.apply` fills (`tests/test_gfx.py`). No redraw needed: `1540–1541` (no text), `541`, `542` (English covers), `1682–1683` (stamped `TOP SECRET`). The 5 px pencil notes on the blueprints stay as art. The staff roll is `tools/credits.py`; the fonts belong to the engine.
