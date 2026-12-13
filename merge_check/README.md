# 合併查核：GEMO3D × 爬坡隊（LIMES）

給實驗室的 AI：請依本頁作答，把答案寫進同資料夾的 `ANSWERS.md` 並 commit、push。

## 規則
1. 只做查核：不修改任何程式、資料、權重；不刪檔；不停別人的行程。第 F 組實驗只執行指定指令，輸出寫到新資料夾。
2. **本儲存庫是公開的**：不要貼密碼、token、金鑰、IP、個資，不要上傳資料集、影像、權重。只貼指令輸出、路徑、程式行號、雜湊。
3. 每題要有證據（指令＋輸出，或檔案:行號）。查不到就寫「查不到」＋找過哪裡；不要推測當事實。推測要標「推測」。
4. 先執行 `bash merge_check/probe.sh > merge_check/probe_output.txt 2>&1`，一併 commit。
5. 回答格式（每題）：`### Qn｜結論：是／否／部分／查不到`，下接「證據」「備註」。

## 目前已知（2026-12-13 由公開程式碼靜態閱讀，未在實驗室機器驗證）
- GEMO3D `submodule/pipeline.py` 的地面高度只有兩種來源：`--fixed_ground_y`（整張一個常數）或 CARLA `training/meta` 外參（一個平面）。沒有「依距離變化的路面剖面」入口。
- 只有同時「有地面高度」且「有 CARLA meta」時，tight-fit 才把車底固定在地面上；其他情況走自由 xyz tight-fit，`--fixed_ground_y` 只改初始值。
- LIMES `infer_one_clrnet()` 回傳 `pitch_curve["z_samples"]`、`["y_samples"]`（相機為 0、向上為正）。GEMO3D 是 Y 向下為正，所以路面 Y_ground(Z) = −y_limes(Z)。見 `road_adapter.py`。
- LIMES 要求相機大致水平（近場推得俯仰超過 1° 的幀不採用）、主點置中、無畸變；README 數字使用未公開的微調權重。
- 計畫書的四級估測（L2–L4）、G0 全畫面俯仰校正、傾斜 3D 框，在兩個公開程式庫中未看到實作。

以上結論請逐項覆核，與實驗室版本不同請指出。

## 問題
### A. 版本
- **Q1** 實際在跑的 GEMO3D 是哪個資料夾、哪個 remote、哪個 commit？有未提交的修改嗎？（`git status`、`git diff --stat`）
- **Q2** 這台機器有沒有爬坡隊專案 `lane-width-road-elevation`？commit？CLRNet 裝好了嗎？用哪個權重（`ft_B_full_ep10.pth` 或 `culane_dla34.pth`）？能否通過 `python -m pytest`？

### B. 合併現況
- **Q3** 有沒有任何現成程式把兩者接起來？（在所有相關資料夾與分支搜尋 `infer_one_clrnet`、`pitch_curve`、`ground_y`、`road_profile`、`gemo3d`）
- **Q4** 有沒有他人的合併筆記、分支或 TODO？列出路徑與日期。

### C. 介面
- **Q5** 覆核「目前已知」前兩點：貼出實驗室版本 pipeline.py 中決定 `y`、`used_ground_y`、tight-fit 分支的行號與內容。
- **Q6** 用一張 CARLA 平路影像跑 LIMES：近場 `y_samples` 是否約等於 −相機高度？貼出前 5 個 (z, y)。
- **Q7** CARLA 與 KITTI 各自的相機高度、fx、fy、cx、cy、影像尺寸？CARLA meta 的外參高度與 LIMES 用的高度是否一致？
- **Q8** GEMO3D 與 LIMES 能否在同一個 Python 環境執行？列出兩邊 Python／torch／CUDA 版本；不能的話建議用檔案（JSON 剖面）交接嗎？

### D. 資料
- **Q9** 機器上有哪些資料：KITTI object（image_2／velodyne／label_2）、KITTI raw 連續序列、OpenLane、CARLA 坡道場景（含 meta 與 GT）？給路徑與張數。
- **Q10** 有沒有「有坡度＋有車＋有 3D 真值」的 CARLA 資料可以做端到端驗證？沒有的話，產生它需要哪支腳本？

### E. 數值來源（報告用）
- **Q11** 車型尺寸先驗實際用哪組數字？來源文件？（程式 `submodule/config.py` 與 2025 計畫書表格不同）
- **Q12** 補償模型 `.pkl` 的型別、車型、訓練相機內參與高度、產生腳本？
- **Q13** Ego-Net 權重檔與其訓練切分？YOLO 權重是否經過微調？訓練資料張數？

### F. 實驗（依序，各自獨立 TAG）
- **Q14** `TIGHTFIT=0 TAG=no_tightfit bash "$PWD/kitti_new_inference/run_kitti_val.sh"`：AP3D／APBEV 與分階段診斷。
- **Q15** `TIGHTFIT=0 FIXED_GROUND_Y=1.65 TAG=ground165 bash "$PWD/kitti_new_inference/run_kitti_val.sh"`：最簡單的「給路面」版本（平地常數），和 Q14 比較 AP、深度 MAE。

### G. 架構圖逐模組核對（圖見 `fig1.png`）
- **Q16** 對下列每個模組回答「已實作／部分／未實作」＋檔案:行號：YOLOv11、尺寸先驗查表、針孔深度、Rank-1 補償、Ego-Net、CLRNet、車道寬自校正、四級估測 L1–L4、道路剖面輸出、G0 俯仰校正、逐車支撐面、傾斜車框、連續權重、投影一致性最佳化、S1／S2 子系統。
- **Q17** 依上述結果，你認為圖中哪些箭頭或方塊與現有程式不符？建議怎麼改？

### H. 結論
- **Q18** 合併可行性：直接可接／需小改（列出要改的函式與估計行數）／需大改。第一步最小可驗證版本是什麼？最大的風險是什麼？
