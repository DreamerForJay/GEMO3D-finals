# 1213 會議後實驗（在學校電腦執行）

先 `cd ~/Desktop/GEMO3D-finals && git pull`（實際路徑以機器為準）。跑完把各輸出資料夾與終端機訊息傳回。

## A. 關閉 tight-fit 的 KITTI AP 重跑（最重要）
```
TIGHTFIT=0 TAG=no_tightfit bash "$PWD/kitti_new_inference/run_kitti_val.sh" 2>&1 | tee run_no_tightfit.log
```
依 RESULTS.md 2026-12-06 的分階段診斷，放大發生在自由 tight-fit；此次驗證關閉後 AP 是否回復。尚未執行。

## B. 全 KITTI 坡度／俯仰分佈與 worst case
```
python3 experiments_1213/kitti_slope_stats.py --kitti_root ~/KITTI_ROOT --out slope_out
```
有 training/velodyne 就用光達，否則退回用車輛標註（summary.txt 的 sources 會標明）。合成點雲測試可還原設定坡度；真實資料未測。worst 清單要逐張看原圖。

## C. 用爬坡隊自車道線畫地平線（動機圖候選）
在 lane-width-road-elevation 目錄（CLRNet 依其 docs/integration.md 安裝）：
```
uv run --no-sync python ~/Desktop/GEMO3D-finals/experiments_1213/horizon_lane_check.py --kitti_root ~/KITTI_ROOT --ids 005210 002907 --out horizon_out
```
ids 換成 B 的 worst 清單。尚未測試；報錯請貼回。

## D. 反應時間上界（不需資料）
```
python3 experiments_1213/response_time_bound.py
```
假設：實際 43 m、駕駛反應 1.5 s、減速度 7 m/s²（皆可改）。36／50／70 km/h 得 2.09／0.60／−0.68 s。
注意：「50 m 誤估」來自地面平面法的俯仰誤差，不是 GEMO3D 框高深度的實測誤差。
