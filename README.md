# 史萊姆魔法大戰｜新宿斷層・逆算

第 13 版　·　無字幕 3D 動畫　·　1920 × 1080　·　60 fps　·　48 kHz 雙聲道

**有快速明暗切換。** 主版的強光集中在 16.08、20.49、23.22、38.85 和 42.47 秒前後，短版的節奏更快。可以先看[靜態分鏡](qa/storyboard.jpg)。

[45 秒主版](https://github.com/shawn0620/ICG/raw/refs/heads/main/SlimeDuel.mp4)　·　[30 秒短版](https://github.com/shawn0620/ICG/raw/refs/heads/main/Compact.mp4)　·　[最後 4.55 秒](https://github.com/shawn0620/ICG/raw/refs/heads/main/LastCut.mp4)　·　[片尾八格](qa/last.jpg)

![逆算的十二個鏡頭](qa/showcase.jpg)

魔虛羅接住了第二次攻擊。藍方再度催動同一顆球，這次她瞄準自己。

下載完整目錄後，用 Edge 或 Chrome 開啟 [storyboard.html](storyboard.html)。播放器有 42 段，可以用方向鍵逐格查看，也可以放慢或循環單段。分鏡頁和本文件有說明文字，影片內沒有字幕、招式名或旁白。商店招牌也改成了幾何燈飾。

## 看懂攻防

| 主版秒數 | 畫面線索 | 戰術 |
| --- | --- | --- |
| 0–9.17 | 藍色光炮打碎防禦。紅方藉碎光逼近，雙方一路追打到路面裂開。 | 紅方利用掩護，把遠距攻擊變成近身戰。 |
| 9.17–16.35 | 無量空處的星空收束成球。對街升起伏魔御廚子，紅色斬線穿過整條街。 | 開放領域越過球殼的範圍，從外側打破屏障。 |
| 16.35–21.00 | 藍方落地，額心熄滅。閉眼後，三段光紋依序點亮，睜眼，屏障再次展開。 | 以反轉術式修復熔斷的術式，再縮小結界，將對手困在近距離。 |
| 21.00–24.07 | 紅方連續搶攻，藍方壓低身體，反打重拳。 | 收縮和回彈交代出拳時機。 |
| 24.07–30.95 | 魔虛羅落地，舉刀斬下。第一發蒼使牠後仰，法輪轉動後，牠伸手擋住第二發。 | 同一種攻擊隨著適應而失效。 |
| 30.95–33.00 | 藍方被仍在半空的蒼牽引，越過刀鋒，魔虛羅留在原地。 | 藍方利用對手已經免受牽引的特性，搶先攻擊。 |
| 33.00–40.45 | 藍方發射赫，紅方嘗試攔截。蒼引偏來襲的光束，兩球在空中交會。 | 藍方自己也留在爆心附近。虛式「茈」往四周炸開，兩邊都被震飛。 |
| 40.45–45.00 | 音樂退去，紅方抬手。亮線穿過雨幕，藍方兩半分別落地。 | 最後一斬後直接收尾。 |

## 製作方式

- `axiom.py` 是入口。時間以秒計算，影格從零編號。沿用 `night.py` 的街景、近戰與片尾程式，換上兩套史萊姆外觀、領域、術式重建、召喚與爆炸。場景採右手座標，Y 軸朝上。每次短轉場都取樣兩台攝影機。
- `general.py` 依使用者提供的一張正面參考圖建模。側面、背面、步態和關節活動範圍由製作者推建。角色有獨立法輪、眼翼、齒列、黑袴、繃帶和右臂刀。斬擊軌跡取自抬刀時的刀尖座標。原參考圖未收入專案。
- `metro.py` 建立街景。OpenGL 3.3 先畫深度、倒影和場景，再合成粒子與鏡頭效果。額心和眼睛分別由模型與片段著色器控制。兩片果凍使用局部座標裁切、封口和兩組獨立變換。變形屬於程序動畫，沒有流體求解器。
- `slime.py` 的 `PG` 將點擴為四個頂點的三角形帶。雨絲、火星、碎片和氣浪共用此 Geometry Shader。[粒子關閉、開啟與放大差異](qa/geometry.jpg)由相同鏡位輸出。
- `soundmix.py` 合成雨聲、刀風、法輪扣響、反轉與引爆聲。沿用此專案的 Sound 原創配樂 `score.wav`。短版在主版每三格保留前兩格，以 60 fps 播放，音訊加速至 1.5 倍並維持音高。片尾節錄由主版第 2427 格開始。

## 重新製作

使用支援 OpenGL 3.3 和 4× MSAA 的 Windows 桌面環境。建議在副本執行，部分指令會重建同名輸出。製作時使用 Python 3.13、Intel UHD Graphics，FFmpeg 由 imageio-ffmpeg 提供。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B axiom.py --width 864 --still 10.32 13.47 18.18 25.77 28.75 29.53 36.51 39.18
.\.venv\Scripts\python.exe -B axiom.py --width 1920
.\.venv\Scripts\python.exe -B soundmix.py
.\.venv\Scripts\python.exe -B deliver.py
.\.venv\Scripts\python.exe -B check_movie.py SlimeDuel.mp4
.\.venv\Scripts\python.exe -B check_movie.py Compact.mp4
.\.venv\Scripts\python.exe -B make_stills.py
.\.venv\Scripts\python.exe -B verify_night.py
```

| 驗證項目 | 紀錄 |
| --- | --- |
| 影格數、時間戳、音訊格式、空白畫面、重複格與停格 | [主版](qa/final.json)／[短版](qa/compact.json) |
| 術式明暗、招式落點、牽引高度、切面位移與 26 組特效開關對照 | [motion.json](qa/motion.json) |
| 成片運鏡、尾段畫面、兩半的像素分布 | [cuts.json](qa/cuts.json) |
| 配樂、環境音與峰值 | [audio.json](qa/audio.json) |
| 主片、短版各 45 處與 4 處片尾節錄的 AAC 解碼取樣比對 | [sync.json](qa/sync.json) |

本機另有安裝 Node.js、Playwright 和 Edge 時，可用 `node qa/player_test.cjs --edge` 驗證離線播放器。此項測試不影響重建影片。


## 參考

本片是致敬《咒術迴戰》新宿決戰的史萊姆改編。採用自製 3D 模型與鏡頭，並未擷取原作畫格、動畫片段或音軌。

- 章節範圍參照集英社[第 25 卷](https://books.shueisha.co.jp/items/contents.html?isbn=978-4-08-883799-4)、[第 26 卷](https://books.shueisha.co.jp/items/contents.html?isbn=9784088838847)及少年 Jump＋[第 230 話](https://shonenjumpplus.com/episode/17106371853109213428)的公開資料。
- 戰術先後另對照[領域縮小](https://eiga-manga.com/entry/jujutsu228)、[術式恢復](https://manga-games.com/jujutsukaisen-jump-230/)與[第 235 話攻防整理](https://manga-games.com/jujutsukaisen-jump-235/)。為符合片長，領域攻防合併為破裂和重建兩輪。
- 新宿街景參考 [GO TOKYO](https://www.gotokyo.org/tc/destinations/western-tokyo/shinjuku/index.html)，實際街道配置另行設計。

[第 12 版《新宿斷層》](https://github.com/shawn0620/ICG/tree/a2530c728a7dd32f77fb642aaa8e9d3d097136d5)與[第 11 版《餘暉》](https://github.com/shawn0620/ICG/tree/f23c09dc6ee65afce61b698f38085a9e8213fbc0)仍可在 GitHub 查看。
