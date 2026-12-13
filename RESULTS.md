## 2026-12-13（第三批）報告重做：動畫、極值、真實資料補償、上週 vs 本週

依使用者回饋（第 3 頁看不懂、θ0 與等效角難懂、要動畫與方程式、要極值的表＋圖＋實際影像、要像 CVGIP 論文的補償數據圖、要比較上週與本週方法），1213 報告改為 19 頁（results/report_20261213/，講稿.md 同步）。
- **動畫（GIF，PowerPoint 放映會動，PDF／LibreOffice 只顯示第一張）**：kitti_lane_slope/make_gifs.py → gif_theta.gif（相機轉、地平線動、θ）、gif_theta0.gif（爬坡隊用車道寬度隨列線性變窄延長到 0 找地平線；005727 算得 θ0 −0.50°，程式 −0.52°）、gif_equiv.gif（車底高 e、等效角 α、平地假設估錯距離）。
- **方程式**：θ、平均、標準差、w(v)、θ0、α、z_est、共同曲線、Z_comp、t_sys 皆為 PowerPoint 方程式（OMML＋純文字 fallback）。說明框改為編號／項目符號，小標題加底線。
- **極值**：kitti_lane_slope/extremes.py（≥3 台車、擬合殘差 < 0.15 m、最遠車 ≥ 30 m）→ extremes.csv、fig_extremes_hist.png、fig_extremes_images.png。地平線在光心上方最大 005103（+3.04°、38 px；最遠 59 m 車底在光心上方，平地假設推不出距離）；下方最大 001224（−2.29°、29 px；45 m 估成 21 m）；最小 005707（0.00°；42 m 估成 45 m）。極值影像 LIMES 皆未通過品質檢查（|θ0|>1° 被丟）。
- **真實資料的誤差發現與補償（仿 CVGIP 圖 3、4）**：kitti_lane_slope/compensation_real.py。用標註車底模擬「假設路平」的接地點測距（只隔離角度誤差，非 GEMO3D 輸出），3258 張（LIMES θ0 通過）、10,181 台車。20–30 m 的誤差隨 θ0 增加且與幾何公式一致；以 x = θ0/arctan(h/Z) 正規化後各距離疊在共同曲線 1/(1−x)。用 LIMES θ0 補償 Z_comp = h/tan(β+θ0)：中位數 |誤差| 5–20 m 0.84→0.70、20–40 m 3.46→2.55、40–70 m 9.33→6.79 m（約 −26～27%）；但 40–70 m 平均誤差 15.6→34.8 m 變大（接近地平線的車被放大）。標註角度 in-sample 上限 40–70 m 中位數 3.04 m。輸出 compensation_real.json、comp_bins.csv、fig_comp_*.png。
- **上週 Hough vs 本週爬坡隊（同 13 張）**：kitti_lane_slope/hough_vs_limes.py → hough_vs_limes.csv／.json、fig_hough_vs_limes.png。與 3D 標註等效角（品質通過且有標註 7 張）：爬坡隊相關 0.96、平均差 0.19°；Hough 相關 0.51、平均差 0.41°；004129、005727 Hough 正負號相反。
- 更正：上一批寫「品質未過 3 張」應為 4 張（含 003142）。量測工具 README 已補爬坡隊線說明。
- 限制：補償為標註模擬，未接 GEMO3D；理想上限用 GT 擬合角，只當參考；PPT 未在 PowerPoint 實機開啟。

## 2026-12-13（第二批）報告排版、工具改用爬坡隊車道線、未完成規格

- 1213 報告改為 13 頁：原第 3 頁拆成「角度怎麼算（符號圖＋編號說明）」與「數量級（平均 vs 每一張）」；θ、z_est、Z_corr、t_sys、α 改為 PowerPoint 方程式（OMML，附純文字 fallback）；說明框改成項目符號／編號清單。新圖由 kitti_lane_slope/fig_angle_explain.py 產生（fig_angle_symbols.png、fig_angle_magnitude.png）。validate.py 通過，LibreOffice 7.3 轉圖可見方程式；未在 PowerPoint 實機開啟。
- 地平線量測工具 results/horizon_vp_tool/ 新增「車道線來源」切換，預設爬坡隊 LIMES（kitti_lane_slope/tool_limes_lines.py：取自車道兩線下半段近場擬合直線，寫入 data.js 的 limes_lines／limes_theta0_deg），可切回舊版 Hough。KITTI 13 張 LIMES：−0.19° ± 0.70°；通過 LIMES 品質檢查的 9 張 +0.11° ± 0.35°（同 9 張 Hough +0.04° ± 0.19°），其 VP 角與 LIMES θ0 相差 ≤0.04°。002907、003450、005210 品質未過（⚠，角度隨擬合長度變動大）；舊版 Hough 在 002907／005210 左線抓到電車軌道。CARLA m10、m05、p10 LIMES 抓不到線對，自動用 Hough。auto_measurements.csv 仍為 Hough 版；尚未人工確認。
- 未完成項目規格：docs/SPEC_1213_TODO.md（T1–T7）。

## 2026-12-13 1213 會議改善：角度數量級、爬坡隊車道線跑完整 KITTI、誤差補償與反應時間、計畫書修改

依 12/13 會議（郭老師、張老師）要求完成，報告在 results/report_20261213/（GEMO3D_1213_進度報告.pptx 12 頁＋講稿.md），數據在 results/kitti_slope_20261213/，程式在 kitti_lane_slope/（說明見其 README）。

- **角度數量級（郭）**：angle_consistency.py 用同一公式 θ=atan((v−c_y)/f_y) 從像素重算並與 CSV 比對一致。學姊 CARLA 776 張平均 −0.04°、標準差 0.06°、範圍 −0.33～+0.18°；KITTI 13 張平均 −0.02°、標準差 0.28°、範圍 −0.52～+0.28°。表格是平均、圖右軸是每張的範圍，沒有算錯；fig_angle_consistency.png 直接標平均／標準差／範圍。
- **爬坡隊車道線（張）**：改用 White-Whale-0808/lane-width-road-elevation（cf831bb，裝在 ~/Documents/ext，不入庫）的 LIMES（CLRNet＋自車道對選擇＋近場寬度校正）跑 KITTI 訓練集全部 7481 張（run_limes_kitti.py；KITTI 影像先平移使主點置中再縮放到 512×1024，f 同比例縮放，相機高 1.65 m；RTX 3060 每張約 0.19 s，共 23 分鐘）。漏斗：有自車道左右一對 4688（63%）→ 近場估得 θ0 4521 → 通過品質檢查 3401（45%）→ 輸出坡度剖面 3400。θ0（通過者）平均 −0.05°、標準差 0.42°、25% 超過 ±0.5°。
- **全資料集坡度統計（張）**：kitti_label_elevation.py 用 KITTI 3D 標註（車底 y、Car/Van/Truck、截斷≤0.3、遮擋≤1、5–70 m）算每台車「車底相對相機正下方水平面的高低差 e=1.65−y」與等效角 atan(e/z)。5077 張（≥2 台車）每張等效角標準差 0.62°，41% 超過 ±0.5°、9% 超過 ±1°、1% 超過 ±2°，最大約 3.1°。與 LIMES θ0 比較（2570 張）：相關 0.55，差的穩健標準差 0.35°。
- **動機圖（張）**：analyze_limes.py 依「LIMES 有輸出、自車道寬 2.8–4.0 m、同車道（|x|<4 m）25 m 外最遠一台車」排序；前幾名右側多是路緣（KITTI 市區右側常無標線），逐張目視排除後以 `--pick 003853` 選定：兩側皆為標線，同車道 56 m 的車車底高 +1.19 m，前方地平線與 c_y 差 15 px（+1.23°）；LIMES 近場 θ0 = +0.98°（同向，落差大部分為車身俯仰，前方坡度約 0.25°）；若假設平地，該車會被估成約 199 m。輸出 fig_motivation_worst.png／fig_motivation_combined.png／fig_kitti_distribution.png、worst_cases.csv。
- **誤差補償與反應時間（郭）**：error_budget.py（接地點模型 z_est=h/tan(atan(h/Z)−Δθ)）。0.3° 在 50 m 估計誤差 +9.4 m（估 50 m 實為 43.1 m）。以 KITTI 標註等效角當「不補償」誤差，50 m 處誤差中位 9.6 m、95 百分位 52.1 m；若每幀量到角度再反算，角度量測誤差 0.05°／0.1°／0.2°／0.35°（目前 LIMES vs 標註）→ 中位 0.9／1.8／3.6／6.0 m。反應上界 t_sys ≤ (Z_true − v²/2a)/v − 1.5 s（a=6 m/s²）：36 km/h、0.3° → 1.98 s；36 km/h、1.21°（p95）→ 0.71 s；70 km/h 0.3° 以上來不及。
- **計畫書修改（張）**：results/proposal_20261213/（本機，**未入庫**，見下）。build_fig1.cjs 用 PowerPoint 原生圖形重畫系統架構圖（GRADE3D_fig1_architecture.pptx 可編輯，下標正規）；edit_proposal.py 以 v2 docx 產生 v3：刪表 1、表 3（改寫進內文）、貢獻與 Rank-1 理由改成段落、兩個虛擬碼表格改成無行號無外框的 6 行演算法、1.1 節新增 KITTI 實測動機段落與新圖 1，全文重新編號為圖 1–20、表 1–10（LibreOffice 轉 PDF 23 頁，檢查編號連續）。
- **重建**：`P=~/Documents/ext/limes-venv/bin/python`；`$P kitti_lane_slope/run_limes_kitti.py`（約 23 分）→ `$P kitti_lane_slope/kitti_label_elevation.py` → `$P kitti_lane_slope/angle_consistency.py` → `$P kitti_lane_slope/error_budget.py` → `$P kitti_lane_slope/analyze_limes.py --limes ~/Documents/ext/lane-width-road-elevation --kitti ~/KITTI_ROOT/training --pick 003853` → `cd results/report_20261213 && NODE_PATH=<pptxgenjs> node build_report.cjs`。PPT 經 validate.py 與 LibreOffice 轉圖檢查，未在 PowerPoint 實機開啟。
- **限制**：LIMES 用 CLRNet 公開 CULane 權重，只輸出到 20 m，遠處被畫成平的（grade_change≈0），θ0 品質門檻拒絕 |θ0|>1°，分布被截在 ±1°；爬坡隊微調權重 ft_B_full_ep10 需向作者索取。標註等效角含車底高度與 3D 標註本身誤差（約 ±0.1 m，近距離換成角度時放大），且混合了相機俯仰與路面坡度。補償與反應時間是用量測誤差分布做的模擬，尚未接到 GEMO3D 重跑；反應時間為簡化煞車模型。KITTI 物件資料為非連續影像，不是行車時序。計畫書文字仍需學生自行通讀；原圖 9、10（新圖 10、11）圖中下標為純文字，原始繪圖檔未找到。
- **計畫書不入庫**：GitHub repo 為公開，計畫書 docx 及其內文產生腳本（results/proposal_20261213/）加入 .gitignore，只留在本機，待使用者決定。
- **與 experiments_1213/（另一台電腦同日推送，尚未實跑）的關係**：其中 B（坡度分佈）、C（爬坡隊車道線地平線）、D（反應時間）本節已在本機實跑完成（D 假設減速度 7 m/s² 得 2.09 s，本節用 6 m/s² 得 1.98 s，差異只在假設）；A（TIGHTFIT=0 的 KITTI AP 重跑）未做，仍待執行。

## 2026-12-13 會議後實驗腳本（尚未在實機執行）

新增 experiments_1213/（KITTI 坡度分佈、爬坡隊車道線地平線、反應時間上界）與 run_kitti_val.sh 的 TIGHTFIT=0 開關。本機僅驗證：語法、光達路面擬合的合成點雲測試（設定 0/0、0.5/3.0、−1/−1° 可還原）、反應時間公式。沒有任何新的 KITTI 結果。俯仰數據複核：13 張 KITTI 平均 −0.022°、標準差 0.275°、範圍 −0.516～+0.276°；學姊 776 張平均 −0.039°。圖上 ±0.6° 是單張散布與座標範圍，表格是平均值，兩者沒有數量級錯誤。

## 2026-12-06 KITTI 深度放大的真正階段：tight-fit（非補償）

重新拆解 kitti_new_20261206_1059（Rank-1）既有預測，不重跑推論。GEMO3D pipeline.py 中 z_pre_fb 是在「補償＋tight-fit」之後才記錄，先前 diagnose_stages.py 標成「補償後」會誤導。新腳本 kitti_new_inference/diagnose_stage_split.py 把補償單獨算（z_est − comp_init）：
- 針孔 z_est：z/GT 中位 0.944，5–40 m MAE 1.87 m（偏差 −1.24 m）
- 補償後（未 tight-fit）：z/GT 1.026，MAE 1.65 m（偏差 +0.39 m）→ 補償其實改善
- tight-fit 後：z/GT 1.534，MAE 12.03 m（偏差 +11.55 m）→ 放大發生在 tight-fit
原因（程式確認）：CARLA 有 meta 外參 → 走地面平面 tight-fit；KITTI 無 meta，used_ground_y 全為 0 → 退回 solve_translation_tightfit（x,y,z 自由、固定 sedan 尺寸投影框貼 2D 框）。為何這條退回路徑把 z 推遠約 1.5 倍（朝向、固定尺寸等）尚未驗證。
限制：只用 2D IoU≥0.5 配對；MAE 與 11/29 歷史指標（IoU≥0.3）不同口徑；「針孔×1.06」為樣本內示範。下一步：KITTI 關閉 --tightfit 重跑並重算 AP；或依地平線結果（KITTI 俯仰≈0）以相機高 1.65 m 建 KITTI 地面平面，讓 KITTI 走與 CARLA 相同的地面 tight-fit。輸出：results/kitti_new_20261206_1059_rank1/diagnose_stage_split.txt。

## 2026-12-06 KITTI 新推論（Rank-1 補償）重跑：AP 仍≈0，偏差出在補償階段

命令：`cd ~ && bash /home/e114/Desktop/GEMO3D-finals/kitti_new_inference/run_kitti_val.sh`（commit 57ee1ac 的腳本；須用絕對路徑呼叫，相對路徑會因腳本 cd 後 `cp "$0"` 失敗而在推論前停止）。GEMO3D ~/Documents/GEMO3D（9fb7558）；補償模型 ~/Desktop/mono3d/GEMO3D/comp/sed_rank_ratio_linear_model.pkl，log 確認載入型別為 rank1_ratio_linear_depth_svd_unconstrained（sha256 見 weights_sha256.txt）。3769 張、19319 筆預測，無 GT 輸入。
AP（Car，R40，kitti_eval）：AP3D 0.01／0.01／0.01；APBEV 0.02／0.01／0.01（%）——與第一次（舊版加法補償）顯示值相同，**換成 Rank-1 並未改變 AP**。原始 TP：28（moderate/3D）、34。
逐階段診斷（diagnose_stages.py，2D IoU≥0.5 配 GT，11915 筆；只診斷不篩除）：針孔 z_est/GT 中位數 0.944（|dz| 1.62 m）→ 補償後 1.534（|dz| 11.02 m）→ 最佳化後 1.534（tight-fit 不改變）。各深度分箱補償後皆約 1.43–1.61，針孔皆約 0.92–0.98。框高／預期框高 1.071。結論：針孔幾何與固定車高假設大致可用，**約 1.6 倍的深度放大發生在補償階段**；先前推測的 height_m／固定尺寸不是主因。補償模型（Rank-1，CARLA 相機設定訓練）套到 KITTI 的適用性是未驗證的推測原因，尚未做對照實驗（例如關閉補償）。
修正：diagnose_stages.py 讀 pred_meta.csv 有 UTF-8 BOM，原 `encoding='utf-8'` 造成 KeyError，改為 utf-8-sig（腳本跑完後我另行重跑診斷）。
限制：只跑一次；未關閉補償對照、未重算 AP；pred/ 與 pred_meta.csv 未入庫（在 ~/eval_kitti/build/results/kitti_new_20261206_1059/）；計畫書表14 不要採用。第一次（舊補償）結果仍在 results/kitti_new_20261206_1023/。檔案：results/kitti_new_20261206_1059_rank1/。

