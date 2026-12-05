# 滅點／地平線量測：CARLA vs KITTI 相機俯仰角（2026-12-06）

## 先看重點

1. 新增 `measure_horizon_vp.py`：在 CARLA 與 KITTI 影像上各點選左右車道線（每條 2 點），用齊次座標求滅點（VP），畫出地平線，並輸出：
   - 地平線 Y 座標（px）
   - 相對高度 % = Y / H × 100
   - 用 calib P2 換算的 pitch
2. **公式與正負號已驗證**：CARLA pitch_oncoming_20261129_v1 五個角度的 000000 影像，估計值與 meta 真值相差都不超過 ±0.05°（見 `validation.txt`）。
3. **參考量測**（單張）：
   - CARLA p00/000000：Y = 173.0 px（46.13%），pitch = +0.01°（meta 真值 0°）
   - KITTI 001350：Y = 169.3 px（45.15%），pitch = −0.28°
   - 差值：ΔY = −3.7 px，Δ = −0.97 個百分點，Δpitch = −0.29°

   兩者的 fy=721.54、cy=172.85 相同，所以 Y 與 % 可以直接比較。

## 怎麼開、怎麼點

```bash
cd /home/e114/Desktop/GEMO3D-finals
MPLCONFIGDIR=/tmp/gemo3d-mpl /home/e114/anaconda3/envs/mono3d/bin/python measure_horizon_vp.py \
  --carla /home/e114/KITTI_ROOT/pitch_oncoming_20261129_v1/p00/KITTIDataset_Carla/training/image_2/000000.png \
  --kitti /home/e114/KITTI_ROOT/training/image_2/001350.png \
  --out results/horizon_vp_<日期>
```

- 視窗分左右兩邊：左邊是 CARLA，右邊是 KITTI。每張圖依序點 4 下：
  - 前 2 點在**左車道線**上（藍）
  - 後 2 點在**右車道線**上（紅）
  - 兩點盡量一近一遠。
- 右鍵：復原上一點。`r`：清除滑鼠所在那張圖的點。`s`：存檔。`q`：離開。關閉視窗時，若有尚未存檔的點選會自動存一次。
- 預設會從 `../calib/<id>.txt` 讀取 P2 的 fy、cy；CARLA 另外讀 `../meta/<id>.json` 的 `camera.mount_rpy[1]` 當作 pitch 真值。也可以用 `--carla-calib`、`--kitti-calib` 指定。
- 重放、複核（不開視窗）：
  ```bash
  ... measure_horizon_vp.py --points results/horizon_vp_20261206/points.json --no-gui --out <輸出資料夾>
  ```
- 驗證：`python test_measure_horizon_vp.py`

## 檔案

| 檔案 | 內容 |
|---|---|
| horizon_compare_zh.png | 簡報用的左右對照圖（dpi 200）：綠線＝地平線、黃星＝VP、灰點線＝主點 cy |
| horizon_measurements.csv | 每張影像的 VP、Y、%、fy、cy、估計 pitch、真值與誤差、點選座標 |
| points.json | 點選座標，可以用 `--points` 重放 |
| sources.json | 影像、calib、meta 的 SHA256 |
| validation.txt | 單元測試，以及 CARLA 五角度與 meta 的比對結果 |

## 定義

- `pitch_up = atan((Y_vp − cy) / fy)`：相機**往上抬為正**，與 CARLA rotation.pitch、meta mount_rpy[1] 同號。地平線落在主點下方，代表相機往上看。
- 跨資料集比較時以 **Δpitch** 為準。影像高度或 cy 不同時，% 只能當直觀參考。

## 限制

- **參考點的來源**：參考量測的點是用 Hough 線段偵測取得，再經人工目視確認，不是使用者親手點選的。
  - 線段是路緣、護欄、車道邊線這類與道路方向平行的直線，它們在 3D 中彼此平行，所以會交在同一個 VP。
  - KITTI 左線取自車道邊線，右線取自護欄。
- **CARLA 驗證不是盲測**：驗證時用真值遮掉了地平線以上的區域，所以它驗證的是公式和正負號，不是盲測精度。
- **只量了單張**：KITTI 只量了 001350 一張，而且只是單一時刻。−0.28° 包含車輛的動態俯仰、路面坡度和點選誤差，**不能直接當成 KITTI 的固定安裝角**。要下結論，需要取多張平坦直線路段的統計（平均 ± 標準差）。
- **前提**：滅點法要求路面平坦、車道線筆直。彎道、坡道或車道線不平行時，結果不成立。
- 本次沒有更動任何推論、模型或既有成果。
