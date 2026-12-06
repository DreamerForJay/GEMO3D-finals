# 實際執行的版本（與 kitti_new_inference/run_kitti_val.sh 的差異見 RESULTS.md）
set -eo pipefail
OUT=/home/e114/eval_kitti/build/results/kitti_new_20261206_1023
G=$HOME/Documents/GEMO3D; COMP=$HOME/Desktop/mono3d/comp/14_1.65_skoda_superb.pkl
cd $G
export EGONET_ROOT=$G/EgoNet-master EGONET_CFG="$G/EgoNet-master/configs/KITTI_inference:test_submission.yml"
PY=$HOME/anaconda3/envs/mono3d/bin/python
git rev-parse HEAD > $OUT/git_commit.txt
$PY -m pip freeze > $OUT/pip_freeze.txt; nvidia-smi > $OUT/nvidia_smi.txt || true
sha256sum $HOME/Desktop/mono3d/yolo11n.pt $COMP $HOME/Desktop/mono3d/weights/egonet/*.pth > $OUT/weights_sha256.txt
$PY gemo3d.py --kitti_root $HOME/KITTI_ROOT --split val --out_dir $OUT --yolo_weights $HOME/Desktop/mono3d/yolo11n.pt --egonet_weights $HOME/Desktop/mono3d/weights/egonet --dims_source fixed --fixed_dims_hwl 1.52,1.64,3.86 --height_m 1.52 --force_veh_type sedan --vt_comp_pkl_map "compact=-,sedan=$COMP,suv=-,van=-" --proj_center_source pred_reproj_geom_x --proj_refine_iters 3 --tightfit --tightfit_max_nfev 15 --tightfit_k 50 --conf 0.25 --imgsz 1280 --device cuda:0 --half --pred_meta_csv $OUT/pred_meta.csv
echo INFERENCE_DONE
