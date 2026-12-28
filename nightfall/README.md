# Nightfall：40 秒史萊姆夜戰（劇場版）

程式即時算圖的原創短片。沒有外部模型、貼圖或音檔，畫面、音效和配樂都由這個資料夾的程式產生。沒有字幕，也沒有配音。

## 執行

在 `HW04/src` 底下：

```powershell
.\.venv\Scripts\python.exe -B nightfall\models.py
.\.venv\Scripts\python.exe -B nightfall\render.py --width 1280 --samples 8 --name preview
.\.venv\Scripts\python.exe -B nightfall\render.py
```

依序是：角色確認圖、720p 預覽、1080p 正式版。成品在 `nightfall/out/`。
完整輸出（720p、每格 8 次取樣）在 RTX 4050 約 17 分鐘。單看某一格用 `make.py --still 8.1 26.1`。`engine.py` 會讓這支程式優先使用獨立顯示卡，不會更動系統設定。

## 角色

| | 藍方 | 紅方 |
|---|---|---|
| 身體 | 冰藍半透明凝膠，乾淨、扁圓，比紅方稍窄 | 暖珊瑚色厚凝膠，寬、重心低 |
| 頭部 | 白色大髮束、黑色眼罩（平時當頭帶） | 粉色後梳短髮、裂紋角、四眼、黑色幾何紋 |
| 衣服 | 炭灰高領短外套 | 暗紅無袖長衣、象牙白領與下襬、深色腰帶 |
| 能力 | 無限空間、吸引與排斥、合成紫球 | 赤紅領域、斬擊、召喚巨型守衛 |

身體是底部壓平的水滴形，沒有固定四肢。手、拳頭與觸手只在 `acts.REACH` 或踢擊的時間窗伸出，之後縮回。

## 分鏡

全片 25 個鏡頭，能一鏡到底的就不切。

| 秒數 | 內容 |
|---|---|
| 0.0–4.0 | 一顆鏡頭穿雲俯衝到路面，停在一滴水前，水裡折射出雙方 |
| 4.0–8.0 | 對撞、近身戰、蹬牆回來，一刀切開整排大樓 |
| 8.0–12.6 | 藍方滑行停下、結印；鏡頭退到紅方身後，城市融成星海與水面，光環在藍方背後升起 |
| 12.6–16.6 | 紅方被壓住後反擊，紅色領域從祭壇往外推；拉到側面看兩個領域對半，再退到城市外 |
| 16.6–19.9 | 外殼碎裂，藍方一拳把紅方打穿好幾面牆 |
| 19.9–23.0 | 一鏡到底：巨手、腳掌、全身、金輪 |
| 23.0–29.0 | 吸引有效一次；金輪轉一格後失效，藍方被抓住再掙脫 |
| 29.0–32.0 | 藍紅兩球互斥後纏在一起，紫色從交界長出來，蓋滿後壓成一顆 |
| 32.0–33.9 | 繞著紫球的一顆長鏡頭：在胸前長大、推近眼睛、拉遠、釋放 |
| 33.9–35.95 | 同一顆鏡頭跟著紫球飛過街道，繞到前方，再看它朝紅方與守衛撞來 |
| 35.95–38.05 | 遠景安靜一下；街道深處先亮起一點，能量球慢慢長高、越過天際線，被大樓和地面遮擋，最後煙塵蓋過鏡頭 |
| 38.05–40.0 | 煙散開，停在廢墟遠處看藍方站在月光下 |

## 領域怎麼接到城市

兩個領域都是街道座標裡的封閉體積（`common.glsl` 的 `realms()`）。視線碰到邊界後才換成領域的深處，所有材質、天空和鏡面都走同一個函式，所以沒有畫面層的疊化。
`film.py` 的 `realm_r(t)`、`red_r(t)`、`heal(t)` 是範圍的唯一來源。

紫色爆炸在 `boom.frag`：從街道亮起的實心白熱圓頂，依深度被前景大樓與地面遮擋，外圍有光環、電流、地面衝擊波、碎石與體積煙塵。
`cache/audit.py` 查瞬移、`walls.py` 查鏡頭與角色穿牆、`flicker.py` 查閃爍。

## 聲音

`foley.py` 做音效與混音，5–35.95 秒以聲音特效為主（`real.py`：會彈跳的石塊、受力摩擦的鋼骨、氣泡、樓層連續塌落、街道回音，以及蓄力、電漿、電流、斬擊等招式聲，全部由程式合成）；配樂退成很淡的低音，只有兩個領域展開時有自己的音樂。
`score.py` 做配樂（原創，F 小調）：弦樂、無詞合唱、銅管、管風琴；`epic.py` 是底下的重量：太鼓群、低頻 boom、失真低銅管（braam）、震顫超低音、爬升音。35.95 秒音樂停止，爆炸只留音效，38 秒起是落幕音樂；這一段聲音固定在 `approved/ending.wav`，由較早版本的同一套程式產生。0–4 秒的弦樂同樣固定在 `approved/opening.wav`，下面再疊低音與鼓。
配樂手法參考：[Ableton](https://www.ableton.com/en/blog/learn-how-to-make-high-impact-sounds-for-movies-and-trailers/)、[MusicRadar](https://www.musicradar.com/how-to/how-to-program-a-pounding-cinematic-drum-part)、[Soundiron](https://soundiron.com/blogs/news/quick-tips-writing-epic-percussion)、[BRAAAM](https://en.wikipedia.org/wiki/BRAAAM)；頻率平衡對照 OpenGameArt 上的戰鬥曲（只量測，沒有使用其音檔）。急促弦樂的手法參考韋瓦第《冬》。
輸出 `out/mix.wav` 和兩條分軌 `stem_music.wav`、`stem_effects.wav`。
每次撞擊依被打到的材質（凝膠、石、磚、金屬、空心牆、地面）換音色，爆聲也跟著換，見 `foley.py` 的 `STRUCK` 與 `TINT`。5–8 秒配樂漸弱，9–14 秒配樂回來，19–23 秒是召喚的儀式配樂（`score.py` 的 `call()`），27 秒起再回來並一路淡到約 31 秒，底下接上紫球段（`score.py` 的 `ascent()`，29.4–35.95 秒）：主題旋律與琶音，越來越急，最高音撐 0.9 秒後全斷。爆炸 36.12 秒先看到光，36.5 秒才聽到聲音（`foley.py` 的 `BANG`）。巨人吼聲的做法參考哥吉拉（手套摩擦低音提琴鬆弦）：[NPR](https://www.npr.org/2014/05/18/312839612/whats-in-a-roar-crafting-godzillas-iconic-sound)。
想換配樂可放 `music/score.wav`（PCM，從第 0 秒對齊），再重跑 `foley.py`。

## 技術對照

| 技術 | 位置 |
|---|---|
| Hydraulic Erosion | `terrain.py`，水滴侵蝕遠山高度圖 |
| Geometry Clipmaps | `engine.py`、`shaders/terrain.vert`，六層巢狀網格 |
| Texture Splatting | `shaders/terrain.frag` 山體、`shaders/scene.frag` 路面 |
| Rayleigh Scattering | `shaders/sky.frag`，月光下的大氣散射（含 Mie） |
| Image Based Lighting | `shaders/prefilter.frag`、`common.glsl` |
| Crepuscular Rays | `shaders/post.frag`，由月亮位置放射取樣 |
| Wave Function Collapse | `wfc.py`，街區配置與大樓立面 |
| Interior Mapping | `shaders/scene.frag` 的 `room()`，窗內房間；窗框有實際深度的視差 |

Geometry shader 有四支，都會產生新的圖元：

- `shatter.geom`：一個三角形變成碎塊；混凝土每塊 24 個頂點（鑄面、磨損稜角、撕裂側面、較窄的底），每塊都不同，玻璃是薄片
- `dome.geom`：藍色領域外殼的每個三角形擠出成帶星空的碎片再落下
- `fold.geom`：一個點變成不規則的空間折面
- `dust.geom`：一個點變成雨、火花、煙塵、紙屑、光刃或凝膠液絲

其他：`cloud.frag` 分層體積雲、`drop.frag` 雨滴（兩隻各自即時算成一張貼圖再折射）、`orb.frag` 能量球／漩渦／音爆環、`titan.glsl` 守衛。

## 場景建模

- 石塊（`city.py` 的 `broken()`）：用十多個隨機斷裂面圍出形狀，稜角以 soft minimum 磨圓，再加三種尺度的粗糙。`flat=True` 是樓板碎片。
- 斷面材質（`common.glsl` 的 `fracture()`）：水泥基質、露出或脫落的骨料、裂縫、鏽水，朝上的面積灰。紋理固定在石塊上，會跟著翻滾。
- 廢墟（`film.py` 的 `ruins()`）：大塊樓板與外露鋼筋、中型石塊，縫隙填碎石。小的遠多於大的。
- 車輛（`city.py` 的 `loft()`）：由車身斷面拉出鈑金曲面，另有車窗、車柱、輪拱、輪框與門縫。

角色是 SDF ray marching（`slime.glsl`、`slime.frag`），不是多邊形網格。

## 檔案

`acts.py` 動作與物理、`rig.py` 攝影機曲線、`film.py` 分鏡與特效時間、`titan.py` 守衛動作、`relics.py` 祭壇與金輪、`city.py` 場景與破碎、`engine.py` 算圖、`foley.py` 音效與混音、`score.py` 配樂、`models.py` 角色確認圖、`render.py` 完整輸出。

成片（720p 壓縮版）在 `out/v14_phone.mp4`。舊版程式的備份只留在作者電腦，沒有放進 repo。

## 參考

- S. Lague、H. Beyer，droplet-based hydraulic erosion
- F. Losasso、H. Hoppe，*Geometry Clipmaps*，SIGGRAPH 2004
- C. Bloom，*Terrain Texture Compositing by Blending in the Frame-Buffer*，2000
- T. Nishita 等，*Display of the Earth Taking into Account Atmospheric Scattering*，SIGGRAPH 1993
- B. Karis，*Real Shading in Unreal Engine 4*，2013
- K. Mitchell，*Volumetric Light Scattering as a Post-Process*，GPU Gems 3
- M. Gumin，WaveFunctionCollapse，2016
- J. van Dongen，*Interior Mapping*，CGI 2008
- A. Vivaldi，*Concerto No. 4 in F minor, Op. 8 "L'inverno"*，1725（配樂風格參考）
- 石塊的切面作法屬於 Voronoi 式破碎的簡化
- I. Quilez，distance functions、smooth minimum
