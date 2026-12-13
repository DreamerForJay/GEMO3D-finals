# AI 協作交接

## 2026-12-13（第三批，詳見 RESULTS.md）報告重做：動畫、極值、真實資料補償、上週 vs 本週

依使用者回饋（第 3 頁看不懂、θ0 與等效角難懂、要動畫與方程式、要極值的表＋圖＋實際影像、要像 CVGIP 論文的補償數據圖、要比較上週與本週方法），1213 報告改為 19 頁（results/report_20261213/，講稿.md 同步）。
- **動畫（GIF，PowerPoint 放映會動，PDF／LibreOffice 只顯示第一張）**：kitti_lane_slope/make_gifs.py → gif_theta.gif（相機轉、地平線動、θ）、gif_theta0.gif（爬坡隊用車道寬度隨列線性變窄延長到 0 找地平線；005727 算得 θ0 −0.50°，程式 −0.52°）、gif_equiv.gif（車底高 e、等效角 α、平地假設估錯距離）。
- **方程式**：θ、平均、標準差、w(v)、θ0、α、z_est、共同曲線、Z_comp、t_sys 皆為 PowerPoint 方程式（OMML＋純文字 fallback）。說明框改為編號／項目符號，小標題加底線。
- **極值**：kitti_lane_slope/extremes.py（≥3 台車、擬合殘差 < 0.15 m、最遠車 ≥ 30 m）→ extremes.csv、fig_extremes_hist.png、fig_extremes_images.png。地平線在光心上方最大 005103（+3.04°、38 px；最遠 59 m 車底在光心上方，平地假設推不出距離）；下方最大 001224（−2.29°、29 px；45 m 估成 21 m）；最小 005707（0.00°；42 m 估成 45 m）。極值影像 LIMES 皆未通過品質檢查（|θ0|>1° 被丟）。
- **真實資料的誤差發現與補償（仿 CVGIP 圖 3、4）**：kitti_lane_slope/compensation_real.py。用標註車底模擬「假設路平」的接地點測距（只隔離角度誤差，非 GEMO3D 輸出），3258 張（LIMES θ0 通過）、10,181 台車。20–30 m 的誤差隨 θ0 增加且與幾何公式一致；以 x = θ0/arctan(h/Z) 正規化後各距離疊在共同曲線 1/(1−x)。用 LIMES θ0 補償 Z_comp = h/tan(β+θ0)：中位數 |誤差| 5–20 m 0.84→0.70、20–40 m 3.46→2.55、40–70 m 9.33→6.79 m（約 −26～27%）；但 40–70 m 平均誤差 15.6→34.8 m 變大（接近地平線的車被放大）。標註角度 in-sample 上限 40–70 m 中位數 3.04 m。輸出 compensation_real.json、comp_bins.csv、fig_comp_*.png。
- **上週 Hough vs 本週爬坡隊（同 13 張）**：kitti_lane_slope/hough_vs_limes.py → hough_vs_limes.csv／.json、fig_hough_vs_limes.png。與 3D 標註等效角（品質通過且有標註 7 張）：爬坡隊相關 0.96、平均差 0.19°；Hough 相關 0.51、平均差 0.41°；004129、005727 Hough 正負號相反。
- 更正：上一批寫「品質未過 3 張」應為 4 張（含 003142）。量測工具 README 已補爬坡隊線說明。
- 限制：補償為標註模擬，未接 GEMO3D；理想上限用 GT 擬合角，只當參考；PPT 未在 PowerPoint 實機開啟。

- 下一步見 docs/SPEC_1213_TODO.md（T5 tight-fit AP、T4 接 GEMO3D 實際輸出、T3 權重、T2 人工確認、T6／T7 需人）。

## 2026-12-13（第二批，詳見 RESULTS.md）報告排版、工具改用爬坡隊車道線、未完成規格

- 1213 報告改為 13 頁：原第 3 頁拆成「角度怎麼算（符號圖＋編號說明）」與「數量級（平均 vs 每一張）」；θ、z_est、Z_corr、t_sys、α 改為 PowerPoint 方程式（OMML，附純文字 fallback）；說明框改成項目符號／編號清單。新圖由 kitti_lane_slope/fig_angle_explain.py 產生（fig_angle_symbols.png、fig_angle_magnitude.png）。validate.py 通過，LibreOffice 7.3 轉圖可見方程式；未在 PowerPoint 實機開啟。
- 地平線量測工具 results/horizon_vp_tool/ 新增「車道線來源」切換，預設爬坡隊 LIMES（kitti_lane_slope/tool_limes_lines.py：取自車道兩線下半段近場擬合直線，寫入 data.js 的 limes_lines／limes_theta0_deg），可切回舊版 Hough。KITTI 13 張 LIMES：−0.19° ± 0.70°；通過 LIMES 品質檢查的 9 張 +0.11° ± 0.35°（同 9 張 Hough +0.04° ± 0.19°），其 VP 角與 LIMES θ0 相差 ≤0.04°。002907、003450、005210 品質未過（⚠，角度隨擬合長度變動大）；舊版 Hough 在 002907／005210 左線抓到電車軌道。CARLA m10、m05、p10 LIMES 抓不到線對，自動用 Hough。auto_measurements.csv 仍為 Hough 版；尚未人工確認。
- 未完成項目規格：docs/SPEC_1213_TODO.md（T1–T7）。

- 接手請先看 docs/SPEC_1213_TODO.md；T1 已完成主要排版，T2 剩 README／CSV／人工確認。

## 2026-12-13 1213 會議改善完成（詳見 RESULTS.md 最上節）

- 完成：角度數量級查核（沒算錯，平均 vs 每張範圍）；爬坡隊 LIMES 跑完 KITTI 7481 張（3401 張通過）；3D 標註全資料集坡度統計（每張 0.62°、9% 超過 ±1°）；動機圖 003853；誤差補償模擬與反應時間上界；計畫書 v3（本機 results/proposal_20261213/，已 gitignore）；1213 報告 12 頁＋講稿。
- 另一台電腦同日推送的 experiments_1213/：B、C、D 已由本節實跑取代；A（TIGHTFIT=0 KITTI AP 重跑）仍待執行，是 GEMO3D 在 KITTI AP≈0 的優先項目。
- 未完成／下一步：(0) 跑 experiments_1213 A；(1) 向爬坡隊索取微調權重 ft_B_full_ep10，量到 45 m 的遠處坡度後重跑 run_limes_kitti.py；(2) 把逐幀角度接進 GEMO3D 做實際補償，在 KITTI 算補償前後距離誤差（目前只是模擬）；(3) 計畫書由學生通讀並重畫新圖 10、11 的純文字下標；(4) 1213 報告與 1206 第二版都需使用者自行上傳 Drive EXPPT（沿用原分享範圍）。
- 環境：~/Documents/ext/{lane-width-road-elevation,CLRNet,limes-venv}；CLRNet 權重 culane_dla34.pth 不入庫。磁碟 / 剩約 8 GB，勿把影像大量寫到硬碟。

## 2026-12-06 KITTI 深度放大的真正階段：tight-fit（非補償）

重新拆解 kitti_new_20261206_1059（Rank-1）既有預測，不重跑推論。GEMO3D pipeline.py 中 z_pre_fb 是在「補償＋tight-fit」之後才記錄，先前 diagnose_stages.py 標成「補償後」會誤導。新腳本 kitti_new_inference/diagnose_stage_split.py 把補償單獨算（z_est − comp_init）：
- 針孔 z_est：z/GT 中位 0.944，5–40 m MAE 1.87 m（偏差 −1.24 m）
- 補償後（未 tight-fit）：z/GT 1.026，MAE 1.65 m（偏差 +0.39 m）→ 補償其實改善
- tight-fit 後：z/GT 1.534，MAE 12.03 m（偏差 +11.55 m）→ 放大發生在 tight-fit
原因（程式確認）：CARLA 有 meta 外參 → 走地面平面 tight-fit；KITTI 無 meta，used_ground_y 全為 0 → 退回 solve_translation_tightfit（x,y,z 自由、固定 sedan 尺寸投影框貼 2D 框）。為何這條退回路徑把 z 推遠約 1.5 倍（朝向、固定尺寸等）尚未驗證。
限制：只用 2D IoU≥0.5 配對；MAE 與 11/29 歷史指標（IoU≥0.3）不同口徑；「針孔×1.06」為樣本內示範。下一步：KITTI 關閉 --tightfit 重跑並重算 AP；或依地平線結果（KITTI 俯仰≈0）以相機高 1.65 m 建 KITTI 地面平面，讓 KITTI 走與 CARLA 相同的地面 tight-fit。輸出：results/kitti_new_20261206_1059_rank1/diagnose_stage_split.txt。

## 2026-12-06 KITTI Rank-1 重跑完成（AP≈0）

見 RESULTS.md 最上節、results/kitti_new_20261206_1059_rank1/。換 Rank-1 後 AP 不變；診斷顯示針孔 z 約 0.94×GT，補償後變約 1.53×，偏差在補償階段。下一步：做「關閉補償」對照（只改這一項，另建輸出資料夾）驗證；確認 Rank-1 補償模型的訓練相機設定與 KITTI 是否一致；呼叫腳本請用絕對路徑。

## 2026-12-06 1206 報告第二版（依使用者回饋）

- 查證學姊四組的差別：meta 檔顯示每組只有「目標車」不同（vehicle.dodge.charger_2020、lincoln.mkz_2017、audi.etron、mini.cooper_s），自車相機四組相同：高 1.65 m（外參 z −1.653～−1.659）、無俯仰。圖表與簡報改標「目標車」。
- 新增 make_senior_776_sheets.py：results/horizon_report_20261206/senior_776/{sed,sed_lincoln,suv,com}.jpg（每組全部影像縮圖，綠線＝量到地平線、紫虛線＝cy，標編號／v／角度），可在 VS Code 直接開；fig_senior_groups.png 四組範例。
- 簡報改為 14 頁：本週進度只列兩點（郭老師地平線驗證；張英超老師國科會計畫書表 14 的 KITTI 重新推論，尚未執行）；新增「學姊的 776 張」頁；名詞頁補 calib（KITTI 相機內部參數，無相機對路面角度）；重點數字紅色粗體、重點列淡紅底；結論分「結論／限制」；講稿改口語。數值不變（差 +0.22 px、+0.018°）。
- 技術：build_report.cjs 寫檔後用 jszip 刪除同段落重複的 <a:pPr>（pptxgenjs 多片段段落會讓項目符號消失）。validate.py 通過；LibreOffice 轉圖檢查。
- 雲端 EXPPT 目前仍是第一版（09e36aa），第二版需使用者重新上傳。

## 2026-12-06 KITTI 腳本已修正（待重跑）

run_kitti_val.sh／README 已依第一次實跑修正；關鍵：第一次用的 14_1.65_skoda_superb.pkl 是舊版加法補償，不是 Rank-1，需找 *rank_ratio*.pkl 重跑並看 diagnose_stages.py 輸出。見 RESULTS.md 最上節。

## 2026-12-06 KITTI 新推論已執行（AP≈0）

詳見 RESULTS.md 最上節與 results/kitti_new_20261206_1023/。AP3D／APBEV 皆約 0.01–0.02%，預測深度約為 GT 的 1.57 倍。下一步（未做）：查尺度偏差來源（height_m 1.52 vs KITTI 約 1.65 m、固定尺寸、補償模型 14_1.65_skoda_superb 是否適用）；修正 run_kitti_val.sh 的 eval 呼叫與路徑（見 RESULTS.md）；結果穩定前不要填入計畫書表14。pred/ 未入庫。

## 2026-12-06 1206 報告改版：依郭老師建議比較學姊 CARLA 與 KITTI 地平線

依使用者要求與會議紀錄（郭老師：比較學姊 CARLA 影像與 KITTI 平坦路面的地平線高度；差很多→俯仰角是誤差來源，差不多→轉查其他來源），重寫 results/horizon_report_20261206/。
- 新增 senior_carla_horizon.csv：用 build_horizon_vp_page.py 的 Hough 自動偵測量學姊四組 CARLA 訓練資料全部 776 張（sed/Charger 179、sed_lincoln 199、suv 199、com 199；meta 外參無俯仰＝0°，calib 與 KITTI 相同）。全部 v = 172.36 ± 0.71 px、θ = −0.039 ± 0.057°。
- KITTI 13 張（auto_measurements.csv）：v = 172.58 ± 3.47 px、θ = −0.022 ± 0.275°。KITTI − 學姊 CARLA = +0.22 px、+0.018°。依老師標準屬「差不多」：初始俯仰角不是 GEMO3D 在 KITTI 誤差（歷史 5–40 m MAE 12.88 m）的主因；KITTI 張間 ±0.28° 屬動態俯仰，可接俊祥 LES。
- CARLA −10～+10° 五張只用來驗證量法（最大誤差 0.109°），不是比較對象。
- make_horizon_report_figures.py 重畫 7 張圖（概念、量法、驗證、影像對照、地平線比較、KITTI 每張角度、距離誤差）；舊 fig_carla_vs_kitti.png 刪除。build_report.cjs 改為 13 頁（名詞頁說明 v 是像素位置不是距離、H=375、v/H；比較對象頁；KITTI 每張標角度；逐張表含與學姊差），講稿.md 同步產生。
- 限制：全部為自動偵測，KITTI 尚未逐張人工確認；KITTI 只有 13 張、同一組 calib。PPT 經 LibreOffice 轉圖檢查與 validate.py 通過，未在 PowerPoint 實機開啟。
- 雲端（2026-12-06）：使用者手動拖放上傳至 Drive EXPPT 資料夾（https://drive.google.com/drive/u/0/folders/18nN7VrXAh2G4HcUG7IGNb2jQpB2FHqDG），檔名 GEMO3D_1206_地平線報告.pptx。回讀 Drive 詳細資料：大小 7.6 MB、位置 EXPPT、擁有者為使用者；本機 7,936,591 bytes（7.57 MiB），SHA-256 68d8a0eb8fce191817625a6f7dc1a92e26d8ab64e14b63a3c3df48e058122ce1，對應 commit 09e36aa。僅遠端大小（四捨五入）相符，未做遠端 checksum 驗證；分享範圍沿用資料夾原設定，未更動。講稿.md 未上傳。
- 重建：`python make_horizon_report_figures.py`（mono3d 環境），再 `NODE_PATH=<pptxgenjs node_modules> node results/horizon_report_20261206/build_report.cjs`。

## 2026-12-06 1206 會議 PPT 與講稿

新增 results/horizon_report_20261206/：GEMO3D_1206_地平線報告.pptx（11 頁，每頁備忘稿即講稿）、講稿.md、兩張報告用圖（make_horizon_report_figures.py 產生）。版型參考使用者雲端 EXPPT 資料夾的實驗室進度報告：白底、置中標題、條列、深藍表頭表格、新細明體。長條圖與表格為 PPT 原生物件。重建：`NODE_PATH=<pptxgenjs node_modules> node results/horizon_report_20261206/build_report.cjs`，數字從 auto_measurements.csv、distance_error.csv 讀取；人工確認後更新 CSV 再重建即可。網頁 results/horizon_vp_tool/ 依使用者要求還原為簡化前版本（1e6e694）；簡化版仍在 e5e6a21、c04ed2d 歷史中。PPT 已用 LibreOffice 轉圖檢查版面，未在 PowerPoint 實機開啟；未上傳雲端。

## 2026-12-06 互動工具展示與18張影像重算

新增 results/horizon_review_20261206/：原圖重新偵測／逐張P2計算、完整CSV/JSON及18張疊線聯絡表、使用導覽。CARLA最大角度誤差0.108725°；KITTI13張−0.021762±0.275402°，對CARLA0估計差−0.130487°。仍為自動未審核統計；000792右線疑似陰影、004129需放大確認，未宣布安裝角因果結論。瀏覽器file://安全政策阻擋代操作，已提供本機入口和實際影像；未完成UI操作驗證。

## 2026-12-06 論文風格圖與可貼表格

新增 build_horizon_figures.py，輸出 results/horizon_vp_tool/figures_paper/：fig1（CARLA 0° 與 KITTI 地平線 v_h，含 cy 紫線、±1.4 px 量測雜訊帶、右軸為對應俯仰角）、fig2（CARLA 設定角 vs 估計角與逐角度誤差）、table_horizon.png/.csv/.md（附欄位說明）。圖軸與單位已標示。資料仍是自動偵測，人工確認後用 `--csv 確認後的CSV --exclude 影像編號` 重出。尚未簡化互動網頁，尚未把圖放進簡報。

> ⚠ 2026-12-06 已改寫 Git 歷史（作者統一為 DreamerForJay，移除 AI 共同作者標記），所有 commit 編號都已改變。文件中的舊編號請查 [COMMIT_REMAP_2026-12-06.md](COMMIT_REMAP_2026-12-06.md)。其他電腦或 AI 的舊副本請重新 clone，或執行 `git fetch && git reset --hard origin/main`（先確認本機沒有未推送的工作）。之後的 commit 一律用使用者身分，不加 Co-Authored-By。

## 2026-12-06 接手補充：距離誤差換算與匯報話術

新增 horizon_distance_error.py（規格書步驟 4，輸出 results/horizon_vp_tool/distance_error.csv）與 docs/HORIZON_REPORT_SCRIPT.md（情境 A／B 話術）。h=1.65 m、fy=721.54：實測平均落差 −0.13° 在 40 m 約 +2.3 m、50 m 約 +3.7 m；歷史 KITTI MAE 12.88 m，所以此落差不是主因。1° 落差在 50 m 約 −17 m。數字仍是自動偵測、未人工確認 18 張，匯報前要先確認；結論暫屬情境 B。下一步同下方 v2 的優先順序。

## 2026-12-06 v2 滅點量測網頁（目前入口）

入口：results/horizon_vp_tool/index.html（離線，雙擊即可開）；說明見同目錄的 README.md。偵測與圖表用 build_horizon_vp_page.py 產生，用 validate_horizon_vp_page.cjs 驗證。

目前狀態：
- 數字來自自動偵測，尚未人工確認。
- CARLA 盲測最大誤差 0.11°。
- KITTI 13 張平均 −0.02° ± 0.28°，與 CARLA 0° 相差 −0.13°。

下一步（依優先順序）：
1. 使用者在網頁上逐張確認或排除 18 張，再用「備份標註」匯出 JSON 存進 results/horizon_vp_tool/，鎖定可以引用的數字。
2. 擴大 KITTI 樣本：涵蓋其他 calib（例如 cy≈180.5）的錄製日期，每組至少 10 張；若能取得 KITTI raw 連續序列，就量逐幀的 pitch，把安裝角和車身動態俯仰分開。
3. 既然安裝 pitch 看起來一致，KITTI 歷史 MAE 12.88 m 的原因應該改往推論設定未對齊、車型與尺寸先驗等方向查，優先做「同設定 KITTI 新推論」。
4. 把自動滅點偵測接到 pitch 補償：先在 CARLA p05、p10 上用估計的 pitch 做水平化或幾何修正，看 +10° 的 MAE 7.26 m 能不能降下來（車道線整合提案的第一個可驗證步驟）。

## 2026-12-06 滅點／地平線量測工具

新增 measure_horizon_vp.py（GUI 點選，或用 --points 重放）、test_measure_horizon_vp.py，成果在 results/horizon_vp_20261206/。CARLA 五角度驗證誤差 ≤ ±0.05°；KITTI 001350 單張估計 −0.28°（Δpitch vs CARLA 0° 為 −0.29°）。下一步：使用者親手點選複核；挑選多張 KITTI 平坦直線路段做統計，才能討論 KITTI 的安裝 pitch；可接 PitchLab／車道線整合，作為 pitch 估計的來源。未追蹤的 PitchLab／tests 仍不動。

## 2026-11-29 PPT 與 Word 雲端交付

已將 [9頁PPT（逐頁中文講稿）](https://docs.google.com/presentation/d/1LZ2-JeIXGnVAZ5MSsnfCZu7U1gsGp21I/edit?usp=drivesdk&ouid=113553504889928293991&rtpof=true&sd=true) 與 [Word報告及講稿](https://docs.google.com/document/d/1ILr-HF7F7AYDee70LWEFD1Dr8Cj_rjER/edit?usp=drivesdk&ouid=113553504889928293991&rtpof=true&sd=true) 分別上傳至使用者明確確認的 GEMO3D-finals 資料夾。大小分別為 695,370 / 830,586 bytes；名稱、大小及父資料夾已回讀核對，本機 SHA256 見 results/cloud_upload_2026-11-29_ppt_word.json，遠端 checksum 未提供。PPT 結構、版面、重新匯入及9頁備忘稿驗證通過，逐頁預覽已檢視。原Word成果包及分享範圍保留。

本次只整理交付，未重跑或更改實驗；俊翔組報告、幾何修正驗證、三車型泛化與同設定KITTI仍待完成。PPT及產製程式位於 results/pitch_meeting_20261129/presentation/。


> [9頁Word報告、中文講稿與新實驗成果包](https://drive.google.com/file/d/1L2NuxdK4kid-I4L10Ltyxei0uQPAOV1I/view?usp=drivesdk)已上傳，3,378,553 bytes，內容commit 6c20f2a。ZIP及雲端名稱／大小／父資料夾驗證通過，僅有本機SHA256，遠端checksum未提供。

## 2026-11-29 會議交辦 新一輪實驗與Word報告

已完成pitch_oncoming_20261129_v1五角度317張新CARLA生成及推論，62共同位置MAE依−10/−5/0/+5/+10為1.3045/1.0534/0.7885/2.3221/7.2630m。不是舊資料重畫。真實KITTI歷史3769張重配對，5–40m光軸Z之9754筆MAE12.8753m；設定未對齊，僅比較量級，不歸因pitch。

新增results/pitch_meeting_20261129/，含Word報告與中文講稿、距離曲線、KITTI比較表、來源及重現腳本。俊翔報告尚待取得，車道線整合僅初步提案。已知角度補償、三車型／跨場景泛化及同設定KITTI新推論未完成。新實驗317張非空影像、欄位及誤差恆等式通過，核心與選定模型hash未變；專用模擬器已關閉。

> [俯仰實際影像與數據包](https://drive.google.com/file/d/19WJRPhPA2MQC21qPQgMeUG3wDkP1kPsS/view?usp=drivesdk)已上傳；1,916,879 bytes，內容commit c6914b9。ZIP與雲端名稱／大小／父資料夾核對通過，遠端checksum未提供。

## 2026-11-29 俯仰角實際影像與誤差重算

新增results/pitch_evidence_20261129/index.html、8張獨立圖／照片、634筆CSV及來源SHA256，build_pitch_evidence.py可重建。兩場景共同位置62/63筆，+10°深度MAE 7.2744/7.1256m，底部座標轉換最大殘差8.284e-7m；10組重算與歷史摘要一致。是同一Charger兩場景，非三車型，亦非真實KITTI。第三交叉路口的非零車體姿態尚未加入。

更正上次狀態：其他目錄已有局部影像水平化pilot，主線與三車型泛化仍未完成；本次未重跑pilot，不能宣稱已完成補償。完整定義／限制見results/pitch_evidence_20261129/README.md。後續需三車型控制矩陣、真實KITTI標定及獨立測試；相似曲線不是補償有效的證明。

> [圖5模型組成重畫／CSV／俯仰查核包](https://drive.google.com/file/d/13BVz0ulB4LIprQoreh7xw3pY8lu7yLnk/view)已上傳，287,593 bytes，內容commit 0f885cf。ZIP及Drive大小／檔名／父資料夾核對通過；只有本機SHA256，未取得遠端checksum。

## 2026-11-29 俯仰補償與圖5查核

找到Drive論文與本機三車型Rank-1組成，已匯出results/rank1_components_20261129的PNG/SVG/CSV；b+a*C重建殘差三者皆0。此為既有模型重畫，非原論文圖或新pitch模型；能量比例與論文不同，原訓練來源仍待核實。論文直立中心投影高度的文字定義已找到，但未取得原始生成腳本。

目前主線只有外參/地面約束、無pitch條件化高度補償，PitchLab校正推論尚未完成。建議先驗證水平虛擬相機，再評估pitch殘差模型；非零pitch下不能直接把h2D/h3D,proj當深度倍率。詳細定義、候選方案與限制見results/rank1_components_20261129/README.md（repo根目錄相對路徑）。未修改核心推論或舊資料。

> **獨立審閱頁**：[下載含影片的離線預覽包](https://drive.google.com/file/d/1K3ZlBqmFOnGXu4FsNobm9I9f03OeqZHk/view?usp=drivesdk)，解壓開啟 `results/review_preview/index.html`。41,964,267 bytes，內容commit `ea21285`；ZIP、本機SHA256及Drive回讀檔名／大小／資料夾已驗證，遠端checksum未回傳。正式網站未變更。

## 最新交接：展示審閱預覽

使用者要求先看頁面再決定正式整合。新增results/review_preview/index.html、app.js、data.js，媒體相對引用../bilingual_demo/。勿直接部署正式網站。8項補拍建議不是已完成任務；4視角圖為概念，模型仍只用前視。data.js由現有summary.json產生，沒有重新推論。validate_review_preview.cjs已通過，截圖preview.png。使用者回饋後再整理正式頁內容；未追蹤PitchLab與tests保持不動。


> **中英文大字版已上傳**：[下載42.18MB素材包](https://drive.google.com/file/d/1vmbj7Oe3oZ_O9CdCQ_GumZJSS_IOVH9T/view?usp=drivesdk)（28支影片／離線頁）。內容commit `04960df`，42,182,897 bytes，ZIP、本機SHA256與Drive回讀檔名／大小／資料夾已核對；遠端checksum未提供。播放可離線，重建需完整專案與原始資料。舊版保留。

## 最新交接：中英文大字版

使用 `results/bilingual_demo/index.html`，28片分開選語言／主題。build_bilingual_demo.py、build_bilingual_catalog.py生成；validate_bilingual_demo.py、validate_bilingual_page.cjs驗證。原clean不覆蓋。朝向影片為固定Z10m長方體精確投影，不是實測旋轉；h_ideal=fyH/Z不冒稱已核實原Blender h3D,proj。黃支撐點、青車頭、方向盤；不能把合成yaw_geometry.csv混入實測CSV。原轉角實測與訓練分母限制仍在。


> **清爽版雲端已更新**：[下載21.93MB素材包](https://drive.google.com/file/d/1vDXZd7Y4cbov-cxtOhR-fQdA01PjWCUs/view?usp=drivesdk)（12片＋獨立圖表＋離線頁）。內容commit `0b631d2`，21,927,181 bytes；ZIP與本機SHA256、Drive回讀檔名／大小／資料夾已核對，遠端checksum未提供。舊包與分享範圍保留。

## 2026-11-18 最新：清爽比較為預設入口

使用者拒絕資訊密集影片；改用 `results/clean_demo/index.html`。12片只有方法名及一個指標，曲線另外放。不要把曲線、BEV示意、三項誤差再塞回同片。綠虛線GT／紅實線預測。

- 實際top_camera影像已用前後相機外參投影。統一GT底部Y平面繪製footprint（非車頂），數字仍為metric XZ IoU。來源 controlled_20261116，不是新推論。
- `build_clean_demo.py` → `build_clean_catalog.py` 可重建；`validate_clean_demo.py`完整解碼與幾何核對、`validate_clean_page.cjs`離線互動測試均通過。
- 199 image IDs全保留，三處metadata重複未修飾；缺實際轉彎因果影片、多情境等既有限制不變。Full是F全管線。
- 舊v1/v2/explained版本保留；未追蹤PitchLab與tests不在本次提交或雲端包。


更新日期：2026-11-18（Asia/Taipei）。數值與證據以 [RESULTS.md](../RESULTS.md) 為準。

## 2026-11-18 最新交接：分開解說

`results/explained_demo/`是新增的獨立交付，不覆蓋v2素材。4支配置獨立片＋3支誤差片，共7片。build_explained_demo.py／validate_explained_demo.py可重建與驗證；來源仍是controlled_20261116。

1. Full＝完整F流程，不等於full矩陣補償。四支曲線同尺度，可公平目視同序列消融，但仍受既有尺寸映射限制。
2. 藍框預測／橘虛線GT、Z與ry數值、三種誤差已分清。yaw_observed是觀測，不是受控轉彎／轉換錯誤因果證據。
3. yaw_geometry只使用GT固定中心與尺寸人工旋轉。mapping的source_frame固定000110，simulation_sample另列，不冒充121張真實影像。角點RMS不是模型準確率。
4. tightfit_failure以失敗說明挑前31幀，不是代表性整體排名；保留漏檢，從同幀F_no_tightfit／F比對。仍缺可核實實際轉角序列。
5. [7片雲端包](https://drive.google.com/file/d/12tqZDcKPr3Qzl1ICrto0_j_lHEvQsg_c/view?usp=drivesdk)已回讀核對（13,440,768 bytes，內容commit 2d01bdb）；[收據](../results/cloud_upload_2026-11-18_explained.json)。既有v1/v2不覆寫；未追蹤PitchLab附件仍不屬本次包。

## 2026-11-18 最新交接：互動 v2

先讀 [參考頁／A–M對照](DEMO_REFERENCE_REVIEW.md)。新增6個曲線與幾何互動面板、6支真精華剪輯、6張四幀橫排圖及可排序消融表。所有主影片與原測量未更動。

- 新精華 `*_highlight_short.mp4` 是固定3–13秒＋2秒片段卡；只可引用相應 `*_highlight_summary.json` 的數字，不能拿全199幀摘要冒充片段數據。
- build_demo_highlights.py處理剪輯，build_demo_catalog.py自動呼叫enhance_demo_catalog.py。勿直接反覆enhance；先重建base。demo_interactions.js是來源，results/demo/interactions.js為複本。
- 互動以frame_mapping查來源幀，seek採輸出幀中心防止時間量化錯前一幀；缺值保持null。互動與影片驗證紀錄分開保存，manifest排除這兩份後生成驗證報告。
- 18支影片、60 PNG、23 JPG；G-G1可用，正式跨方法排行榜、多情境捕捉仍未完成。[v2雲端ZIP](https://drive.google.com/file/d/1Cgbtkw47FfzurnFNdHKa9XPaHhx1RqnX/view?usp=drivesdk)／[收據](../results/cloud_upload_2026-11-18_demo_v2.json)已驗證；內容commit b199216，79,758,680 bytes，保留v1。

## 2026-11-18 v1交接：Demo 素材

雲端交付完成：[ZIP](https://drive.google.com/file/d/1iRgBjb9RdAtCWrnTYF72UfBBu0S2FfvC/view?usp=drivesdk)（68,178,454 bytes，內容commit `77431e1`）；[回讀驗證紀錄](../results/cloud_upload_2026-11-18_demo.json)。ZIP 是不可變快照，不包含本次上傳收據，請另讀最新 GitHub。未更動分享權限；遠端checksum未提供。

先讀 [素材總表](../results/demo/README.md) 和 [catalog.json](../results/demo/catalog.json)。12 支 MP4、54 PNG、23 JPG、逐幀 CSV／JSON、離線 index.html 已產生並驗證。重建腳本 build_demo_assets.py → build_demo_catalog.py → validate_demo_assets.py。

- 可直接使用 G-A1、G-F1、G-M1；G-E1須保留「歷史設定未核實／非公平比較」標示。
- G-C1強制sedan，不能呈現為分類器成功；G-F1為A→D而非全流程；計時100幀的RMSE與199幀F不同。
- 捕捉 metadata 在000091→000092、000094→000095、000097→000098有重複時間或幀號，嚴格同步未證實。不能把側視audit相機標成追車。
- G-H1原165排行榜需原始同資料同設定證據；多情境／pitch／360原始高度／KITTI時序仍缺。後續需新增獨立捕捉或取得來源，不能改動共享CARLA世界。
- 當前基於上游4bf3a08；原推論證據dca5aa6。所有輸出是既有數據重製，不是新一輪推論。整體架構圖仍跳過。
- 本機未追蹤PitchLab與tests保持原狀，不屬此包。

## 2026-11-16 接手重點

15組×199張新控制推論與4組×100張分段計時已完成並同步；先讀RESULTS.md頂部摘要、results/ablation.md、results/historical_165_audit.md。可執行工作已推進到實際測量，不再停在三張公式例子。

- 深度RMSE A1.694、D0.762、F1.305m；tightfit不保證改善，10筆2D更好而3D更差。
- 精簡除錯視角I/O：134.017→89.241ms，100張預測完全一致；可用benchmark_stages.py --production-io，不已部署於核心repo。
- 舊四方法pairs混不同GT，同ID交集128但GT一致0；不要沿用這些CSV宣稱重現165。
- 新模型比例網格可重建Rank1/2/3/full；訓練原CSV仍缺，使用者已被詢問路徑，尚未收到。
- 繼續需：建模原始來源、論文計時命令、獨立CARLA受控捕捉環境、KITTI raw/tracking資料。不要動正在跑的CARLA世界／actor來湊獨佔條件。
- PitchLab未核准附件繼續留本機；不要把其他實驗同步授權解讀為可繞過原審核。
- 回報先列重點摘要，再給詳細連結，依使用者要求。

## 原有展示狀態

| 項目 | 狀態與限制 |
|---|---|
| A CARLA | 完成：199 張、19.9 秒；歷史預測重繪，187 配對，深度 MAE 0.267 m |
| B KITTI | 部分完成：30 張非連續樣本展示；MAE 18.67 m，不能代表連續道路影片或正式精度驗證 |
| C 架構圖 | 使用者要求跳過，認為已有 |
| D 計時 | 完成：RTX 3060、100 張；暖機後 153.56 ms/張，整次含初始化／暖機 27.69 秒；詳細計時範圍見報告 |
| 雲端交付 | 已上傳原 ZIP；Drive metadata 已核對檔名與 8,090,793 bytes；私人存取 |

## 成果入口

- [Drive 成果 ZIP](https://drive.google.com/file/d/1pZv85YbiBR9JTaJ24XN0BopSRfpYNidn/view?usp=drivesdk)
- [上傳機器紀錄](../results/cloud_upload_2026-11-15.json)
- 實驗成果 commit：`fdec776f629e9d41ac55d1b197cf0eb8817d1d80`。
- ZIP 不包含之後新增的上傳紀錄／協作文件；接手時需讀 GitHub 最新文件。
- 本機 repo：`/home/e114/Desktop/GEMO3D-finals`。
- 本機 ZIP：`/home/e114/Desktop/gemo3d_results_2026-11-15.zip`。
- Python：`/home/e114/anaconda3/envs/mono3d/bin/python`。
- GEMO3D 本體：`/home/e114/Desktop/mono3d/GEMO3D`，計時版本 `3dd8e9a404d425ebee8bad40040659ddcdc64757`。

## 已驗證

四項幾何／配對測試通過；兩支影片完整解碼 199/199、30/30；單影格 smoke test 及缺檔失敗檢查完成。原 ZIP testzip 通過。雲端僅驗證 metadata，未驗證遠端 checksum。

## 待辦與接續方式

1. 若繼續 B：先找／取得有時間對應的 KITTI raw 或 tracking 影像、校正與序列資訊；不能把 object detection ID 排序當連續行車。使用可追溯的權重／命令重新推論。
2. 釐清 KITTI 既有結果誤差大的來源，再談性能改善；保留所有失效案例，不只挑選漂亮結果。
3. 若需要論文同設定重現，先追溯 A 歷史推論命令及權重；目前不具備完整證據。
4. 新實驗須另存結果，記錄資料、權重 checksum、命令、環境與計時範圍；不要覆寫歷史 demo 或原 ZIP。
5. 每次實質更動後依 [AGENTS.md](../AGENTS.md) 同步報告、狀態與 GitHub。無任何背景監控／自動輪詢已啟用。

## 本次動作

2026-11-15：依使用者要求上傳原成果包至新建的 Drive `GEMO3D-finals` 資料夾，核對 metadata，新增上傳記錄、README 入口、AGENTS.md 與本交接。未重跑實驗、未更動既有數值、未擴大雲端權限。


## 2026-11-16 接續更新

- 最新上游已讀至 f9fe4a7，包含 docs/NEXT_EXPERIMENTS.md；issues #1–#8 已盤點，見 ISSUE_REVIEW_2026-11-16.md。
- PitchLab 已定位「GUI 舊座標全部配對 vs 新報告水平座標共同位置」差異；兩套統計各自加總一致，不能混用。
- 已直接修正研究主機 mono3d-pitch-study GUI 的字體、來源標示、缺值處理；修補檔與來源雜湊保留在研究主機本機，尚未發布。其他私有複本未修改。需重新開啟 GUI 才生效；無完整桌面 UI 驗證。
- 優先等待使用者定位其特定錯誤圖；現有可重現問題已修。issue #6 仍未完成全部整理／跨條件實驗。
- 下一階段優先 #1（實際內參與公式方向）及 #2（11/18 速度重測）；不可為獨佔 GPU 擅自終止其他工作。#8 整體架構圖仍依使用者要求不重做。

- 新查核包上傳被自動審核拒絕，待使用者確認分享範圍。完整本機成果保存在本機分支 codex/pitchlab-audit-local-20261116；該分支未推送。GitHub 本次只同步文字摘要，不以其他方式繞過附件上傳限制。


## 2026-11-16 本次公式查核交接

已同步 check_formula.py 與 results/formula_*、reproduce_formula.sh。issue #1三距離新推論與乘法核對完成，惟 Blender 訓練分母／中心定義缺原腳本，維持部分完成。重要：config.py 依車型覆蓋 fixed_dims_hwl，歷史計時實際建框為1.52,1.64,3.86；H_used仍1.511。後續消融／計時必須同時驗證有效設定。

#2 nvidia-smi顯示CARLA佔用且97%利用率，未跑獨佔計時；見 results/timing_breakdown.md。下一步先取得建模腳本及原論文計時參數，再於GPU空閒時重測，不擅自停止其他行程。#3–#8仍待後續實驗，C繼續跳過。PitchLab本機附件未發布。
