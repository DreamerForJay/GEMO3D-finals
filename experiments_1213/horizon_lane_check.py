#!/usr/bin/env python3
"""用爬坡隊（LIMES）的自車道線流程估近場／遠場地平線，畫在 KITTI 影像上（動機圖候選）。
需要：lane-width-road-elevation 專案、CLRNet 原始碼與權重（見該專案 docs/integration.md）。
用法（在 lane-width-road-elevation 目錄）：
  uv run --no-sync python /path/horizon_lane_check.py --kitti_root ~/KITTI_ROOT --ids 000150 005210 --out horizon_out
  ids 建議用 kitti_slope_stats.py 的 worst 清單。
紫線＝光心高度 cy（水平相機的地平線）；綠線＝近場路面地平線；橘線＝遠段(30 m)路面地平線。
尚未在實機測試。"""
import argparse, math, sys, tempfile
from pathlib import Path
import yaml
from PIL import Image, ImageDraw
sys.path.insert(0, '.')
from libs.inference.lane_detector import CLRNet
from libs.inference.pipeline_clrnet import infer_one_clrnet
from libs.inference.pitch_estimation import width_calibrator

ap = argparse.ArgumentParser()
ap.add_argument('--kitti_root', required=True); ap.add_argument('--ids', nargs='+', required=True)
ap.add_argument('--out', default='horizon_out'); ap.add_argument('--cam_height', type=float, default=1.65)
a = ap.parse_args()
cfg = yaml.safe_load(open('config/inference_road_lane_segmentation.yaml', encoding='utf-8'))
ccfg = yaml.safe_load(open('config/lane_detector_clrnet.yaml', encoding='utf-8'))
fit, lf, pe = ccfg['fitting'], cfg['lane_fitting'], cfg['pitch_estimation']
H, W = cfg['input']['resize_size']
detector, cut_frac, mode = CLRNet.from_config(ccfg['clrnet'], device='cuda')
opts = dict(cut_frac=cut_frac, detector_mode=mode, tail=fit['tail'], refine=fit['refine'],
            nearfield_source=fit['nearfield_source'], ego_guard=fit['ego_guard'], keep_wide=fit['keep_wide'],
            scale_tolerance=fit['scale_tolerance'], widening_cut=fit['widening_cut'], max_depth_m=fit['max_depth_m'],
            samples_per_meter=lf['samples_per_meter'], method=pe['method'], last_resort_lane_width=fit['last_resort_lane_width'])
tr = Path(a.kitti_root).expanduser() / 'training'
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
for i in a.ids:
    P2 = [float(x) for x in next(l for l in (tr / 'calib' / f'{i}.txt').read_text().splitlines() if l.startswith('P2:')).split()[1:]]
    fx, fy, cx, cy = P2[0], P2[5], P2[2], P2[6]
    img = Image.open(tr / 'image_2' / f'{i}.png').convert('RGB')
    # LIMES 要求主點在影像中心：以 (cx,cy) 為中心裁切
    hw, hh = min(cx, img.width - cx), min(cy, img.height - cy)
    crop = img.crop((round(cx - hw), round(cy - hh), round(cx + hw), round(cy + hh)))
    fx_r, fy_r = fx * W / crop.width, fy * H / crop.height
    with tempfile.TemporaryDirectory() as t:
        p = str(Path(t) / 'c.png'); crop.save(p)
        cal = width_calibrator(fit['width_filter'], fx_r, fy_r, H, a.cam_height)
        res = infer_one_clrnet(detector, p, (H, W), lf['num_samples'], fx_r, fy_r, a.cam_height, w_real_calibrator=cal, **opts)
    pc = res['pitch_curve']
    if pc['pitch_at'] is None:
        print(i, 'no output:', res.get('w_real_status'), res.get('scale_check')); continue
    z0 = max(pc['z_samples'][0], 8.0); z1 = min(pc['z_samples'][-1], 30.0)
    near, far = float(pc['pitch_at'](z0)), float(pc['pitch_at'](z1))
    d = ImageDraw.Draw(img)
    for val, color in ((0.0, (150, 40, 220)), (near, (40, 180, 60)), (far, (240, 130, 20))):
        v = cy - fy * math.tan(math.radians(val))
        d.line([(0, v), (img.width, v)], fill=color, width=2)
    img.save(out / f'{i}_horizon.png')
    print(f'{i}: near_pitch={near:+.2f} deg @ {z0:.0f} m, far_pitch={far:+.2f} deg @ {z1:.0f} m')
