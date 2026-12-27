# 新宿決戰 ｜ 史萊姆版 V18

[下載 40 秒成片](https://github.com/shawn0620/ICG/raw/refs/heads/main/SlimeDuel.mp4)　·　[查看 13 段剪輯表](cuts.json)　·　[渲染檢查紀錄](qa/final.json)

開場從白髮史萊姆發射紫開始，沿街道追到高架橋，穿過領域的斬線，最後在兩座大樓間引爆。全片彩色、無字，1920 × 1080，60 fps，雙聲道。

![從開場到紅藍交會的 24 個實際畫面](qa/frames.jpg)

## 時間軸

| 片中秒數 | 動作 | 3D 分鏡 |
| --- | --- | --- |
| 0–10 | 紫貫穿樓群，兩邊在路口交手，撞向高樓 | [opening.py](opening.py) |
| 10–18 | 雙方結印，神龕張口，衝破交錯的斬線 | [voidfight.py](voidfight.py) |
| 18–24 | 蒼拉近距離，赫折返，黑閃後法輪現身 | [rematch.py](rematch.py) |
| 24–32 | 魔虛羅追過高架，沿著玻璃帷幕往上打 | [guardian.py](guardian.py) |
| 32–40 | 空中夾擊，赫升空與蒼交會，爆炸收尾 | [zenith.py](zenith.py) |

選段依據是[參考動畫](https://www.youtube.com/watch?v=dTOT3K7aqD0)的本機版本。剪輯表按每秒 30 幀記錄原片位置，按每秒 60 幀記錄輸出位置，從 0 起算，區間包含起點並排除終點。選取的 1,200 幀維持原速，兩個原片時間點之間的半幀也由 3D 場景直接算出。

角色保留史萊姆的輪廓，用蓄力壓縮、側鰭撞擊與光印轉譯人類的拳腳和手勢。V18 沿用角色模型與繪圖元件，重新編排動作、攝影機和特效。公開成片的 2,400 幀由程式渲染，音效含 [88 個同步點](qa/sfx.json)。原片畫面、原音與左右對照片均未收錄。

## 重建

測試環境為 Windows、Python 3.13 和支援 OpenGL 3.3 的顯示卡。請在專案根目錄以 PowerShell 執行。重建無需參考影片。

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B edit.py
.\.venv\Scripts\python.exe -B shoot.py
.\.venv\Scripts\python.exe -B effects.py
.\.venv\Scripts\python.exe -B finish.py
```

- [edit.py](edit.py) 匯出剪輯表。[stage.py](stage.py) 處理街景、鏡頭震動、深度描邊、景深與光影。
- [shoot.py](shoot.py) 預設產生全片影像 `visual.mp4`。若要快速檢查構圖，可執行 `python -B shoot.py --width 480 --sample 1086 1521 2244 2957 --out proof.jpg`，數字採原片幀號。
- [effects.py](effects.py) 合成 48 kHz 音效。[finish.py](finish.py) 合成影片與音效並驗證每幀時間戳、解碼結果和音訊長度。命令會覆寫同名輸出。
- [上一版專案](https://github.com/shawn0620/ICG/tree/395877b2248ae8399ad1d5f7e42592fb2f2a47a0) 留作版本紀錄。
