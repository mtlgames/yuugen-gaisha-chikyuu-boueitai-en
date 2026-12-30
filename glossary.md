# Glossary - Yuugen Gaisha Chikyuu Boueitai

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
Several English forms in one cell, separated by " / ", are all accepted; the first is the default.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (-san, -kun, -chan, -sama, -senpai). Name order: Western (given name first).
- Romanisation source: official English names where they exist, else an earlier fan patch, else Hepburn without macrons.
- Credits: English.
- Register / flavour: light JP flavour (modern Tokyo disaster-relief & idol-agency comedy/drama). Sound effects: `*Slam!*`.
- Abbreviations: none; full names and terms everywhere, prefer engine changes over shortening.

## Style rules
- Dialogue under a speaker name has no quotation marks: 「 is dropped. Quotes inside speech, and signs or broadcasts in 『』 without a speaker: "...". Thoughts in （ ）: (...), always closed.
- ・・・ and …… -> `...`, ！？ and ⁉ -> `!?`, 〜/ー stretched sounds -> repeated letters or `~` (sparingly). 💧 ♪ ♥ stay as they are.
- 班長 -> Chief. {NAME}班長 -> Chief {NAME}; 班長 alone as address -> Chief. 菊内班長 -> Chief Kikuuchi, キク班長 -> Chief Kiku. Chika's はんちょ -> Chiefy ({NAME}はんちょ -> {NAME}-Chiefy, キクはんちょ -> Kiku-Chiefy), しゃちょ -> Prezzy.
- 社長 -> President (address: Madam President or President), お兄ちゃん -> big brother / Big Bro in address, 先輩 -> -senpai.
- 部隊 are Squads (Squad 1, Squad 2, Squad 3); robots 一号機/二号機/三号機 are Unit 1, Unit 2, Unit 3; 班 are the Idol Squad and otherwise Teams (Field Team, Cyber Team, Maintenance Team, Medical Team).
- Money: 億 = 100 million, 万 = 10 thousand: 100億円 -> 10 billion yen, 500万円 -> 5 million yen. A label after digits the game draws must keep the value: 億 -> `00M`, 万円 -> `0K¥` (never a bare `M` or `K`), in text and in pictures.
- Location captions: `~ Break Room ~`.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ハルカ | Haruka | | Official (`EARTH.MPD` 972, 980); 橋口遙香 Haruka Hashiguchi | |
| ミキ | Miki | | Official; 夕月美貴 Miki Yuzuki. Fans: ミッキー Mickey | Mike |
| ジーナ | Jeena | | Official; ジーナ・M・神之宮 Jeena M. Kannomiya (m00_0706 reads かんのみや) | Gina, Jenna, Kaminomiya |
| アオイ | Aoi | | Official; 垣崎葵 Aoi Kakizaki | |
| ミチル / みちる | Michiru | | Official; 篠原みちる Michiru Shinohara | |
| ユカリ | Yukari | | Official; 坂原縁 Yukari Sakahara | |
| クミコ | Kumiko | | Official; 一条久美子 Kumiko Ichijo; 久美ちゃん Kumi-chan | Ichijou |
| モトコ | Motoko | | Official (`EARTH.MPD` 980); the president | |
| ユーリ | Yuri | | 桜木優莉 Yuri Sakuragi | Yuuri |
| キク | Kiku | | 菊内統治 Toji Kikuuchi | |
| リュウ | Ryu | | 龍見剛 Tsuyoshi Tatsumi | Ryuu |
| タカ | Taka | | 鷹崎祐司 Yuji Takazaki (m11_0170 reads たかざき) | Takasaki |
| クロ | Kuro | | 黒田昌人 Masato Kuroda | |
| ダイ | Dai | | 大迫雅道 Masamichi Oosako | |
| ハシ | Hashi | | 橋口恵丞 Norisuke Hashiguchi | |
| チカ | Chika / Manabe | | 真辺千佳 Chika Manabe | |
| ヤベ | Yabe | | 矢部章雄 Akio Yabe | |
| シバ | Shiba | | 柴田敏明 Toshiaki Shibata | |
| モエギ | Moegi | | 八塚萌葱 Moegi Yatsuka; モエギ先生 Dr. Moegi | |
| イヴリー | Evely | | nickname イヴ Eve | Ivry, Ivory, Evelyn |
| オフィラ・カーナ | Ofira Carna | | terrorist group; カーナ alone Carna | Ophira, Kana |
| マサキ | Masaki | | | |
| ディック | Dick | | P・ディック P. Dick, Wells | |
| カリナ | Karina | | Kiku's wife | |
| 大介 | Daisuke | | Miki's little brother | |
| 橋口 | Hashiguchi | | | |
| 夕月 | Yuzuki | | | |
| 神之宮 | Kannomiya | | | Kaminomiya |
| 垣崎 | Kakizaki | | | |
| 篠原 | Shinohara | | | |
| 坂原 | Sakahara | | | |
| 一条 | Ichijo | | | |
| 桜木 | Sakuragi | | | |
| 菊内 | Kikuuchi | | | Kikuchi |
| 龍見 | Tatsumi | | | |
| 鷹崎 | Takazaki | | | Takasaki |
| 黒田 | Kuroda | | | |
| 大迫 | Oosako | | | |
| 矢部 | Yabe | | | |
| 柴田 | Shibata | | | |
| 八塚 | Yatsuka | | | |
| 中田 | Nakata | | police commander | |
| 松木 | Matsuki | | traffic bureau | |
| 多田 | Tada | | talent scout, M&M Production | |
| ブラム | Bram | | UK prime minister | Blum |
| クリス・ハート | Chris Hart | | woman, CNV producer | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 第二東京 | New Tokyo II / second Tokyo | | opening narration only | |
| 房総新都市 | Boso New City | | | |
| 新都市 | New City | | Write "the New City" in a sentence, with the article | |
| カリヨンドーム | Carillon Dome | | | |
| ドリームタワー | Dream Tower | | 房総ドリームタワー Boso Dream Tower | |
| マチス | Matisse | | 喫茶店マチス / 喫茶マチス Café Matisse is written Cafe Matisse (no accent in the font) | |
| フラワーパーク | Flower Park | | | |
| アミューズメントパーク | Amusement Park | | | |
| ショッピングモール | Shopping Mall / mall | | | |
| 自然公園 | Nature Park / nature park / park | | | |
| ゆとりタウン | Yutori Town | | | |
| タウンヒルトップ | Town Hilltop | | | |
| メゾン・ド・リモナード | Maison de Limonade | | | |
| センターモール | Center Mall | | | |
| 双葉学園 | Futaba Academy | | 双葉祭 Futaba Festival | |
| ミッションルーム | Mission Room / mission room | | | |
| 電算室 | Computer Room / computer room | | | |
| 総務室 | General Affairs Office / general affairs office | | 総務 General Affairs | |
| 社長室 | President's Office / president's office | | | |
| 会議室 | Conference Room / conference room | | | |
| 休憩室 | Break Room / break room | | | |
| 控え室 | Ready Room / ready room / Dressing Room / dressing room | | 実働班控え室 Field Team Ready Room; at concerts Dressing Room | |
| 楽屋 | Dressing Room / dressing room / backstage | | | |
| 整備ガレージ | Maintenance Garage / maintenance garage / garage | | | |
| 医務室 | Infirmary / infirmary | | | Medical Office |
| 映画館 | Movie Theater / movie theater / theater | | | |
| 港 | Harbor / harbor / port / pier | | menus and captions: Harbor | |
| 海岸班 | Coast Team | | | |
| 遊覧船 | sightseeing boat / Sightseeing Boat / boat | | | |
| 屋上 | Rooftop / rooftop / roof | | | |
| 着ぐるみ | mascot costume / Mascot Costume / costume | | | |
| 正義の味方 | hero of justice / heroes of justice | | | |
| ロボット格納庫 | Robot Hangar / robot hangar | | 格納庫 hangar | |
| オペレーションルーム | Operation Room / operation room | | | |
| 本社 | Head Office / head office / headquarters | | the parent insurance company; 本部 is G.E.O. HQ | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 地球防衛隊 | Earth Defenders / Earth Defenders Corp. / Defenders / G.E.O. | | Official company name (`MOVIE.STR` stream 0): Earth Defenders Corp. Captions: `~ Earth Defenders Hallway ~`, `~ Earth Defenders Entrance ~` | Earth Defense Force |
| GEO | G.E.O. | | Official (`MOVIE.STR` stream 1) | GEO |
| LOGOS | LOG.OS | | In-game OS | |
| アイドル班 | Idol Squad | | | idol squad |
| 実働班 | Field Team | | | Field Squad, field team |
| 整備班 | Maintenance Team | | | |
| 電脳班 | Cyber Team | | | |
| 医療班 | Medical Team | | | |
| 第1部隊 | Squad 1 | | also 第1 Squad 1 | Team 1 |
| 第2部隊 | Squad 2 | | | Team 2 |
| 第3部隊 | Squad 3 | | | Team 3 |
| 作戦ポイント | operation point / Operation Point | | | |
| ディダクティ | Didacty | | the robot; Miki's made-up word | |
| 一号機 | Unit 1 | | | No. 1 |
| 二号機 | Unit 2 | | | No. 2 |
| 三号機 | Unit 3 | | | No. 3 |
| 93式戦闘車 / 93式戦闘車両 | Type 93 Carrier / Type 93 | | menu field holds 16 characters | |
| 3式高速装甲車 / 3式高速戦闘車両 | Type 3 Raider / Type 3 | | a fast armored car | |
| 0式装甲戦闘二輪 / 0式戦闘二輪 | Type 0 War Bike / Type 0 | | an armored combat motorcycle | |
| 76式装甲車 | Type 76 Scout / Type 76 | | an old, versatile armored car | |
| 工兵トラクター | Engineer Tractor / engineer tractor | | | |
| ジェットドリル | Jet Drill | | | |
| 高圧放電車 | Discharge Truck / discharge truck | | high-voltage | |
| 放電ユニット | Discharge Unit / discharge unit | | | |
| ウェルズ社 | Wells | | ウェルズ重工 Wells Heavy Industries | Wells Corp |
| ウェルズ | Wells | | | |
| 国際安全機構 | International Security Organization | | | |
| インディペンデント | Independent | | weapon name | |
| インペリアル | Imperial | | tank name | |
| チューブライナー | Tube Liner | | | |
| リニアほいほい | Linear Hoy-Hoy | | roach-motel parody | |
| ネットスイーパー | Net Sweeper | | hacker group | |
| 新房総ラジオ | New Boso Radio | | | |
| 妖精像 | fairy statue / Fairy Statue | | | |
| トリモチ | Glue Trap / glue trap / sticky trap / Sticky / sticky / glue | | P・トリモチ Power Glue Trap | birdlime |
| マルチセンサー | Multi-Sensor / multi-sensor | | | |
| メガホン | Megaphone / megaphone | | | |
| ワイヤーガン | Wire Gun / wire gun | | | |
| P・タネガシマ | Power Tanegashima / Tanegashima | | after the matchlock gun | |
| P・ツルハシ | Power Pickaxe | | P・ = Power | |
| P・スクレーパー / P・スクレーバー | Power Scraper | | | |
| P・ヘルメット | Power Helmet | | | |
| 電磁キャノン | Electromagnetic Cannon | | | |
| スモークキャノン | Smoke Cannon | | | |
| ノルマ | quota / Quota / target | | set by Head Office | |
| 救難救助 | rescue | | | |
| 売り込み | sales visit / Sales Visit / promotion / pitch / promot | | | |
| 忘年会 | year-end party | | | |
| 二次会 | after-party | | | |
| 初詣 | shrine visit / first shrine visit | | New Year | |
| 社員旅行 | company trip / Company Trip | | | |
| 体力 | Stamina | | status word: the same on status, formation, mail and popups | |
| 気力 | Willpower | | status word | |
| 知識 | Knowledge | | status word | |
| 直感 | Intuition | | status word | |
| 分析力 | Analysis | | status word | |
| 運動力 | Athletics | | status word | |
| 発声 | Vocals | | status word | |
| 音感 | Pitch | | status word | |
| 演技力 | Acting / actress | | status word; free in dialogue | |
| 魅力 | Charm / appeal / drawn | | status word; free in dialogue | |
| 人気 | Popularity / popular / catches on | | status word; free in dialogue | |
| ストレス | Stress | | status word | |
| 活動規模 | Activity Scale | | status word | |
| 自動二輪免許 | Bike License | |  | |
| 普通免許 / 普通免許申請受理 | Regular License | |  | |
| 大型免許 / 大型免許申請受理 | Large License | |  | |
| 作業用重機免許 / 作業用重機免許申請受理 / 作業用重機免許受理 | Heavy Machine License | | never without "Heavy" | |
| 打ち上げ / 2次会 | after-party | |  | |
| 業務提携 | business alliance | |  | |
| 桜木女史 | Ms. Sakuragi | |  | |
| メインシステム | main system | |  | |
| パーソナルカード | personal card | |  | |
| ホンコン分室 | Hong Kong office / Hong Kong | |  | |
| アンチ・タンク・ネズミ取り / 対戦車ねずみ取り | Anti-Tank mouse-Nabber / ATN | |  | |
| 高速徹甲弾 | High-Speed Piercing Shell | |  | |
| 直線投下 | Line Drop | |  | |
| 扇投下 | Fan Drop | |  | |
| 拡散投下 | Spread Drop | |  | |
| 反対派グループ | protest group / protester / extremist | |  | |
| 警官隊 | police | |  | |
| 機動隊 | riot police | |  | |
| 避難勧告 | evacuation warning / warnings | |  | |
| 大型輸送ヘリ | heavy transport helicopter | |  | |
| オペレーター | operator | |  | |
| 通信士 | communications officer | |  | |
| ルート1 | Route 1 | |  | |
| 台風27号 | Typhoon 27 | |  | |
| ゴミ処理場 | waste plant | |  | |
| 新東京テレビ | New Tokyo TV | | CNV's name under its logo | Kanto TV |
| 交通情報集積管理局 | Traffic Information Collection and Control Bureau | |  | |
| 釣り竿式マルチセンサー | Fishing-Rod Multi-Sensor | |  | |
| ゴム弾 | rubber round | |  | |
| スモーク弾 | smoke round | |  | |
| 閃光弾 | flashbang | |  | |
| 目標地点 / 目標ポイント | target point | |  | |
| 演習場 | training ground | |  | |
| 地下電源 | underground power plant | |  | |
| 変電所 | substation | |  | |
| 堤防 | levee | |  | |
| 避難場所 | shelter | |  | |
| 土砂崩れ | landslide | |  | |
| 自衛隊 | Self-Defense Forces | |  | |
| 警察庁 | National Police Agency | |  | |
| アイルランド独立戦線 | Irish Independence Front | |  | |
| 爆発物処理班 | bomb disposal team | |  | |
| 化学防護服 | chemical protective suit | |  | |
| 万博会場 | Expo site / Expo siiite | |  | |
| リニア | maglev / Linear | | Linear only in Linear Hoy-Hoy | |
| 隊長 / 隊長さん | Captain | | Dai, Aoi to Kiku | |
| 班長代理 | acting chief | |  | |
| 企画第3課 | Planning Section 3 | |  | |
| 専用回線 | private line | |  | |
| ポケベル | pager | |  | |
| 立体映写機 | 3D projector | |  | |
| 新若洲港 | Shin-Wakasu Harbor | |  | |
| 新横須賀港 | New Yokosuka Harbor | |  | |
| 安全保障中央統制事務局 | Central Security Control Bureau | |  | |
| 学術研究都市 | Science City | |  | |

## Decisions from earlier batches
- Phase 1 (recon): Official English spellings verified from `MOVIE.STR` and `EARTH.MPD` slots 972/980.
- Phase 6: readings from furigana and self-introductions in the script: Kannomiya, Takazaki, Kikuuchi, Norisuke.
- Phase 6, wave 1: date spots are Harbor, Beach (海 as a place or caption; "the sea" for the water), Pool, Movie Theater. Kiku is "Big Brother Kiku" to the ones who call him キク兄さん. Captions read `~ Earth Defenders Entrance ~` (正面 dropped for width), `Hallway`, `Rooftop`, `Vegetable Garden`. パパ Papa. 地球防衛隊 in a caption is Earth Defenders, never G.E.O.
- Phase 6, words without a row, since the lint matches whole kana or kanji runs: 部隊編成 form the squads; ATN設置 Set ATN; 菊内はんちょ Kikuuchi-Chiefy; プロテクト protection (on data), lock (on a robot).
