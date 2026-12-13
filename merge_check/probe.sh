#!/usr/bin/env bash
# 唯讀蒐證：不修改任何檔案。輸出請先人工看過（本庫公開）再 commit。
echo "== date"; date
echo "== gpu"; nvidia-smi --query-gpu=name,memory.total --format=csv 2>/dev/null
echo "== repos"
find "$HOME" -maxdepth 4 -type d \( -iname 'GEMO3D*' -o -iname 'lane-width*' -o -iname 'CLRNet' \) 2>/dev/null | while read -r d; do
  echo "-- $d"
  git -C "$d" remote -v 2>/dev/null | sed -E 's#//[^/@]*@#//#' | head -2
  git -C "$d" log --oneline -1 2>/dev/null
  git -C "$d" status --short 2>/dev/null | head -15
done
echo "== integration keywords"
grep -rIl --include='*.py' -E 'infer_one_clrnet|pitch_curve|road_profile' "$HOME/Documents" "$HOME/Desktop" 2>/dev/null | head -30
echo "== weights / compensation (names only)"
find "$HOME/Documents" "$HOME/Desktop" -maxdepth 6 \( -name '*rank_ratio*.pkl' -o -name '*ft_B*.pth' -o -name 'culane*.pth' -o -name 'yolo*.pt' -o -name 'HC.pth' -o -name 'L.pth' \) 2>/dev/null | head -30
echo "== datasets"
for d in "$HOME/KITTI_ROOT" /home/e114/KITTI_ROOT; do
  [ -d "$d/training" ] && for s in image_2 label_2 velodyne calib meta; do
    [ -d "$d/training/$s" ] && echo "$d/training/$s: $(ls "$d/training/$s" | wc -l)"
  done
done
echo "== python envs"
for p in "$HOME"/anaconda3/envs/*/bin/python; do
  [ -x "$p" ] && echo "$p $("$p" -c 'import sys;print(sys.version.split()[0],end=" ")
try:
  import torch;print("torch",torch.__version__,"cuda",torch.cuda.is_available())
except Exception as e: print("no torch")' 2>/dev/null)"
done
