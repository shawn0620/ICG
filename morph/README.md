# MORPH — BATTLE TO LOVE

40 秒、60 fps、1280×720 的 3D 動畫。兩隻史萊姆認真打一場決鬥，最後變成一家人。
主題是 Animation + Geometry Shader，所有畫面由這個資料夾的程式算出，沒有使用現成模型或影片。

## 執行

需要 Windows、支援 OpenGL 4.3 的顯示卡、Python 3.12、ffmpeg。以下都在 `morph/` 內執行。

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python fetch_textures.py                              # 只有缺 textures/pbr.npz 時才需要
.venv\Scripts\python film.py --size 1920x1080 --spp 4 --out out/frames   # 2400 格；中斷後再執行會接著算
.venv\Scripts\python audio/sound.py                                 # 音樂、音效、環境音、對白與混音
.venv\Scripts\python compose.py                                     # 字幕、字卡、聲音、MP4
.venv\Scripts\python qa.py out/MORPH_BattleToLove.mp4               # 檢查
```

單看幾格：`film.py --size 1280x720 --at 6.5,19.8,39.25 --out out/test --force`
三個主角的檢視圖與變身過程：`trio_sheet.py` → `out/models/`；裝甲造型設定圖：`charsheet.py` → `out/characters/`；分鏡圖：`storyboard.py out/frames`
快速預覽：`film.py --size 640x360 --res 640x360 --spp 3 --step 3 --out out/ani`，再 `compose.py --frames out/ani --step 3 --out out/MORPH_animatic.mp4`

RTX 4050 Laptop（6 GB）每格約 3 到 4 秒，程序約佔 4 GB 記憶體，建議一次只開一個。
`bvh.dll` 已編好；要重編：`g++ -O3 -march=native -std=c++17 -shared -static -fopenmp bvh.cpp -o bvh.dll`。

## Geometry shader 產生了什麼

結果用 transform feedback 取回，建成 BVH 後做路徑追蹤，所以新圖元會有正確的陰影與反射。

| 檔案 | 輸入 | 產生 |
|---|---|---|
| `march.geom` | 每個格子一個點 | 0–5 個三角形，組成史萊姆的皮膚（marching cubes），變形、融合、分裂都靠它 |
| `chunk.geom` | 一個點 | 一塊碎片：混凝土、玻璃、碎屑或扭曲金屬 |
| `feather.geom` | 一個點 | 一根有羽軸與彎曲的羽毛 |
| `tube.geom` | 一條線段 | 閃電、弓弦、光軌的管狀多邊形 |
| `heart.geom` | 一個點 | 立體愛心與花瓣 |

## 檔案

- `timing.py` 劇本時間與影片時間的對照（兩段變身的慢動作在這裡調整，畫面、聲音和配樂會一起跟著變；字幕與字卡的時間在 `compose.py`）
- `shots.py` 十六個鏡頭；`stagecraft.py` 攝影機、燈光、碎石、煙塵
- `trio.py` 三個主角（凝膠生物、圓球吞噬型態、圓頭機械貓）的尺寸、配件與連續變身；`fit_a.py`、`fit_depth.py` 把凝膠生物的外形擬合到 44 個輪廓點，結果存在 `form_a.npy`、`form_a_depth.npy`
- `actors.py` 裝甲與道具；`world.py` 小鎮；`engine.py`、`bvh.cpp` 算圖核心
- `shaders/trace.glsl` 路徑追蹤與材質；`body.glsl`、`field.comp` 史萊姆外形；`finish.frag` 調色與光暈
- `audio/stems/` 對白、音樂、音效、環境音分軌；`subtitles/` 繁中字幕；`textures/` 材質

## 引用

- 材質：Poly Haven（CC0，https://polyhaven.com ），名稱列在 `fetch_textures.py`
- 降噪：Intel Open Image Denoise（Apache-2.0，https://www.openimagedenoise.org ），經由 pyoidn
- 角色對白（メタモン）：真人錄音，由 `audio/takes.py` 剪輯並加速變聲，成品在 `audio/takes/`；原始錄音不公開，重新混音不需要它
- 旁白與結尾的 Huss：edge-tts（https://github.com/rany2/edge-tts ），使用 Microsoft 線上語音合成（只有台詞文字會送出；已產生的聲音存在 `audio/raw/`，重新合成影片不需要網路）
- ACES 色調擬合：Stephen Hill，BakingLab（https://github.com/TheRealMJP/BakingLab ）
- Marching cubes：Lorensen & Cline, SIGGRAPH 1987
- GGX 微表面模型：Walter et al., EGSR 2007
- 函式庫：moderngl、NumPy、SciPy、Pillow；影音編碼：FFmpeg

小鎮的招牌、徽章與建築是自行設計，沒有使用任何官方標誌。

三個主角的造型是向百變怪（Ditto）、星之卡比（Kirby）與哆啦A夢（Doraemon）致敬，角色權利屬於原權利人。模型全部由本專案的程式建立，沒有使用官方模型或素材；本片只作課程作業用途。

## 片長

作業說明寫的是 30 秒影片，本片依劇本製作為 40 秒。
