# KITTI 新推論 — 執行說明（2026-12-06 依第一次實跑修正）

**目的**：用現行 GEMO3D 在 KITTI 驗證集重新推論，用官方 kitti_eval 算 AP3D / APBEV（Car, Easy/Moderate/Hard）。

## 第一次實跑發現的問題（已在 run_kitti_val.sh 修正）
| 問題 | 實際情況 | 現在的處理 |
|---|---|---|
| GEMO3D 資料夾 | 在 `~/Documents/GEMO3D`，沒有 `~/Desktop/GEMO3D` | 自動偵測兩處，可用 `GEMO_DIR=` 覆寫 |
| conda 環境 | 沒有 `gemo3d`，用 `mono3d`（torch 2.6.0+cu124） | 自動找 `~/anaconda3/envs/{gemo3d,mono3d}/bin/python`，可用 `PY=` 覆寫 |
| 權重位置 | YOLO：`~/Desktop/mono3d/yolo11n.pt`；EgoNet：`~/Desktop/mono3d/weights/egonet` | 自動偵測，可覆寫 |
| 評估呼叫 | `$EVAL_BIN label_2 pred` 與 eval_kitti 用法不符 | 改為 `results/<name>/data` 軟連結後 `./evaluate_object <name> val` |
| **補償模型** | 第一次用的 `14_1.65_skoda_superb.pkl` 載入時顯示 `angle_depth_error_additive_legacy`，**是舊版加法補償，不是 Rank-1** | 預設改找 `*rank_ratio*.pkl`（sedan）；找不到就停止；要用舊模型必須明講 `ALLOW_LEGACY=1`，並在結尾警告 |
| val.txt 張數 | 3770 行含 1 空行（實際 3769 張） | 改用 `grep -c .` 計數 |

## 第一次結果（記錄在 `results/kitti_new_20261206_1023/`）
AP3D 0.01／0.01／0.01、APBEV 0.02／0.01／0.01（%）；預測深度中位數約為 GT 的 1.57 倍。**該次用的是舊版加法補償，不是 Rank-1 設定**，因此不能代表 Rank-1 方法在 KITTI 的結果。

## 重跑步驟
1. `cd ~/Documents/GEMO3D-finals && git pull`（資料夾位置依你的機器）
2. 先確認 Rank-1 模型存在：`find ~ -name "*rank_ratio*.pkl"`。找不到就問杰倫（README 範例名稱為 `sed_rank_ratio_linear_model.pkl`）。若路徑特殊：`export COMP_MODEL=/path/to/sed_rank_ratio_linear_model.pkl`
3. `bash kitti_new_inference/run_kitti_val.sh 2>&1 | tee run.log`
4. 結尾會依序印出：實際載入的補償模型型別、AP3D／APBEV、**逐階段深度診斷**（`diagnose_stages.py`）。
5. 把 `~/eval_kitti/build/results/kitti_new_日期時間/` 裡的 `ap_summary.txt`、`diagnose_stages.txt`、`pred_meta.csv`、`infer.log`、`weights_sha256.txt` 與 `run.log` 帶回。

## 看診斷輸出的方法（找尺度偏差在哪一階段）
- 針孔 `z_est/GT` 已經偏大 → 問題在框高、車高假設 H 或相機內參，與補償無關。
- `z_est/GT` 接近 1、補償後 `z_pre_fb/GT` 變大 → 補償模型（含 CARLA 相機設定不適用於 KITTI）。
- `z_pre_fb/GT` 正常、`z_final/GT` 變大 → tight-fit 最佳化階段。
- `--height_m` 是「車輛高度 H」（`z_est = fy·H / 框高`），不是相機高度。

## 注意
- 結果好壞照實回傳，不要為了 AP 調參。
- Ego-Net 權重以 KITTI 標註訓練，結果需註明；只在 val 切分上報告。
- 腳本已用合成資料驗證 `diagnose_stages.py`，但 `run_kitti_val.sh` 仍未在實驗室機器上重跑（只做了語法檢查）。
