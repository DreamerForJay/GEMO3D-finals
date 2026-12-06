## 2026-12-06 KITTI 新推論（Rank-1 補償）重跑：AP 仍≈0，偏差出在補償階段

命令：`cd ~ && bash /home/e114/Desktop/GEMO3D-finals/kitti_new_inference/run_kitti_val.sh`（commit 57ee1ac 的腳本；須用絕對路徑呼叫，相對路徑會因腳本 cd 後 `cp "$0"` 失敗而在推論前停止）。GEMO3D ~/Documents/GEMO3D（9fb7558）；補償模型 ~/Desktop/mono3d/GEMO3D/comp/sed_rank_ratio_linear_model.pkl，log 確認載入型別為 rank1_ratio_linear_depth_svd_unconstrained（sha256 見 weights_sha256.txt）。3769 張、19319 筆預測，無 GT 輸入。
AP（Car，R40，kitti_eval）：AP3D 0.01／0.01／0.01；APBEV 0.02／0.01／0.01（%）——與第一次（舊版加法補償）顯示值相同，**換成 Rank-1 並未改變 AP**。原始 TP：28（moderate/3D）、34。
逐階段診斷（diagnose_stages.py，2D IoU≥0.5 配 GT，11915 筆；只診斷不篩除）：針孔 z_est/GT 中位數 0.944（|dz| 1.62 m）→ 補償後 1.534（|dz| 11.02 m）→ 最佳化後 1.534（tight-fit 不改變）。各深度分箱補償後皆約 1.43–1.61，針孔皆約 0.92–0.98。框高／預期框高 1.071。結論：針孔幾何與固定車高假設大致可用，**約 1.6 倍的深度放大發生在補償階段**；先前推測的 height_m／固定尺寸不是主因。補償模型（Rank-1，CARLA 相機設定訓練）套到 KITTI 的適用性是未驗證的推測原因，尚未做對照實驗（例如關閉補償）。
修正：diagnose_stages.py 讀 pred_meta.csv 有 UTF-8 BOM，原 `encoding='utf-8'` 造成 KeyError，改為 utf-8-sig（腳本跑完後我另行重跑診斷）。
限制：只跑一次；未關閉補償對照、未重算 AP；pred/ 與 pred_meta.csv 未入庫（在 ~/eval_kitti/build/results/kitti_new_20261206_1059/）；計畫書表14 不要採用。第一次（舊補償）結果仍在 results/kitti_new_20261206_1023/。檔案：results/kitti_new_20261206_1059_rank1/。

