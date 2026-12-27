# 新宿決戰 ｜ 四段攻防 · V19

[觀看 40 秒成片](https://github.com/shawn0620/ICG/raw/refs/heads/main/SlimeDuel.mp4)　·　[分鏡時間表](cuts.json)　·　[檢查紀錄](qa/final.json)

全片採用 Q 版人形、無字彩色 3D 動畫。1920 × 1080，每秒 60 幀，48 kHz 雙聲道。人物、場景、術式與破壞效果都由程式渲染，音軌由 [79 個擬音時間點](qa/sfx.json) 合成。

## 四段戰鬥

| 秒數 | 畫面 | 動作與攝影 |
| --- | --- | --- |
| 0–9.53 | 第一發虛式紫 | [紫貫穿兩排樓群](breach19.py)，[宿儺擋下衝擊](opening.py)，雙腳劃開屋頂，煙霧散去後露出斷臂。 |
| 9.53–21.17 | 領域對決 | [兩人同時展開領域](contact.py)。斬線之間，宿儺出腳、五條反打、宿儺格擋。反擊打穿領域，落回街面。 |
| 21.17–32.40 | 魔虛羅與顎吐 | [法輪轉動](assault.py)，兩隻式神從影中現身。[顎吐](agito.py)正面壓制，[魔虛羅](general.py)從側面追斬。五條用蒼反制，再把蒼留在高空。 |
| 32.40–40 | 最後一發虛式紫 | [五條將赫送上空中](zenith.py)，攔截魔虛羅，讓小顆的赫與先前的大顆蒼合流，引爆紫。 |

![依播放順序擷取的 32 個畫面，每兩排對應一段戰鬥](qa/frames.jpg)

## 動作與圖學

- 參考素材是使用者提供的[原片](https://www.youtube.com/watch?v=dTOT3K7aqD0)與角色圖。選取近戰、結印、夾擊和空中攔截動作，按四段因果重新編排。開場原片由城市直接切到近身戰，這裡加拍了完整接招。專案不含原片影像與原音。
- [角色骨架](fighters.py) 以腰部為根節點，使用局部座標、手肘和膝蓋彎曲控制、拳面與手掌定位。宿儺穿無袖衣，黑色臂紋畫在皮膚材質上。顎吐的角、面甲、肩毛、蛇尾與虎紋分開建模。
- [渲染管線](slime.py) 與 [場景](stage.py) 使用 ModernGL、透視投影、深度測試、陰影貼圖、實例繪製、景深和輪廓描邊。[赫與蒼](power.py) 皆使用球體網格。外推與內吸的碎石軌跡呈現不同的力向。
- [分鏡](edit.py) 每秒以 30 個時間單位描述，每半個單位直接重算一次動作和相機。輸出幀號從 0 起，時間區間包含起點並排除終點。

## 重建

已測試 Windows、Python 3.13 與支援 OpenGL 3.3 的顯示卡。請在專案目錄執行下列 PowerShell 命令，輸出會覆寫同名檔案。無需下載參考影片。

```powershell
py -3.13 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -B edit.py
& $py -B effects.py
& $py -B shoot.py --start 0    --end 572  --out qa/a.mp4
& $py -B shoot.py --start 572  --end 1270 --out qa/b.mp4
& $py -B shoot.py --start 1270 --end 1944 --out qa/c.mp4
& $py -B shoot.py --start 1944 --end 2400 --out qa/d.mp4
& $py -B finish.py --segments
```

只想試拍時，可執行 `python -B shoot.py --width 480 --sample 159 480 800 1144 --out proof.jpg`。四個數字為各場一個時間點。執行 `python -B finish.py --verify-only` 可核對現有成片、音效與逐幀時間。

[上一版 V18](https://github.com/shawn0620/ICG/tree/29a70236b82126f8a28c6bdfdbc947c82edc0f7a) 保留了史萊姆造型與原先剪輯。
