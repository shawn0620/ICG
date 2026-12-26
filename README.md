# 星果  /  Starfruit

[下載 30 秒成片（MP4）](https://github.com/shawn0620/ICG/raw/refs/heads/main/Starfruit.mp4) · [幾何著色器效果對照](qa/geometry.jpg)

![星果的十六個動畫鏡頭](qa/film.jpg)

30 秒的原創 3D 試片。小紅龍瞄上了一顆星果，雪貂搶先把它帶走。火焰和冰盾在湖面相撞，星果落水，開出一朵能結出更多星果的花。

## 播放與重建

隨附成片 Starfruit.mp4。畫面為 1600 × 900，30 fps，立體聲音效由 foley.py 以 NumPy 合成，沒有背景配樂。

以 Windows Python 3.13、Intel UHD Graphics 和 OpenGL 3.3 Core 測試。需要支援浮點色彩附件、幾何著色器和 4 倍 MSAA 的顯示驅動。解壓縮後在此資料夾依序執行以下命令。最後兩步會更新 qa 資料夾中的技術驗證與成片預覽。

```powershell
python -m pip install -r requirements.txt
python starfruit.py --width 1600 --fps 30
python foley.py
python finish.py
python verify_effects.py
python check_movie.py Starfruit.mp4
```

只看幾個姿勢可執行 `python starfruit.py --width 800 --still 3.7 7.59 9.25 17.84 22.75 28.7`。

## 鏡頭與動畫

| 秒數 | 畫面 |
| --- | --- |
| 0–5.45 | 在樹樁上方繞拍星果。小龍靠近、聞一聞、伸爪。 |
| 5.45–7.86 | 雪貂探頭、伸手，星果從眼前畫弧，隨牠轉身離開。 |
| 7.86–13.37 | 從側面跟拍切到斜前方，紅龍振翅，雪貂沿湖面跳躍。 |
| 13.37–17.58 | 小龍仰頭吸氣，火焰從嘴邊捲出，雪貂豎起冰盾。 |
| 17.58–20.5 | 碎冰與火星沿拋物線散落，鏡頭追著星果落水。 |
| 20.5–26.73 | 從水面升高，三層花瓣依序展開，小星果飛散。 |
| 26.73–30 | 兩隻小獸靠在一起，共享最後一顆星果。 |

## OpenGL 實作

- starfruit.py 中 geometry 建立參數曲面、稜晶和石塊。Rig.joint 組合局部變換。pet 把頭、四肢、翅膀和尾巴分別定位，眼睛的反光與虹膜用局部座標計算。
- Render.frame 先繪製光源深度圖，再用鏡射相機畫水面上方的物件。主畫面以波紋擾動倒影取樣，動態光跟著星果、火焰與冰盾移動。最後按景深選擇不同細節層級並處理發光區域。
- 幾何著色器 PG 接收世界空間的點，在裁切空間依半徑、角度、長寬比展開成四個頂點的三角帶。PF 計算星芒、水珠、流光和氣焰的亮度。粒子保留深度測試，關閉深度寫入後加色混合。
- verify_effects.py 在同一時間、鏡位和解析度下開關粒子通道，用 OpenGL 查詢輸出圖元數，計算任一色彩通道變化超過 8 的像素。qa/geometry.jpg 由左至右為關閉、開啟、差異放大。qa/geometry.json 保留十四個時刻的數據。
- qa/film.jpg 為成片解碼後的十六個鏡頭，qa/final.json 記錄音訊與影格檢查。手繪概念圖及外部動畫片段均未嵌入。
