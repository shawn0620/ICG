# 星果 · Starfruit

小紅龍想摘一顆果子。雪貂眨了眨眼，在牠面前搶先伸了爪。兩隻一路追到湖心，一口龍焰撞碎冰盾，星果也飛了出去。

第三版為 30 秒的原創 3D 動畫。1920 × 1080、每秒 60 幀、48 kHz 立體聲。以 Python、NumPy、ModernGL 和 GLSL 繪製，再用 FFmpeg 合成 H.264 與 AAC。

[下載第三版成片](https://github.com/shawn0620/ICG/raw/refs/heads/main/Starfruit.mp4)　·　[看左右同步比較](https://github.com/shawn0620/ICG/raw/refs/heads/main/qa/compare.mp4)　·　[圖文技術報告](Starfruit-public.pdf)

![紅龍和雪貂的追逐、交鋒與和好](qa/film.jpg)

### 三個版本

| 版本 | 成片 | 觀察重點 |
| --- | --- | --- |
| 第三版 | [1080p60](Starfruit.mp4) | 6.60 秒雪貂眨單眼，20.77 秒星果落水，28.50 秒兩隻分享星果 |
| 第二版 | [900p30](versions/v2/Starfruit-v2.mp4) | 火焰碰盾、碎冰和雙向擊飛 |
| 第一版 | [初版與程式](https://github.com/shawn0620/ICG/tree/f9ff04336c1bd12b373a67202d8fc25c3bd223e1) | 原始分鏡與角色造型 |

[第二、三版同秒對照](qa/compare.jpg)　·　[第一、二版同秒對照](versions/v2/qa/compare.jpg)　·　[幾何著色器開關對照](qa/geometry.jpg)

左右比較影片以左欄顯示第二版，右欄顯示第三版，聲音取自第三版。以下重建步驟都在本頁程式所在的目錄執行。

## 播放與重建

解壓後請在含 `starfruit.py` 的目錄執行。課程 ZIP 內是 `src`。測試環境使用 Windows、Python 3.13、Intel UHD Graphics 與 OpenGL 3.3 Core，驅動程式需支援幾何著色器、浮點色彩附件及 4 倍 MSAA。將產生約 30 秒的無聲中間檔 visual.mp4、分軌與混音檔及完整影片 Starfruit.mp4。重新執行時會覆寫同名輸出。

```powershell
python -m pip install -r requirements.txt
python starfruit.py --width 1920 --fps 60
python foley.py
python finish.py --audio-only
python finish.py
```

若要先看角色與關鍵動作，以下命令會在 qa 目錄產生靜幀，並輸出幾何著色器生成的三角形數和受影響的像素數。靜幀檔名以百分之一秒為單位。

```powershell
python starfruit.py --width 864 --qa --still 4.12 6.60 7.55 11.15 17.94 20.77 28.50
```

## 鏡頭和程式

| 片段 | 表演 | 程式位置 |
| --- | --- | --- |
| 0–7.86 秒 | 龍低頭盯果子、雪貂眨單眼、伸爪搶果 | starfruit.py 的 pet、fruit 和 animate |
| 7.86–13.37 秒 | 假動作、回望、俯衝落水、冰滑 | race、FOOT 和 flying_spray |
| 13.37–17.70 秒 | 吸氣、吐焰、火舌沿盾面散開 | firestorm 和 FRAG |
| 17.70–20.50 秒 | 盾片分離、雙方被推開，鏡頭追著果子走 | fracture_cells、break_ice 和 animate |
| 20.50–30 秒 | 水花、花苞、星果和解 | wavefield.py 的 solve、starfruit.py 的 lily |

- 角色用局部座標逐層帶動身體、頭部、耳朵與四肢。雪貂共有 61,300 束短毛。頂點著色器讓根部固定，毛尖跟著每秒更新 120 次的阻尼彈簧偏移。這是共用的風力與慣性模型，沒有逐根計算毛髮碰撞。龍角使用圓頂曲面，翅膜在 CPU 上細分成 48 × 24 格。
- `garden.py` 建立浮島、花、植被和瀑布。離屏繪製光源深度和鏡像相機，再畫主場景。水面會依局部波高變形，以斜率擾動倒影和程序湖床的折射方向。後製沿視線取樣陰影圖近似體積光。
- `wavefield.py` 以固定步長計算 160 × 160 網格的阻尼波動方程。第一層是局部波高與斜率，第二層是三維連續水幕，第三層是帶初速、重力與阻力的粒子。小波紋以估算的回落位置激發，沒有使用完整三維流體解算。
- `starfruit.py` 的 PV、PG、PF 分別處理粒子軌跡、點展開與外觀。PG 讀取 GL_POINTS，計算投影速度的方向和寬高比，逐個輸出四個頂點構成一條 triangle_strip，再結束該圖元。遠離鏡頭或沉到水面下的粒子可提前剔除。冰盾另以 32 塊擠出幾何製作，方便分開比較模型和粒子的貢獻。
- `score.wav` 沿用本課程專案先前以 Sound 生成的原創配樂。`foley.py` 合成音效，`finish.py` 在搶果、破冰和落水等事件前後調整音量並封裝。角色造型、場景和渲染程式在 Codex 協助下製作。技術依據為 ICG 2026 HW4 簡報第 2–10 頁與課堂講義，未匯入示範影片的影音畫格或角色模型。

## 驗證

完成影片並保留 mix.wav 後，依序執行。每個測試在失敗時會回傳非零退出碼，較小的診斷檔位於 qa 目錄。

```powershell
python wavefield.py
python check_movie.py Starfruit.mp4
python verify_motion.py
python verify_effects.py
python verify_sync.py
```

| 檔案 | 檢查項目 |
| --- | --- |
| final.json、film.jpg | 逐幀解碼、時間戳、解析度、音訊、凍結區段和 16 張截圖 |
| motion.json | 抓取距離、角色位置、盾片面積、衝擊停頓與反推 |
| geometry.json、geometry.jpg | 14 個時刻的 GPU 圖元查詢。圖片由左至右為關閉粒子、開啟粒子、差值放大兩倍 |
| mix.json、sync.json | 分軌音量、峰值、八段解碼音訊與原混音的時間差 |

## 重建對照與技術報告

影片與驗證輸出都在時，可在 Windows 上另裝 ReportLab 及 pypdf，然後產生同步比較和公開版說明。報告使用微軟正黑體及 Consolas 字型。

```powershell
python -m pip install reportlab pypdf
python compare_cuts.py versions/v2/Starfruit-v2.mp4
python make_report.py --public-only
```

公開版不含組員個資、實際討論或課程繳交資料。若需在本機產生含組員資料的作業包，可把 report_example.json 複製為 report_data.json，按實際情況填寫。執行 python make_report.py 和 python package_hw4.py --draft 產生草稿。正式包只在核對資訊並設置 confirmed 為 true 後產生，命令為 python package_hw4.py --group 加正式組號。提交資料請保留在本機。
