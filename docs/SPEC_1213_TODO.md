# 1213 會議後未完成項目規格（2026-12-13）

本文件列出 12/13 會議改善之後**尚未完成**的工作，每項寫明目的、輸入、做法、完成標準與限制，讓人或 AI 可以直接接手。
已完成的部分見 RESULTS.md 最上節（2026-12-13）。路徑以 `~/Desktop/GEMO3D-finals` 為 repo 根目錄。

## 共用環境

| 項目 | 值 |
|---|---|
| Python（LIMES） | `~/Documents/ext/limes-venv/bin/python`（含 mono3d 套件） |
| 爬坡隊程式 | `~/Documents/ext/lane-width-road-elevation`（commit cf831bb） |
| CLRNet 權重 | `~/Documents/ext/CLRNet/culane_dla34.pth`（公開 CULane 權重，**不入庫**） |
| KITTI | `~/KITTI_ROOT/training`（image_2、calib、label_2） |
| Node（pptxgenjs） | `N=~/.cache/codex-runtimes/codex-primary-runtime/dependencies/node; NODE_PATH=$N/node_modules $N/bin/node` |
| 繪圖 | `MPLCONFIGDIR=/tmp/gemo3d-mpl` |
| 磁碟 | `/` 只剩約 8 GB，不要把大量影像寫到硬碟 |
| Git | 作者一律 DreamerForJay，不加 Co-Authored-By，不 force push |

---

## T1. 1213 報告第二版排版（✅ 2026-12-13 完成：19 頁，含 GIF 動畫、OMML 方程式、編號／底線標題；未在 PowerPoint 實機確認）

**目的**：回應使用者 12/13 回饋：第三頁看不懂；公式要用正式的數學方程式；文字改成編號／項目符號。

**輸入**：`results/report_20261213/build_report.cjs`、`results/kitti_slope_20261213/fig_angle_symbols.png`、`fig_angle_magnitude.png`（由 `kitti_lane_slope/fig_angle_explain.py` 產生）。

**做法**
1. 原第 3 頁拆成兩頁：
   - 「角度怎麼算」：左邊放符號圖，右邊放公式 θ = arctan((v − c_y)/f_y)，再用編號列出 v、c_y、f_y、arctan、θ 的意義與正負號。
   - 「數量級」：放簡化後的平均 vs 每一張圖，加上表格。
2. 公式改成 PowerPoint 方程式（OMML，`a14:m`），並附純文字 fallback。至少包含：
   - 第 3 頁角度公式；
   - 距離誤差 z_est = h / tan(arctan(h/Z) − Δθ)；
   - 補償式；
   - 反應時間上界。
3. 所有說明框改成項目符號或編號清單；限制與結論頁也一樣。
4. 講稿.md 同步改寫第 3、4 頁，並補一句「角度代表相機光軸與路面方向的夾角」。

**完成標準**
- validate.py 通過；
- LibreOffice 轉圖逐頁檢查，沒有文字溢出；
- 方程式在 PowerPoint 中可點開編輯（LibreOffice 7.3 可能只顯示 fallback，需註明未在 PowerPoint 實機確認）。

## T2. 量測工具改用爬坡隊車道線：收尾

**現況**：`results/horizon_vp_tool/` 已加上「車道線來源」切換，預設為爬坡隊 LIMES，可切回舊版 Hough。
- 線由 `kitti_lane_slope/tool_limes_lines.py` 產生，寫進 data.js 的 `limes_lines` 和 `limes_theta0_deg`。
- **尚未 commit。**

**待做**
1. ✅ 更新 `results/horizon_vp_tool/README.md`：說明線的來源；LIMES 只取兩線下半段（近場）擬合直線；Hough 保留可切換。
2. ✅ 逐張 LIMES／Hough／標註比較已存 `results/kitti_slope_20261213/hough_vs_limes.csv`（auto_measurements.csv 保留 Hough 版不覆蓋）。
   - KITTI 13 張（LIMES）：平均 −0.19° ± 0.70°；
   - 其中通過 LIMES 品質檢查的 9 張：+0.11° ± 0.35°；
   - 同樣 9 張用 Hough：+0.04° ± 0.19°。
3. 未通過品質檢查的 4 張（另含 003142，角度穩定），近場線段短或彎，角度隨擬合長度大幅變動（例如 005210 從 −2.2° 到 −0.7°），列表以 ⚠ 標示：
   - 002907、003142、003450、005210；
   - 舊版 Hough 在這三張的左線抓到電車軌道，正是張老師指出的錯誤。
4. CARLA m10、m05、p10（±5°、±10°）LIMES 抓不到一對線，自動改用 Hough；需在 README 註明。
5. 人工逐張確認 13 張 KITTI 的線（網頁 ② 頁「確認這張」）。確認前，數字只算自動結果。

**完成標準**：README、CSV 和 RESULTS.md 一致；網頁兩種來源都能切換，比較頁數字正確；commit 並 push。

## T3. 取得爬坡隊微調權重並重跑（需外部資源）

**目的**：公開 CULane 權重只量得到 20 m，遠處坡度（grade_change）幾乎都是 0。爬坡隊報告用的是 OpenLane 微調權重 `ft_B_full_ep10.pth`，可以量到 45 m。

**做法**
1. 向爬坡隊作者索取權重，放在 repo 外。
2. 改 `.env`／config 指向新權重，重跑：
   ```
   $P kitti_lane_slope/run_limes_kitti.py
   $P kitti_lane_slope/analyze_limes.py --limes ... --kitti ... --pick 003853
   ```
   第一個指令約 23 分鐘。

**完成標準**：比較新舊權重的漏斗、θ0 分布、grade_change 分布，以及 θ0 與 3D 標註的相關係數（目前 0.55）。只新增輸出資料夾，不覆蓋 `results/kitti_slope_20261213/`。

## T4. 逐幀角度接進 GEMO3D 做實際補償（核心實驗；標註模擬版已完成，見 compensation_real.py，GEMO3D 實際輸出仍待做）

**目的**：目前補償效果是模擬的：用角度量測誤差的常態分布推估，50 m 處誤差中位數在 σ = 0.1° 時為 1.8 m，σ = 0.35° 時為 6.0 m。需要在 GEMO3D 的真實預測上驗證。

**輸入**：
- GEMO3D KITTI 預測：`~/eval_kitti/build/results/kitti_new_20261206_1059/`（Rank-1）；
- `results/kitti_slope_20261213/limes_kitti_all.csv`（每張的 θ0）。

**做法**
1. 對接地點深度 z_est，用每張的 θ0 反算：Z_corr = h / tan(arctan(h / z_est) + θ_meas)。符號須依 GEMO3D 的接地點定義核對。
2. 依 2D IoU ≥ 0.5 配對 GT，分 5–20、20–40、40–70 m 三段，比較修正前後的 MAE 和中位數。
3. 對照組：
   - θ 用 0（不補償）；
   - θ 用 3D 標註等效角（理想上限）。
   - 只能拿來分析，不能把 GT 當成預測。

**完成標準**：表格列出三種 θ 來源在各距離分段的 MAE，以及配對與未配對數量；不剔除大誤差樣本。

**限制**：LIMES 只有 45% 的影像通過品質檢查。沒通過的影像要另外列成一組，不能悄悄排除。

## T5. KITTI 關閉 tight-fit 重跑 AP（experiments_1213 A，另一台電腦已提供腳本）

**命令**：
```
TIGHTFIT=0 TAG=no_tightfit bash "$PWD/kitti_new_inference/run_kitti_val.sh" 2>&1 | tee run_no_tightfit.log
```

**目的**：2026-12-06 的分段診斷顯示，深度放大約 1.5 倍發生在 fallback tight-fit。這次要驗證關掉之後 AP 是否回升。

**完成標準**：記錄 AP3D／APBEV（R40）、診斷結果（diagnose_stage_split）與 RESULTS.md 對照。

## T6. 國科會計畫書收尾（需使用者／學生）

1. 學生自行通讀 v3（`results/proposal_20261213/GRADE3D_國科會計畫書_v3.docx`，僅本機），把仍像 AI 寫的句子改掉。
2. 重畫新圖 10、11（舊圖 9、10）：圖中 `u_L − u_vp`、`w_pair` 是純文字下標，原始繪圖檔還沒找到。
3. 決定計畫書是否入庫。repo 是公開的，目前 `results/proposal_20261213/` 已加入 .gitignore。
4. 若 T4 做完，把實測補償數字替換進 1.1 節的動機段落（目前寫的是模擬值）。

## T7. 雲端上傳（需使用者）

- 1213 報告（`results/report_20261213/GEMO3D_1213_進度報告.pptx`）和 1206 第二版都還沒上傳 Drive EXPPT。
- 上傳後回讀 Drive 的大小，並記錄本機 SHA-256 與對應 commit。
- 沿用原本的分享範圍，不改成公開。

---

## 優先順序建議

1. T1：下次報告用。
2. T2：工具收尾，幾乎完成。
3. T5：GEMO3D 在 KITTI 上 AP≈0 是主要問題。
4. T4。
5. T3：等權重。
6. T6、T7：需要人處理。
