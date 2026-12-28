# 史萊姆大亂鬥（40 秒）

紅、藍兩隻史萊姆用知名動漫招式對打。1280×720、30 fps，含音效與日文喊招。

## 執行
    pip install -r requirements.txt
    python fight.py --still 3.3 16.3        # 單格 PNG，輸出到 qa/
    python fight.py --audio                 # 產生 mix.wav（音效 + 配樂 + 喊招）
    sh render_all.sh                        # 分段算圖並合成 SlimeDuel-Fight.mp4

需要 OpenGL 3.3 以上。本片在 Linux（Mesa 軟體渲染）算出，未在 Windows 實機測試。
`render_all.sh` 需要系統裡有 `ffmpeg`。

## 檔案
| 檔案 | 內容 |
|---|---|
| `fight.py` | 導演層：打擊表、走位、分身互動、慢動作、領域變色、鏡頭、音效 |
| `film40.py` | 渲染流程、大世界配置（遠山、可破壞的石柱、被打穿的山、雲海參數） |
| `ground.py` | 可破壞的地面：撞擊坑、翻起的石板、飛石、裂縫焦痕（含 geometry shader） |
| `fx.py` | 岩石、水面、天空、草、體積光與後製 shader |
| `combat.py` | 招式造型與特效 |
| `slime.py`、`realm.py`、`kit.py`、`foley.py` | 角色、道具、混音 |

## 場景互動
- 開場從雲海與遠山俯衝進浮島戰場。
- 被打中的角色會飛高、被追擊、砸向地面，落點留下撞擊坑；石柱撞斷、雲海被炸開。
- 星爆氣流斬以約 0.1 秒一刀連續斬擊，最後一刀把藍色史萊姆打飛、接連打穿三座山。
- 藍色史萊姆在遠處放出虛式茈，沿路把山轟散；紅色史萊姆正面衝上去迎擊。
- 時停段落復刻《JoJo 的奇妙冒險》的壓路機：藍色史萊姆和替身從高空搬著壓路機砸下，把紅色史萊姆壓扁，再一路無駄無駄。
- 結尾紫色小史萊姆由光點聚成，飄落到紅色史萊姆頭上。

打擊表 `HITS` 同時驅動畫面（變形、頓格、速度線、火花、碎石、鏡頭震動）與音效，
所以聲音和命中點是對齊的。

## Geometry shader
| 名稱 | 檔案 | 作用 |
|---|---|---|
| ROCK_GS | fx.py | 三角形擠出成封閉稜柱，衝擊波到達時碎裂飛散 |
| GRASS_GS | fx.py | 一個點長成一片草葉，隨風擺動、被衝擊波壓倒，撞擊坑內的草會消失 |
| GROUND_GS | ground.py | 地面三角形依撞擊坑下陷、隆起坑緣，碎成傾斜的石板並長出側面，部分石板被炸飛 |
| PG | slime.py | 一個粒子點展開成兩個三角形（火花、花瓣、煙塵） |

## 引用
- 改編基礎：https://github.com/shawn0620/ICG （commit 973554e）的 `slime.py`、`realm.py`
- 招式靈感：《航海王》《火影忍者》《BLEACH》《JoJo 的奇妙冒險》《刀劍神域》《咒術迴戰》
- 運鏡與節奏參考：一段咒術迴戰風格的史萊姆對戰錄影（報告請寫明作者與來源）
- 人聲分離模型：Ultimate Vocal Remover 的 UVR-MDX-NET-Voc_FT，取自 https://github.com/k2-fsa/sherpa-onnx 的 release
- 語音為動畫原音或網友上傳片段，經剪接及變速；官方出處、聲優與再利用授權無法查證，公開上傳前請自行確認

| 招式 | 語音來源 |
|---|---|
| 橡膠 JET 機關槍 | https://www.myinstants.com/en/instant/gomu-gomu-no-54801/ 、 https://www.myinstants.com/en/instant/luffy-gatling-82103/ |
| 影分身之術 | https://www.myinstants.com/en/instant/kage-bunshin-no-jutsu-naruto-21667/ |
| 千本櫻景嚴 | https://tuna.voicemod.net/sound/fdc47b51-a49d-4ed5-8fa9-6421050a2874 |
| 世界・連打 | https://www.myinstants.com/en/instant/za-warudo-toki-wo-tomare/ 、 https://www.myinstants.com/en/instant/muda-sound-effect-73581/ |
| 壓路機・無駄無駄 | https://www.myinstants.com/en/instant/road-roller-dio-full-version-79560/ ，分離人聲後剪出兩段（`roller.wav`） |
| 風遁・螺旋手裏劍 | https://onlinesoundboard.com/en/instant/fuuton |
| 星爆氣流斬 | 使用者錄影中的《刀劍神域》動畫片段（木棉花的重映宣傳內容），用 UVR-MDX-NET-Voc_FT 模型分離人聲（`starburst.wav`） |
| 蒼・赫・虛式茈 | https://www.myinstants.com/en/instant/gojo-lapse-blue-19384/ 、 https://www.myinstants.com/en/instant/gojo-reversal-red-90179/ 、 https://www.myinstants.com/en/instant/imaginary-purple-short-version-gojo-161/ |
