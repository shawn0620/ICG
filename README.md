# 史萊姆魔法大戰｜新宿斷層・引界

第 17 版　·　無字幕 3D 動畫　·　1920 × 1080　·　60 fps　·　48 kHz 雙聲道

**片中有快速明暗切換，短版速度更快。** 可先看[靜態分鏡](qa/storyboard.jpg)。

[40 秒主版](https://github.com/shawn0620/ICG/raw/refs/heads/main/SlimeDuel.mp4)　·　[30 秒短版](https://github.com/shawn0620/ICG/raw/refs/heads/main/Compact.mp4)　·　[51 秒舊版](https://github.com/shawn0620/ICG/raw/refs/heads/main/Extended.mp4)　·　[最後 4.55 秒](https://github.com/shawn0620/ICG/raw/refs/heads/main/LastCut.mp4)　·　[片尾八格](qa/last.jpg)

![從屋頂發射到引爆的十六個鏡頭](qa/showcase.jpg)

第一格，紫球已經出手。最後一次出手卻只是一顆很小的紅球。能不能攔住它，取決於上一場交手後有誰還會受到引力影響。

下載完整目錄後，用 Edge 或 Chrome 開啟 [storyboard.html](storyboard.html)。另可開啟[精選鏡頭對照](selection.html)，從 15 組攻防段落跳回指定的參考影片。八章共 50 段，支援選段循環、慢放及逐格檢視。片內沒有字幕、招式字卡或旁白。

## 攻防與時間

| 主版秒數 | 畫面 |
| --- | --- |
| 0–3.25 | 藍方眼前亮起紫光。鏡頭追著「茈」飛過樓頂，切到紅方瞳孔中的倒影。紅方失去一片側鰭，碎石跟著牠落到街上。 |
| 3.25–6.70 | 紅方側身架起金色護盾。先看見撞擊，再看見沿接觸點分岔的黑紅電弧。紅被砸到路面時，鏡頭隨著碎石降到街面。 |
| 6.70–11.91 | 藍方兩道光痕交叉，紅方左右符紋扣合，雙方同時展開領域。星空球殼把兩人罩住，伏魔御廚子的斬擊延伸到球殼外，再從外側破殼。 |
| 11.91–16.13 | 藍方額心暗下。13.01 秒反打黑閃，額心逐步恢復，重新展開的球殼縮小，把兩人困在近距離。 |
| 16.13–23.68 | 紅方近身牽制，黑暗中先露出一輪金色法輪。魔虛羅登場，挨過一發「蒼」，法輪一轉，第二發就被接下。牠先示範世界斬，切過藍方的側鰭與背後的大樓。 |
| 23.68–26.83 | 「蒼」捲碎有翼召喚獸後仍留在半空。地面接連兩記重擊，藍方找出空檔，向上放出小顆「赫」。 |
| 26.83–32.36 | 魔虛羅想攔截。藍方借「蒼」的吸力從旁超車，撞開魔虛羅。紅方改用細束狙擊「赫」，藍方讓留在原處的「蒼」恢復吸力，把細束引偏。 |
| 32.36–35.45 | 兩球在空中相撞。紫光落到藍方面前，右側眼睛瞬間亮起。鏡頭拉遠，兩人都在爆炸範圍內。火光散去，紅方跌進瓦礫。 |
| 35.45–40.00 | 火光映出藍方的白髮和冰藍眼睛。紅方重現魔虛羅的斬擊，兩半落地。38.70 秒切到瓦礫間的彩色特寫，藍方慢慢闔眼。 |

## 製作方式

- `keylight.py` 控制眼睛、逆光、法輪特寫與樓板碎塊的拋物線。後製利用深度貼圖的相鄰取樣畫出輪廓，亮度最高的爆炸幀會減弱描邊。
- `breach.py` 讓紅色斬線沿領域球殼移動。裂紋和碎片在球面上分岔，鏡頭接著穿進結界。`ascent.py` 用窗格、欄杆和街面做高度參照，追蹤「赫」升空和藍方超車。

- `quills.py` 以漸細的截面建立三層髮束。`wardrobe.py` 沿著身體輪廓縫合立領與交領，衣物在轉身與變形時跟著移動。`seals.py` 用浮空法陣完成結印，兩隻史萊姆保留圓形輪廓。
- `afterglow.py` 負責爆炸後的火光與逆光輪廓。`coda.py` 以同一隻藍方模型、碎裂的多邊形路面、浮動碎屑與斜俯視鏡頭呈現最後 78 格。眼皮與表情隨曲面變形，片尾沒有使用圖片貼在鏡頭前。

- `eventide.py` 為入口，場景採右手座標，Y 軸向上。以秒控制動作，成片影格從 0 開始。`pace.py` 以 19 個時間點調整速度，將 51 秒加長版剪為 40 秒。開場 1.5 秒和片尾 4.55 秒保留原速。每格重新計算模型、粒子和運鏡。從主版時間 `t` 追查動作時，用 `scene(to51(t) + HEAD)`，其中 `HEAD` 是省略的三秒預跑。
- `ruins.py` 控制街區崩落。屋頂單片旋轉、下墜，斜切後的樓體分段滑開。主角、被吸走的碎片、攔截路徑和攝影機共用同一個空中座標 `ANCHOR`，因此換鏡後仍能辨認「蒼」的位置。
- `general.py` 依使用者提供的一張正面參考圖建模。側面、背面、步態和關節活動範圍由製作者推建。角色有獨立法輪、眼翼、齒列、黑袴、繃帶和右臂刀。斬擊軌跡取自抬刀時的刀尖座標。原參考圖未收入專案。
- `metro.py` 建立街景。OpenGL 3.3 先畫深度、倒影和場景，再合成粒子與鏡頭效果。額心和眼睛分別由模型與片段著色器控制。兩片果凍使用局部座標裁切、封口和兩組獨立變換。變形屬於程序動畫，沒有流體求解器。
- `slime.py` 的 `PG` 將點擴為四個頂點的三角形帶。雨絲、火星、碎片和氣浪共用此 Geometry Shader。[粒子關閉、開啟與放大差異](qa/geometry.jpg)由相同鏡位輸出。
- `soundmix.py` 合成環境與打擊音效，沿用本專案的 Sound 原創配樂 `score.wav`。主版 2,400 格。片尾節錄從第 2,127 格起共 273 格。30 秒版以主版的 4/3 倍速保留全部鏡頭，按最接近的原始影格取樣，音訊以相同倍率加速並維持音高。

## 重新製作

使用支援 OpenGL 3.3 和 4× MSAA 的 Windows 桌面環境。建議在副本執行，部分指令會重建同名輸出。製作時使用 Python 3.13、Intel UHD Graphics，FFmpeg 由 imageio-ffmpeg 提供。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B eventide.py --width 864 --still 0 0.63 0.85 8.24 13.01 19.56 23.04 30.82 32.23 34.04 39.95
.\.venv\Scripts\python.exe -B eventide.py --width 1920 --crf 17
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
| 主片、短版各 56 處與 4 處片尾節錄的 AAC 解碼取樣比對 | [sync.json](qa/sync.json) |

本機另有安裝 Node.js、Playwright 和 Edge 時，可用 `node qa/player_test.cjs --edge` 驗證離線播放器。此項測試不影響重建影片。

## 參考與改編

本片以《咒術迴戰》新宿決戰為靈感。雙方是自製的 3D 史萊姆，魔虛羅按提供的模型照片製作。有翼召喚獸沿用本專案的角狼。黑閃觸發額心復亮是為這段無對白動畫設計的表現方式。

- [集英社第 26 卷](https://books.shueisha.co.jp/items/contents.html?isbn=9784088838847)與[第 235 話攻防整理](https://manga-games.com/jujutsukaisen-jump-235/)供招式與先後順序參考。領域攻防合併成兩輪。
- [「新宿決戰」全彩](https://www.youtube.com/watch?v=dTOT3K7aqD0)為指定參考影片。成片及封裝不含該影片的影格、音樂或音效。
- 街景取材自 [GO TOKYO 的新宿介紹](https://www.gotokyo.org/tc/destinations/western-tokyo/shinjuku/index.html)，街道配置另行設計。

[第 16 版](https://github.com/shawn0620/ICG/tree/b58c066136150c6686a8db722ab20cda4ffb77e1)保留上一版的街景、照明和鏡位。[第 15 版](https://github.com/shawn0620/ICG/tree/c177be65f88f37e45bcbeb2be2c921b55e4e68f5)和[第 11 版《餘暉》](https://github.com/shawn0620/ICG/tree/f23c09dc6ee65afce61b698f38085a9e8213fbc0)仍可取得。

51 秒加長版沿用[第 14 版《引界》](https://github.com/shawn0620/ICG/tree/55d7464a6e27ed81b29e46750240eb9116710398)的主片。若要重建加長版，請使用該版的程式。

[第 13 版《逆算》](https://github.com/shawn0620/ICG/tree/a2839c20caeac4083d762a7e86feff0e237876b5)與[第 12 版《新宿斷層》](https://github.com/shawn0620/ICG/tree/a2530c728a7dd32f77fb642aaa8e9d3d097136d5)仍可在 GitHub 查看。
