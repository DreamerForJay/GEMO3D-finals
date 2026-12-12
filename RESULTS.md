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

