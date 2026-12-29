# 史萊姆大亂鬥（40 秒）

紅、藍兩隻史萊姆用知名動漫招式對打。1280×720、30 fps，含音效與日文喊招。

## 執行
    pip install -r requirements.txt
    python fight.py --still 3.3 16.3        # 單格 PNG，輸出到 qa/
    python fight.py --audio                 # 產生 mix.wav（音效 + 配樂 + 喊招）；配樂是 score.wav
    sh render_all.sh                        # 分段算圖並合成 SlimeDuel-Fight.mp4

需要 OpenGL 3.3 以上。本片在 Linux（Mesa 軟體渲染）算出，未在 Windows 實機測試。
`render_all.sh` 需要系統裡有 `ffmpeg`。

## 檔案
| 檔案 | 內容 |
|---|---|
| `fight.py` | 導演層：打擊表、走位、分身互動、慢動作、領域變色、鏡頭、音效 |
| `world.py` | 大地圖：高山湖、河谷、紅岩石柱峽谷的地形、森林、水面、夕陽天空全景（含 TREE geometry shader） |
| `assets/` | 岩石、草、沙、泥土、水波法線貼圖 |
| `film40.py` | 渲染流程、被打穿的山、水面反射、動態模糊 |
| `rockbreak.py` | 被手裡劍削斷的石柱：斜切實體網格、切成石塊、滑落與爆裂、碎石與翻滾塵煙（含 geometry shader） |
| `ground.py` | 可破壞的地面：撞擊坑、翻起的石板、飛石、裂縫焦痕（含 geometry shader） |
| `fx.py` | 岩石、水面、天空、草、體積光與後製 shader |
| `combat.py` | 招式造型與特效 |
| `slime.py`、`realm.py`、`kit.py`、`foley.py` | 角色、道具、混音 |

## 三個戰場
| 順序 | 地點 | 怎麼過去 |
|---|---|---|
| 1 | 高山湖中的高台（瀑布、積水倒影） | 開場俯衝進場 |
| 2 | 下方河谷 | 橡膠機關槍收尾的一記橡膠拳，把藍色往右下方打下去 |
| 3 | 紅色砂岩石柱峽谷 | 替身一拳把紅色往左水平打飛，藍色分身在後面追；藍色史萊姆把螺旋手裡劍從頭頂擲出，往左上方甩出、削斷一根石柱（仰角特寫），再繞到左下方大弧線殺回鏡頭（紅色的視角），紅色特寫之後從高處加速俯衝撞上她的雙劍 |

飛行時戰鬥座標不動，整個世界反向移動（`world.offset`），所以同一套招式可以接到任何地點。

## 畫面技巧
- 空氣透視（遠景依距離與高度霧化，朝太陽方向帶暖色散射）
- 天空全景用 ray marching 畫出有厚度的積雲（Beer 定律光衰減）
- 地形：ridged noise 高度場，預先烘焙太陽軟陰影與環境光遮蔽，貼圖依坡度混合
- 水面與積水：平面反射 + Fresnel + 法線貼圖波紋 + 太陽碎光
- 飛行段的相機動態模糊、速度線、前景山柱掠過遮擋

## 場景互動
- 開場一鏡到底，從雲圈與遠山俯衝進湖中高台。
- 被打中的角色會飛高、被追擊、砸向地面，落點留下撞擊坑；石柱撞斷、雲海被炸開。
- 星爆氣流斬以約 0.1 秒一刀連續斬擊，最後一刀把藍色史萊姆打飛、接連打穿三座山。
- 藍色史萊姆在遠處放出虛式茈，沿路把山轟散；紅色史萊姆正面衝上去迎擊。
- 時停段落復刻《JoJo 的奇妙冒險》的壓路機：藍色史萊姆和替身從高空搬著壓路機砸下，把紅色史萊姆壓扁，再一路無駄無駄。
- 螺旋手裡劍把石柱斜切開：刀光停格、上半截沿切面滑開露出發光的斷面，再爆成石塊、碎石與塵煙。
- 時停段落的替身是自己設計的盔甲史萊姆守護者（金色甲殼、綠色寶石）。
- 結尾紫色小史萊姆由光點聚成，飄落到紅色史萊姆頭上。

打擊表 `HITS` 同時驅動畫面（變形、頓格、速度線、火花、碎石、鏡頭震動）與音效，
所以聲音和命中點是對齊的。

## Geometry shader
| 名稱 | 檔案 | 作用 |
|---|---|---|
| ROCK_GS | fx.py | 三角形擠出成封閉稜柱，衝擊波到達時碎裂飛散；也能沿斜面切開山體，讓上半部滑落 |
| GS | rockbreak.py | 為切開的石柱石塊與碎石計算每個面的法線（稜角分明的斷面），陰影、倒影與畫面三個 pass 共用 |
| DUST_GS | rockbreak.py | 一個點展開成面向鏡頭的塵煙團，隨時間膨脹、上升、消散 |
| GRASS_GS | fx.py | 一個點長成一片草葉，隨風擺動、被衝擊波壓倒，撞擊坑內的草會消失 |
| TREE_GS | world.py | 一個點長成一棵松樹或櫻花樹（樹幹與多層樹冠），整片森林約 7500 棵 |
| GROUND_GS | ground.py | 地面三角形依撞擊坑下陷、隆起坑緣，碎成傾斜的石板並長出側面，部分石板被炸飛 |
| SLASH_GS | fx.py | 刀路上的一個點（兩端位置、側向、寬度）展開成一段弧形光帶，用在星爆氣流斬、千本櫻斬擊、雙劍軌跡、高速移動的光尾與手裡劍的弧形拖尾 |
| PG | slime.py | 一個粒子點展開成兩個三角形（火花、花瓣、煙塵） |

## 引用
- 貼圖 `rockn.png`、`grass.png`、`sand.jpg`、`ground.jpg`：BabylonJS/Assets（CC BY 4.0），https://github.com/BabylonJS/Assets
- 水波法線貼圖 `waternormals.jpg`：mrdoob/three.js（MIT 授權），https://github.com/mrdoob/three.js
- 追逐段運鏡參考：https://www.youtube.com/watch?v=8cazyIg6M8k （33–34 秒）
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
| 迪奧 WRYYY | 組員提供的音檔（`wryyy.wav`），配在替身揮拳 |
| 蒼・赫・虛式茈 | https://www.myinstants.com/en/instant/gojo-lapse-blue-19384/ 、 https://www.myinstants.com/en/instant/gojo-reversal-red-90179/ 、 https://www.myinstants.com/en/instant/imaginary-purple-short-version-gojo-161/ |
