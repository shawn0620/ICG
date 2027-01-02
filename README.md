# HW4 定稿 · 搶金蛋 V11

紅藍兩隻史萊姆同時衝向金蛋。相撞後，金蛋落在紅色的皇冠上。藍色趁時間停止時奪走金蛋，紅色隨即展開反擊。

**40 秒 · 1280 × 720 · 30 fps · OpenGL 3D 動畫**

[原始碼與執行說明](HW4/GoldenEgg-V11/) · [40 秒完整影片](https://github.com/shawn0620/ICG/releases/download/golden-egg-v11/GoldenEgg_v11.mp4) · [13 秒開場](https://github.com/shawn0620/ICG/releases/download/golden-egg-v11/GoldenEgg_v11-opening.mp4) · [完整專案 ZIP](https://github.com/shawn0620/ICG/releases/download/golden-egg-v11/GoldenEgg_v11-source.zip)

[組員原始場景](HW4/SlimeDuel-Fight/) · [定稿發行頁](https://github.com/shawn0620/ICG/releases/tag/golden-egg-v11)

---

# 史萊姆魔法大戰・餘暉 V11+

**35 秒 · OpenGL 3D 動畫 · 1920 × 1080 · 60 fps**

[下載完整原片](https://github.com/shawn0620/ICG/releases/download/aurora-v11-plus/SlimeDuel.mp4)　·　[下載離線專案 ZIP](https://github.com/shawn0620/ICG/releases/download/aurora-v11-plus/SlimeDuel-AuroraPlus-project.zip)　·　[原版 V11](versions/v11/)

![烈焰火龍對上雪狼，兩位魔法師輪流把交會點推到對手面前](qa/angles.jpg)

| 片段 | 正片時間 | 動作 |
| --- | --- | --- |
| [火龍穿環](https://github.com/shawn0620/ICG/raw/refs/heads/main/Dragon.mp4) | 01.60–05.60 | 火龍破陣，直撲水環 |
| [蓄氣與吐氣](https://github.com/shawn0620/ICG/raw/refs/heads/main/Breath.mp4) | 14.25–18.80 | 楓葉落水，白霧凝成水刃 |
| [水刃擦身](https://github.com/shawn0620/ICG/raw/refs/heads/main/Graze.mp4) | 20.25–29.50 | 紅收身躲過水刃，回頭反攻 |
| [火龍與雪狼對轟](https://github.com/shawn0620/ICG/raw/refs/heads/main/Clash.mp4) | 23.30–30.30 | 紅連推兩次，藍扳回局勢，最後引爆湖心 |

## 離線播放

解壓上方的離線專案 ZIP，在 `SlimeDuel_AuroraPlus` 內開啟 `storyboard.html`，即可逐格檢視 30 段分鏡。若用 Git 複製本專案，請安裝 Git LFS 並執行 `git lfs pull` 取得原片。也可以直接把上方的 `SlimeDuel.mp4` 下載到 `storyboard.html` 旁。

本片沿用 V11 的鏡頭，水刃擦身多留一秒，最後的對轟多留四秒。火龍一出法陣便貼著湖面高速直衝，穿過水環後保持原來的速度飛向山壁。藍蓄氣時，一側嘴角持續吐出白霧，直到水刃發射。

紅閃過水刃後，鏡頭接回劈雲、狂笑和反攻。兩隻史萊姆在湖心對轟時，水流的浪尖短暫凝成雪狼，呼應對面原有的火龍。

**完整版 19.10–19.53 秒有快速明暗變化。** 單看 Graze.mp4 可跳過這一段。解壓後開啟 storyboard.html，點第 19 到 21 段可分別看三個角度。點第 24 到 27 段可重看兩邊先後發力。左右方向鍵逐格移動。

| 時間 | 動作 |
| --- | --- |
| 20.92–21.32 秒 | 水刃瞄準紅的身體中央。紅等到刃光逼近才往左上閃。 |
| 21.32–21.63 秒 | 鏡頭從水刃那一側拍向紅。紅收起身體右下緣，讓刃口擦身而過。 |
| 21.63–22.00 秒 | 紅的眼睛和水刃同框。眼睛維持正常大小，紅驚訝地抬眉，嘴巴張成小圓形。刃口通過後，身體回彈。 |
| 22.00–23.48 秒 | 鏡頭拉開，水刃劈開雲海，紅抬頭大笑。 |
| 23.48–25.17 秒 | 火龍和雪狼成形，兩道龍捲在 24.70 秒撞上。 |
| 25.17–26.85 秒 | 紅咧嘴一笑，壓身連推兩次，火龍逼近藍的臉。 |
| 26.85–28.60 秒 | 藍頂住衝擊，借回彈反推。紅被逼退，在水面上煞住。 |
| 28.60–29.39 秒 | 紅再衝，雙方在湖心僵持。火星與水珠向內收，音量驟降後核心爆裂。 |

雙方同框時，攻方前傾，守方被壓扁後滑退。火焰聲從左往右，水流聲從右往左，跟隨畫面中的攻勢。交會點放慢時，水花、火焰與電弧沿著各自的軌跡繼續移動。

## 重建

使用 Windows、Python 3.13、支援 OpenGL 3.3 的顯示卡。完整重建可在專案副本中執行，輸出會取代同名檔案。FFmpeg 隨 imageio-ffmpeg 安裝。

```powershell
py -3.13 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -B slime.py
& $py -B foley.py
& $py -B finish.py --audio-only
& $py -B graze_audio.py
& $py -B master.py
```

- `slime.py` 以 60 fps 對連續時間取樣，使用同一份角色座標、鏡頭與法線資料。特寫鏡頭跟隨眼睛和臉頰，保留實際的水刃網格和眼中的弧形反射。頂點著色器沿水刃切面的法線收起凝膠下緣，並用位移梯度修正法線，讓反光跟著表面移動。幾何著色器將粒子展成三角帶。水面另有鏡射、陰影和深度取樣。
- `foam.py` 產生雪狼頭部和鬃毛的曲面，`vortex.py` 讓它沿浪尖移動與消散。
- 交付版沿用 V11 的原始畫面與配樂。若旁邊有同版的 `../SlimeDuel_Aurora/visual.mp4`，可將上方 `slime.py` 這一步改成 `smart.py`，重算開場火龍、藍的吐氣、紅躲水刃和湖心對轟，其餘沿用已編碼影格。直接跑 `slime.py` 可獨立重建整部，編碼分段與顯卡差異可能讓位元組不同。
- `foley.py` 與 `finish.py --audio-only` 重建 V11 的擬音及 30 秒混音。`graze_audio.py` 重排擦身聲，並透過 `timing.py` 與畫面共用對轟的時間曲線。配樂為 V11 既有的 Sound 原創音軌 `score.wav`。
- `master.py` 合成雙聲道 AAC、輸出四段預覽、更新縮圖及 [驗證結果](qa/verified.json)。只驗證現有影片可執行 `python -B master.py --verify-only`。
