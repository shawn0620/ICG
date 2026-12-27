# 史萊姆魔法大戰｜新宿斷層

**第 12 版　·　30 秒　·　1920 × 1080　·　60 fps　·　48 kHz 雙聲道**

[完整短片](https://github.com/shawn0620/ICG/raw/refs/heads/main/SlimeDuel.mp4)　·　[最後一斬](https://github.com/shawn0620/ICG/raw/refs/heads/main/LastCut.mp4)　·　[26 段分鏡](qa/storyboard.jpg)　·　[最終八格](qa/last.jpg)　·　[特效前後對照](qa/geometry.jpg)

![新宿雨夜的交鋒](qa/showcase.jpg)

藍在十字路口架起三座磁軌。第一炮打碎了紅的盾，也掩住了紅向前衝刺的身影。兩隻史萊姆一路纏鬥，直到結界同時破裂。紅召來晶隼和角狼，藍等兩頭晶獸折返時才收緊雷網。爆炸讓整條街的招牌逐一熄滅。雨聲回來了，紅還留著最後一招。

**15.72 秒、23.85 秒附近有快速明暗切換，27.47 秒有一道亮線。** 可先看靜態分鏡。下載完整目錄後，在 Edge 或 Chrome 開啟 [storyboard.html](storyboard.html)。可以切換播放速度、循環單段，用方向鍵逐格查看。片尾節錄從第 1,527 格開始。

## 戰鬥時間軸

| 時間 | 攻防 | 鏡頭 |
| --- | --- | --- |
| 0.00–3.97 | 藍蓄電，紅架盾硬接。盾碎，兩邊同時前衝。 | 先從斜上方交代街道兩端的距離，再跟著光炮掠過路口。 |
| 3.97–9.17 | 連續五次出拳、閃避和空中追擊。紅砸入路面，從坑裡掃出弧刃。 | 近身追拍轉到高位俯視，讓觀眾看見碎石和裂紋。 |
| 9.17–13.50 | 藍、紅依序張開結界。兩道曲面互相推擠，裂縫從交界擴散。 | 先拍兩張臉，再拉遠到全景，交界隨著攻勢左右移動。 |
| 13.50–16.57 | 紅連擊，藍縮身蓄電，在 15.72 秒打出重拳。 | 近景看壓扁的身體蓄力，落拳時切到短促的黑白紅色塊。 |
| 16.57–21.20 | 晶隼俯衝，角狼低撲。藍壓低身體再躍起，以雷網反制。 | 從地面仰拍掠過的利爪，再升高拍兩頭晶獸同時被困住。 |
| 21.20–25.45 | 兩顆磁極沿相反位置繞行，在街心合為紫色能量球並引爆。 | 攝影機繞過能量球，爆炸時升高，讓觀眾看清衝擊波的範圍。 |
| 25.45–30.00 | 紅在瓦礫中抬手，藍縮瞳。空間斬穿過街道，藍分成兩半落地。 | 拍完出招和反應，再拉回能看清兩塊果凍的距離，停在雨裡。 |

## 3D 製作

- 主程式是 `night.py`。場景使用右手座標，Y 軸朝上，主動線沿 X 軸。時間以秒為單位，影格從 0 算起。攝影機在短轉場中各自取樣連續動作，再依方向合成。所有角色與布景以 OpenGL 3.3 繪製。
- `metro.py` 生成街道、高樓立面、直排發光字、招牌、燈具和電線。街景以新宿夜色為靈感，地理位置經過重新安排。路面透過鏡面攝影機、深度測試、柏油紋理和擾動取樣合成積水反射。爆炸後讓遠近店面的光源先後衰減。
- `pack.py` 使用分層模型控制晶隼和角狼。翅、喙、四肢與尾巴跟著軀幹做局部旋轉。雷網的端點直接取自兩隻晶獸的位置。
- `slime.py` 保留上一部作品的角色和渲染程式。第 12 版入口在執行期間替換場景、時間軸、攝影機與材質。`realm.py`、`caldera.py`、`updraft.py`、`vortex.py` 是該程式載入的相依檔案。
- 片尾把兩個獨立的果凍模型沿局部高度裁切，加入兩片封口曲面，再分別計算它們的滑移、傾斜、下落與回彈。這是可控制的幾何變形，並未求解完整流體方程。
- Geometry Shader 可在 `slime.py` 中搜尋 `PG` 與 `self.ss.render`。輸入是點，幾何著色器將每個點擴為四頂點的三角形帶。雨絲、弧光、碎屑及濺水共用這條管線。對照圖依序為關閉粒子、開啟粒子、放大差異。
- `soundmix.py` 合成雨聲、撞擊、結界碎裂、獸翼掠過和斬擊，沿用本專案以 Sound 生成的原創配樂 `score.wav`。最後只留雨聲。視聽素材不含外部動畫片段或原作音軌。

## 重新製作

使用支援 OpenGL 3.3 和 4× MSAA 的 Windows 桌面環境。建議在副本執行，部分指令會重建同名輸出。製作時使用 Python 3.13、Intel UHD Graphics，FFmpeg 由 imageio-ffmpeg 提供。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B night.py --width 864 --still 1.5 4.35 7.46 11.5 18.38 19.24 23.35 28.48
.\.venv\Scripts\python.exe -B night.py --width 1920
.\.venv\Scripts\python.exe -B soundmix.py
.\.venv\Scripts\python.exe -B deliver.py
.\.venv\Scripts\python.exe -B check_movie.py SlimeDuel.mp4
.\.venv\Scripts\python.exe -B make_stills.py
.\.venv\Scripts\python.exe -B verify_night.py
```

| 驗證項目 | 紀錄 |
| --- | --- |
| 影格數、時間戳、音訊格式、空白畫面、重複格與停格 | [final.json](qa/final.json) |
| 123 個姿勢、兩半的相對位移、21 組特效開關對照 | [motion.json](qa/motion.json) |
| 成片運鏡、尾段畫面、兩半的像素分布 | [cuts.json](qa/cuts.json) |
| 配樂、環境音與峰值 | [audio.json](qa/audio.json) |
| 34 處主片與 4 處片尾節錄的 AAC 解碼取樣比對 | [sync.json](qa/sync.json) |

本機另有安裝 Node.js、Playwright 和 Edge 時，可用 `node qa/player_test.cjs --edge` 驗證離線播放器。此項測試不影響重建影片。

## 參考與前作

長距離交鋒、結界爭奪與召喚物參戰的節奏，參考集英社對[第 25 卷](https://books.shueisha.co.jp/items/contents.html?isbn=978-4-08-883799-4)和[第 26 卷](https://books.shueisha.co.jp/items/contents.html?jdcn=08X10000000040371400)的公開介紹。環境設計參考 [GO TOKYO 新宿導覽](https://www.gotokyo.org/tc/destinations/western-tokyo/shinjuku/index.html)。

[上一版《餘暉 11》的影片、程式與分鏡](https://github.com/shawn0620/ICG/tree/f23c09dc6ee65afce61b698f38085a9e8213fbc0)保留在原提交中。
