#!/usr/bin/env bash
# GEMO3D 在 KITTI 驗證集的「新推論」（現行版本，不使用任何 GT 輸入）
# 用法：在實驗室伺服器（NoMachine 開終端機）執行  bash kitti_new_inference/run_kitti_val.sh 2>&1 | tee run.log
# 先修改下面「必改」的路徑；其餘沿用 GEMO3D README 第13、18節的建議設定。
set -euo pipefail

########## 必改 ##########
GEMO_DIR=$HOME/Desktop/GEMO3D                 # git clone https://github.com/DreamerForJay/GEMO3D 的位置
KITTI_ROOT=/home/e114/KITTI_ROOT              # 內含 training/image_2、calib、label_2 與 ImageSets/val.txt
EVAL_BIN=/home/e114/eval_kitti/build/evaluate_object_3d_offline   # KITTI 官方評估程式（請確認檔名）
YOLO_W=$GEMO_DIR/weights/yolo11n.pt           # 與 CARLA 實驗相同的 YOLO 權重
EGONET_W=$GEMO_DIR/weights/egonet
# sedan 補償模型：GEMO3D 程式碼預設指向 ~/Desktop/mono3d/comp/14_1.65_skoda_superb.pkl（Škoda Superb、相機高1.65 m）；找不到時退回 repo 內 models/
COMP_MODEL=/home/e114/Desktop/mono3d/comp/14_1.65_skoda_superb.pkl
[ -e "$COMP_MODEL" ] || COMP_MODEL=$GEMO_DIR/models/sed_rank_ratio_linear_model.pkl
##########################
STAMP=$(date +%Y%m%d_%H%M)
OUT=/home/e114/eval_kitti/build/results/kitti_new_${STAMP}
mkdir -p "$OUT"

# 先檢查路徑，缺什麼馬上停
for p in "$GEMO_DIR/gemo3d.py" "$KITTI_ROOT/training/image_2" "$KITTI_ROOT/training/calib" \
         "$KITTI_ROOT/training/label_2" "$KITTI_ROOT/ImageSets/val.txt" "$YOLO_W" "$EGONET_W" "$COMP_MODEL"; do
  [ -e "$p" ] || { echo "找不到：$p  → 請修改腳本上方路徑"; exit 1; }
done
echo "KITTI val 張數：$(wc -l < "$KITTI_ROOT/ImageSets/val.txt")"

source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate gemo3d
cd "$GEMO_DIR"
export EGONET_ROOT="$GEMO_DIR/EgoNet-master"
export EGONET_CFG="$GEMO_DIR/EgoNet-master/configs/KITTI_inference:test_submission.yml"

# 紀錄版本與環境（審查要求可重現）
git rev-parse HEAD > "$OUT/git_commit.txt"
pip freeze > "$OUT/pip_freeze.txt"
nvidia-smi > "$OUT/nvidia_smi.txt" || true
sha256sum "$YOLO_W" "$COMP_MODEL" > "$OUT/weights_sha256.txt"
cp "$0" "$OUT/run_kitti_val.sh"

# 推論：設定與 README 13.2 的 CARLA 設定一致（固定 sedan 尺寸、Rank-1 補償、tight-fit），不使用 GT
python gemo3d.py \
  --kitti_root "$KITTI_ROOT" \
  --split val \
  --out_dir "$OUT" \
  --yolo_weights "$YOLO_W" \
  --egonet_weights "$EGONET_W" \
  --dims_source fixed \
  --fixed_dims_hwl 1.52,1.64,3.86 \
  --height_m 1.52 \
  --force_veh_type sedan \
  --vt_comp_pkl_map "compact=-,sedan=$COMP_MODEL,suv=-,van=-" \
  --proj_center_source pred_reproj_geom_x \
  --proj_refine_iters 3 \
  --tightfit --tightfit_max_nfev 15 --tightfit_k 50 \
  --conf 0.25 --imgsz 1280 \
  --device cuda:0 --half \
  --pred_meta_csv "$OUT/pred_meta.csv"

# 官方評估：AP3D / APBEV（Car；Easy/Moderate/Hard）
"$EVAL_BIN" "$KITTI_ROOT/training/label_2" "$OUT/pred" | tee "$OUT/eval_stdout.txt"
python "$(dirname "$0")/summarize_ap.py" "$OUT/pred/plot" | tee "$OUT/ap_summary.txt"
echo "完成。請把整個資料夾打包回傳：$OUT"
