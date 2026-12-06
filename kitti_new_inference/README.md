# KITTI 新推論 — 伺服器執行說明（你自己跑）

**目的**：用現行 GEMO3D，在 KITTI 驗證集重新推論一次，用官方程式算 AP3D / APBEV（Car, Easy/Moderate/Hard）。
舊的 MAE 12.8753 m 是歷史預測重新配對，設定與 CARLA 實驗不一致；這次要產生「設定一致、可重現」的結果。

## 步驟（NoMachine 登入後，在終端機）
1. `cd ~/Desktop/GEMO3D && git pull`（若還沒有：`git clone https://github.com/DreamerForJay/GEMO3D`）
2. 在伺服器 `cd ~/Desktop/GEMO3D-finals && git pull`（這個資料夾 kitti_new_inference/ 就在裡面）。
3. 打開 `run_kitti_val.sh`，只改最上面「必改」區塊的路徑（KITTI_ROOT、權重、補償模型、評估程式；sedan 補償模型預設用程式碼指定的 ~/Desktop/mono3d/comp/14_1.65_skoda_superb.pkl）。腳本會先檢查路徑，缺檔會直接告訴你。
4. 執行：`bash kitti_new_inference/run_kitti_val.sh 2>&1 | tee run.log`
5. 跑完會印出 `AP3D / APBEV  Easy / Moderate / Hard`。把 `~/eval_kitti/build/results/kitti_new_日期時間/` 整個資料夾（含 ap_summary.txt、pred_meta.csv、git_commit.txt、weights_sha256.txt）和 run.log 打包給我。

## 注意（誠實說明）
- 我在這台電腦上**沒有執行過**這個腳本（缺 KITTI 資料、權重、PyTorch），參數照 GEMO3D README 第13.2、18節的建議設定與官方 CLI 寫成；如果 `python gemo3d.py` 報參數錯誤，把錯誤訊息貼給我即可。
- 這個設定與 CARLA 實驗一致（固定 sedan 尺寸 1.52/1.64/3.86、sedan 的 Rank-1 補償模型），不使用 GT。若你想用 KITTI 常用的車型尺寸或車型分類器，請先告訴我，因為那會變成另一個設定，要分開記錄。
- KITTI 的 Car 類 AP 會因為真值是「所有 Car」而看起來偏低（無 3D 訓練、單一尺寸先驗），這是預期現象，不要事先調參來美化；結果好壞都照實回傳。
- 完成並回傳後，我才會更新計畫書 2.8.6 的表14 與 2.7.4；在那之前計畫書只寫「尚未執行」。
