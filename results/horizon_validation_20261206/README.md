# 跨資料集俯仰角驗證：執行規格與會議話術

## 重點摘要

- 已完成 OpenCV 四點量測工具、Excel 自動統計模板、幾何誤差驗證及條件式話術。
- 本次交付是量測與驗證流程，不宣稱已完成跨資料集主因確認。舊網頁的自動候選結果仍需人工審核。
- A1「學姊原始訓練資料」來源仍待核實。現有 2026-11-29 CARLA 是新生成控制資料，只可當方法驗證組；不能冒稱訓練集。
- 單張道路影像不能證明道路絕對水平，也不能分離安裝角、動態車身姿態和道路坡度。應輔以 CARLA map/pose、KITTI raw OXTS／LiDAR 地面資訊。

## 先備資料與取樣

1. A1/A2：從經交接清單確認的原始 CARLA 訓練集選 3–5 張，不同位置且直路；保留 image、逐張 calib、meta、生成腳本及 checksum。先確認 camera 相對 world 與 road 的姿態，不能只看 mount pitch=0。
2. B1/B2：KITTI training/image_2 與同名 calib 已在本機。先選 5–10 張無明顯坡／彎、左右平行線可辨識的候選，不稱「已證明完全平坦」。至少涵蓋不同 calibration 組，不能把相同內參直接當同一 drive。
3. 每張獨立讀 P2：fy=第6值，cy=第7值。影像若 resize/crop，內參與點座標必須一起變換；工具只縮放顯示，儲存原圖座標。
4. 先決定入選規則，不依角度或誤差大小挑圖。每張由兩人各點三次，記錄排除原因、標定組、重複量測變異。每張影像先平均，再做跨影像統計，不能把重點六次當六張獨立樣本。
5. 主比較只用 CARLA 0°基準；−10/−5/+5/+10°屬方法驗證，不能混進基準平均。

## 幾何定義與公式修正

上仰為正、影像 y 向下。近似零 roll、平行道路線且相機已校正時：

`q=(v_h-c_y)/f_y`，`pitch=atan(q)`；保留 `v_h/H` 供視覺比較，但它未消除焦距和光心差異。

兩條同方向平行線只決定一個滅點，不能單獨決定完整地平線。將其畫成水平線額外假設 roll≈0；有 roll 時應用至少兩個路面方向的滅點求消失線 `l`，利用 `n ∝ Kᵀ l` 估路面法向量。遠離前方的滅點亦需檢查方向與數值穩定性。

令 `Z` 為相機投影到路面的水平前向距離、`h` 為垂直離地高度、`theta` 為實際俯仰角：

`alpha = atan(h/Z)`

`(v_obj-c_y)/f_y = tan(alpha + theta)`

若演算法使用 `theta_assumed`，則：

`Z_est = h / tan(alpha + theta - theta_assumed)`

`bias = Z_est - Z`。

已知像素且要做正確校正時才是 `Z_corrected = h/tan(atan((v_obj-c_y)/f_y)-theta)`。規格書將這個校正式稱為 uncalibrated 容易混淆；也不能把帶符號的 theta 換成絕對角差。若假設角度等於 CARLA 基準，用 `delta=theta_KITTI-theta_CARLA`。

分母為零或交點不在前方地面時標記無效，不把負距離計入平均。1.65 m 僅為可修改的高度假設，須核對各資料來源。上述是理想地面接觸點模型的敏感度，不等同 GEMO3D 的實測誤差，也不同於 KITTI 相機光軸 Z。GEMO3D 還使用框、尺寸與其他補償。

## 工具使用

依賴：`python -m pip install numpy opencv-python`（桌面 GUI 版，不能只有 headless）。本機可使用 `/home/e114/anaconda3/envs/mono3d/bin/python`。

在本專案根目錄執行：

```bash
python tools/horizon_validation/measure.py /home/e114/KITTI_ROOT/training/image_2/001350.png --dataset KITTI --out measurements
python tools/horizon_validation/measure.py /path/to/image_2 --dataset CARLA --calib-dir /path/to/calib --out measurements
python tools/horizon_validation/measure.py /path/to/image.png --dataset KITTI --fy 721.5377 --cy 172.854 --height 1.65 --assumed-pitch 0 --out measurements
```

左線近／遠各一點，再右線近／遠各一點。紅虛線是地平線，綠虛線是光心。右鍵復原、r 清除、s 保存、n 下一張、q 離開；n/q 不自動保存未完成標註。無 calibration 時終端要求 fy/cy。

完成四點即印 v_h、v_h/H、角度與 20/40/60 m 的理論帶符號誤差。s 另存原尺寸 PNG、四點與 checksum JSON、measurements.csv 及 summary.json（分組 n、平均與樣本標準差）。目前 CSV 統計包含所有已存影像，不等於已審核集合；請只把審核後資料填入 Excel 並以 K=1 納入。

Excel：outputs/horizon_20261206/俯仰角量測模板.xlsx。CARLA 五列、KITTI 十列；填黃色欄，保留原始值，會自算 q、比例、角度、平均與 n−1 標準差及有號／絕對落差。n=0 或 1 不會冒出虛假標準差。不可混入不同 pitch 控制組。

無視窗重放：`--points four_points.json`，內容是 `[[x1,y1],[x2,y2],[x3,y3],[x4,y4]]`。只支援單張。不會擅自以自動候選線代替人工確認。

## 結論門檻與下一步

≥1°與<0.3°是本專案事前設定的分流門檻，不是通用物理定律。0.3–1°保留不確定類別。樣本平均落差小但誤差區間很大，不能稱排除；需重複點選、不同影像／標定組和獨立道路證據。即使0.3°也可能造成遠距離明顯偏差，應看 sensitivity.csv。

證明主要因果來源需要在同一批影像中，固定偵測、尺寸、內參與其他設定，只替換未校正／已知角度校正／估計角度校正，逐距離比較帶符號誤差與 MAE、失敗率及覆蓋率；在獨立資料上重現改善。LES 輸出的究竟是坡度或相機相對路面角，仍須讀俊翔組報告確認。

## 12/6 會議話術模板

### 情境 A：落差至少 1°且大於量測不確定度

「我們依固定選樣規則，量了 CARLA __ 張與 KITTI __ 張。平均相對道路俯仰角分別為 __±__° 與 __±__°，KITTI 減 CARLA 為 __°，絕對差 __°。這支持兩組資料存在姿態差異。以高度 __ m 的地面投影模型估算，30／50 m 理論偏差為 __／__ m，顯示此因素值得優先處理。目前還不能單憑地平線證明它是主要誤差來源；下一步先在同批影像用已知角度校正，確認誤差降低多少，再接 LES 的估角輸出做動態校正。」

若後續控制實驗確實完成，可追加：「固定其他設定後，MAE 由 __ 降至 __ m，獨立測試也有 __ 改善，因此俯仰差異是已驗證的重要來源。」未做前不要填寫或宣稱主因。

### 情境 B：落差小於 0.3°且量測精度足以辨別

「目前在已審核的平直道路樣本中，兩組平均差 __°，不支持存在大的靜態相對姿態差。因為單張影像仍混有動態俯仰和道路坡度，我們尚不能完全排除安裝角。建議暫緩大規模 LES 整合，先做同設定 KITTI 推論、逐張 P2 與 resize/crop 核對、尺寸先驗和域偏移排查；若連續序列出現角度變化與誤差同步，再針對動態俯仰投入。」

### 中間或不確定情境

「平均差在0.3–1°，或量測變異仍跨越決策門檻，現在不能定案。先增加標定組、道路證據與重複點選，再以校正前後實驗決定優先順序。」

名詞：Horizon 地平線；Vanishing point 滅點；Pitch 俯仰角；Roll 側傾角；Bias 預測減真值；MAE 平均絕對誤差；SD 樣本標準差（不是平均值的信賴區間）；Overtake 超車；Oncoming 對向接近。

## 參考與證據邊界

- KITTI 官方資料與標定：https://www.cvlibs.net/datasets/kitti/raw_data.php?type=calibration
- OpenCV 針孔相機與校正：https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html
- 本文誤差式由上述坐標定義直接旋轉投影推導；測試以獨立三維旋轉計算核對。
- 既有原始素材路徑與 hash 見 input_inventory.json；未上傳完整資料集。現有新生成 CARLA 不是已確認的學姊訓練來源。KITTI 候選未在本輪重新完成人工平坦性審查。
