#!/usr/bin/env bash
# GEMO3D 在 KITTI 驗證集的「新推論」（現行版本，不使用任何 GT 輸入）。
# 2026-12-06 依第一次實跑的錯誤修正（見 ../RESULTS.md 與 ../results/kitti_new_20261206_1023/run_as_executed.sh）：
#   1. GEMO3D 資料夾、conda 環境、權重位置改為「自動偵測」，不再寫死 ~/Desktop/GEMO3D 與 conda env gemo3d。
#   2. 評估改為 kitti_eval 的實際用法：results/<name>/data 軟連結 → ./evaluate_object <name> val。
#   3. 補償模型：原腳本預設的 14_1.65_skoda_superb.pkl 其實是「舊版加法補償 (angle_depth_error_additive_legacy)」，
#      不是 Rank-1 比例模型；現在預設找 *rank_ratio*.pkl，找不到就停止（要用舊模型須明講 ALLOW_LEGACY=1）。
# 用法： bash run_kitti_val.sh 2>&1 | tee run.log
# 可用環境變數覆寫： GEMO_DIR KITTI_ROOT PY YOLO_W EGONET_W COMP_MODEL EVAL_DIR ALLOW_LEGACY=1 TAG=名稱 TIGHTFIT=0 FIXED_GROUND_Y=1.65
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)

first_existing() { for p in "$@"; do [ -n "$p" ] && [ -e "$p" ] && { echo "$p"; return 0; }; done; return 1; }

GEMO_DIR=${GEMO_DIR:-$(first_existing "$HOME/Documents/GEMO3D" "$HOME/Desktop/GEMO3D" || true)}
KITTI_ROOT=${KITTI_ROOT:-$(first_existing "$HOME/KITTI_ROOT" "/home/e114/KITTI_ROOT" || true)}
PY=${PY:-$(first_existing "$HOME/anaconda3/envs/gemo3d/bin/python" "$HOME/anaconda3/envs/mono3d/bin/python" "$(command -v python3 || true)" || true)}
YOLO_W=${YOLO_W:-$(first_existing "$HOME/Desktop/mono3d/yolo11n.pt" "$GEMO_DIR/weights/yolo11n.pt" || true)}
EGONET_W=${EGONET_W:-$(first_existing "$HOME/Desktop/mono3d/weights/egonet" "$GEMO_DIR/weights/egonet" || true)}
EVAL_DIR=${EVAL_DIR:-$(first_existing "$HOME/eval_kitti/build" "/home/e114/eval_kitti/build" || true)}
COMP_MODEL=${COMP_MODEL:-$(find "$HOME/Desktop/mono3d" "$GEMO_DIR" "$HOME/Documents" "$KITTI_ROOT" -maxdepth 4 -name '*rank_ratio*.pkl' 2>/dev/null | grep -i -E 'sed|sedan' | head -1 || true)}
if [ -z "$COMP_MODEL" ] && [ "${ALLOW_LEGACY:-0}" = 1 ]; then
  COMP_MODEL=$HOME/Desktop/mono3d/comp/14_1.65_skoda_superb.pkl     # 舊版加法補償，僅在明確允許時使用
fi

echo "GEMO_DIR=$GEMO_DIR"; echo "KITTI_ROOT=$KITTI_ROOT"; echo "PY=$PY"; echo "YOLO_W=$YOLO_W"
echo "EGONET_W=$EGONET_W"; echo "EVAL_DIR=$EVAL_DIR"; echo "COMP_MODEL=${COMP_MODEL:-<未找到>}"

# 先檢查，缺什麼馬上停
for pair in "GEMO_DIR:$GEMO_DIR" "KITTI_ROOT:$KITTI_ROOT" "PY:$PY" "YOLO_W:$YOLO_W" "EGONET_W:$EGONET_W" "EVAL_DIR:$EVAL_DIR" "COMP_MODEL:${COMP_MODEL:-}"; do
  k=${pair%%:*}; v=${pair#*:}
  [ -n "$v" ] && [ -e "$v" ] || { echo "找不到 $k（$v）。請 export $k=實際路徑 後重跑；"\
    "$( [ "$k" = COMP_MODEL ] && echo '找 Rank-1 補償模型：find ~ -name "*rank_ratio*.pkl"；沒有就先問杰倫，或明知故犯用 ALLOW_LEGACY=1' )"; exit 1; }
done
for p in "$GEMO_DIR/gemo3d.py" "$KITTI_ROOT/training/image_2" "$KITTI_ROOT/training/calib" "$KITTI_ROOT/training/label_2" \
         "$KITTI_ROOT/ImageSets/val.txt" "$EVAL_DIR/evaluate_object"; do
  [ -e "$p" ] || { echo "找不到：$p"; exit 1; }
done
"$PY" -c "import torch, ultralytics; print('torch', torch.__version__, 'cuda', torch.cuda.is_available())" \
  || { echo "此 Python 缺 torch／ultralytics，請用 PY=... 指定有裝的環境（例如 ~/anaconda3/envs/mono3d/bin/python）"; exit 1; }
echo "KITTI val 張數：$(grep -c . "$KITTI_ROOT/ImageSets/val.txt")（空行不計）"

NAME=kitti_new_${TAG:-$(date +%Y%m%d_%H%M)}
OUT=$EVAL_DIR/results/$NAME
mkdir -p "$OUT"
cd "$GEMO_DIR"
export EGONET_ROOT="$GEMO_DIR/EgoNet-master"
export EGONET_CFG="$GEMO_DIR/EgoNet-master/configs/KITTI_inference:test_submission.yml"

# 紀錄版本與環境
git rev-parse HEAD > "$OUT/git_commit.txt" || true
"$PY" -m pip freeze > "$OUT/pip_freeze.txt" || true
nvidia-smi > "$OUT/nvidia_smi.txt" || true
sha256sum "$YOLO_W" "$COMP_MODEL" "$EGONET_W"/*.pth > "$OUT/weights_sha256.txt"
cp "$0" "$OUT/run_kitti_val.sh"

# TIGHTFIT=0 關閉位置最佳化（KITTI 無 meta 地面平面時，自由 tight-fit 會把深度推遠，見 ../RESULTS.md）
if [ "${TIGHTFIT:-1}" = 1 ]; then TF_ARGS=(--tightfit --tightfit_max_nfev 15 --tightfit_k 50); else TF_ARGS=(--tightfit_k 50); fi
# 推論：固定 sedan 尺寸、Rank-1 補償、tight-fit；不使用 GT。--height_m 是「車輛高度 H」（z_est = fy·H/框高），不是相機高度。
"$PY" gemo3d.py \
  --kitti_root "$KITTI_ROOT" --split val --out_dir "$OUT" \
  --yolo_weights "$YOLO_W" --egonet_weights "$EGONET_W" \
  --dims_source fixed --fixed_dims_hwl 1.52,1.64,3.86 --height_m 1.52 \
  --force_veh_type sedan --vt_comp_pkl_map "compact=-,sedan=$COMP_MODEL,suv=-,van=-" \
  --proj_center_source pred_reproj_geom_x --proj_refine_iters 3 \
  "${TF_ARGS[@]}" \
  ${FIXED_GROUND_Y:+--fixed_ground_y "$FIXED_GROUND_Y"} \
  --conf 0.25 --imgsz 1280 --device cuda:0 --half \
  --pred_meta_csv "$OUT/pred_meta.csv" 2>&1 | tee "$OUT/infer.log"
echo INFERENCE_DONE

# 確認實際載入的補償模型型別（必須是 rank_ratio_linear_depth_svd）
MT=$(grep -m1 "loaded comp pkl for sedan" "$OUT/infer.log" || true); echo "$MT"
if echo "$MT" | grep -q "additive_legacy"; then
  echo "警告：載入的是舊版加法補償 (angle_depth_error_additive_legacy)，不是 Rank-1。此次結果不能稱為 Rank-1 設定。"
fi

# 官方評估（kitti_eval）：results/<name>/data 軟連結，在 EVAL_DIR 執行 ./evaluate_object <name> val
ln -sfn "$OUT/pred/data" "$OUT/data"
[ -e "$EVAL_DIR/lists/val.txt" ] || { mkdir -p "$EVAL_DIR/lists"; cp "$KITTI_ROOT/ImageSets/val.txt" "$EVAL_DIR/lists/val.txt"; }
( cd "$EVAL_DIR" && ./evaluate_object "$NAME" val ) | tee "$OUT/eval_stdout.txt"
"$PY" "$HERE/summarize_ap.py" "$OUT/plot" | tee "$OUT/ap_summary.txt"

# 診斷：逐階段（針孔深度 → 補償 → 最佳化）對 GT 的偏差，只診斷不篩除
"$PY" "$HERE/diagnose_stages.py" "$OUT" "$KITTI_ROOT" | tee "$OUT/diagnose_stages.txt" || echo "（診斷腳本失敗，不影響上面的 AP 結果）"
echo "完成。請把整個資料夾回傳或 git add：$OUT（不含 pred/ 的話可省空間）"
