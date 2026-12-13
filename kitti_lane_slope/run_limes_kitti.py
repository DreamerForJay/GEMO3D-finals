"""用爬坡隊 LIMES（lane-width-road-elevation）的車道線流程跑完整 KITTI object training（7481 張）。

每張影像輸出：
  theta0_deg     近場路面相對相機光軸的俯仰（LIMES 定義：正＝相機低頭），即「相機 vs 腳下路面」
  near_vp_v      由 theta0 換回原始影像的近場地平線列：v = cy - fy*tan(theta0)
  pitch_near/far LIMES 前方坡度剖面在最近／最遠可見距離的坡度（相對光軸，正＝上坡）
  grade_change   pitch_far - pitch_near：前方路面相對腳下路面的坡度變化（度）
  far_vp_v       遠處路面的地平線列：v = cy - fy*tan(pitch_far)
以及偵測狀態（有沒有自車道線對、車道寬來源、尺度檢查、為何不輸出）。

KITTI 前處理：LIMES 假設主點在影像中心，所以先把影像平移，讓 (cx, cy) 落在中心（純平移單應，
焦距不變），再縮到 512x1024；f_x、f_y 依縮放比例換算。相機高 1.65 m（KITTI 官方規格）。
權重：CLRNet 公開 culane_dla34（不是爬坡隊在 OpenLane 微調的 ft_B_full_ep10），因此依其設定只輸出到 20 m。

用法：
  ~/Documents/ext/limes-venv/bin/python kitti_lane_slope/run_limes_kitti.py \
      --limes ~/Documents/ext/lane-width-road-elevation --kitti ~/KITTI_ROOT/training \
      --out results/kitti_slope_20261213/limes_kitti.csv [--ids 000150,000792] [--limit N]
"""
import argparse
import csv
import io
import os
import sys
import time

import numpy as np
from PIL import Image

KITTI_CAM_H = 1.65
RESIZE = (512, 1024)  # (H, W)，LIMES 預設


def read_p2(path):
    for line in open(path):
        if line.startswith('P2:'):
            v = np.array(line.split()[1:], float).reshape(3, 4)
            return v[0, 0], v[1, 1], v[0, 2], v[1, 2]
    raise ValueError(path)


def centered(img, cx, cy):
    """平移影像使主點落在影像中心；回傳 BytesIO（PNG）。"""
    W, H = img.size
    dx, dy = W / 2.0 - cx, H / 2.0 - cy
    out = img.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy), resample=Image.BILINEAR)
    buf = io.BytesIO()
    out.save(buf, format='PNG')
    buf.seek(0)
    return buf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limes', required=True)
    ap.add_argument('--kitti', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ids', default='')
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()

    sys.path.insert(0, a.limes)
    from utils.env_setup import setup_env
    setup_env()
    import yaml
    from libs.inference.lane_detector import CLRNet
    from libs.inference.pipeline_clrnet import infer_one_clrnet
    from libs.inference.pitch_estimation import NearfieldWidthCalibrator

    cfg = yaml.safe_load(open(os.path.join(a.limes, 'config/inference_road_lane_segmentation.yaml'), encoding='utf-8'))
    ccfg = yaml.safe_load(open(os.path.join(a.limes, 'config/lane_detector_clrnet.yaml'), encoding='utf-8'))
    fit, lf, pe = ccfg['fitting'], cfg['lane_fitting'], cfg['pitch_estimation']
    detector, cut_frac, mode = CLRNet.from_config(ccfg['clrnet'], device='cuda')
    opts = dict(cut_frac=cut_frac, detector_mode=mode, tail=fit['tail'], refine=fit['refine'],
                nearfield_source=fit['nearfield_source'], ego_guard=fit['ego_guard'],
                keep_wide=fit['keep_wide'], scale_tolerance=fit['scale_tolerance'],
                widening_cut=fit['widening_cut'], max_depth_m=fit['max_depth_m'],
                samples_per_meter=lf['samples_per_meter'], method=pe['method'],
                last_resort_lane_width=fit['last_resort_lane_width'], return_debug=True)

    img_dir, cal_dir = os.path.join(a.kitti, 'image_2'), os.path.join(a.kitti, 'calib')
    ids = a.ids.split(',') if a.ids else sorted(f[:-4] for f in os.listdir(img_dir) if f.endswith('.png'))
    if a.limit:
        ids = ids[:a.limit]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    cols = ['image', 'W', 'H', 'fx', 'fy', 'cx', 'cy', 'n_lanes', 'has_pair', 'ego_guard',
            'nf_theta0_deg', 'nf_quality_ok', 'nf_width_m', 'nf_n_points',
            'w_real_status', 'scale_check', 'output', 'z_min', 'z_max', 'widening_cut_m',
            'pitch_near_deg', 'pitch_far_deg', 'grade_change_deg', 'height_far_rel_m',
            'near_vp_v', 'far_vp_v', 'sec']
    t0 = time.time()
    with open(a.out, 'w', newline='') as fo:
        w = csv.DictWriter(fo, cols)
        w.writeheader()
        for k, iid in enumerate(ids):
            ts = time.time()
            fx, fy, cx, cy = read_p2(os.path.join(cal_dir, iid + '.txt'))
            img = Image.open(os.path.join(img_dir, iid + '.png')).convert('RGB')
            Wo, Ho = img.size
            sx, sy = RESIZE[1] / Wo, RESIZE[0] / Ho
            f_x, f_y = fx * sx, fy * sy
            cal = NearfieldWidthCalibrator(f_x, f_y, RESIZE[0], KITTI_CAM_H, sequence=False)
            res = infer_one_clrnet(detector, centered(img, cx, cy), RESIZE, lf['num_samples'],
                                   f_x, f_y, KITTI_CAM_H, w_real_calibrator=cal, **opts)
            dbg, pc, est = res['debug'], res['pitch_curve'], cal.last_estimate
            r = dict(image=iid, W=Wo, H=Ho, fx=fx, fy=fy, cx=cx, cy=cy, n_lanes=dbg['n_lanes'],
                     has_pair=int(dbg['left_curve'] is not None and dbg['right_curve'] is not None),
                     ego_guard=res['ego_guard'], w_real_status=res['w_real_status'],
                     scale_check=res['scale_check'], widening_cut_m=res['widening_cut_m'])
            if est is not None:
                th = est['theta0_deg']
                r.update(nf_theta0_deg=th, nf_quality_ok=int(est['quality_ok']),
                         nf_width_m=est['w_real_z0'], nf_n_points=est['n_points'],
                         near_vp_v=cy - fy * np.tan(np.radians(th)) if np.isfinite(th) else '')
            out = pc['pitch_at'] is not None and len(pc['z_samples']) > 0
            r['output'] = int(out)
            if out:
                z, p, y = (np.asarray(pc[k2]) for k2 in ('z_samples', 'pitch_samples', 'y_samples'))
                r.update(z_min=z[0], z_max=z[-1], pitch_near_deg=p[0], pitch_far_deg=p[-1],
                         grade_change_deg=p[-1] - p[0], height_far_rel_m=y[-1] + KITTI_CAM_H,
                         far_vp_v=cy - fy * np.tan(np.radians(p[-1])))
            r['sec'] = round(time.time() - ts, 3)
            w.writerow({c: (f'{v:.5f}' if isinstance(v, (float, np.floating)) else v)
                        for c, v in r.items()})
            if k % 200 == 0:
                fo.flush()
                print(f'{k + 1}/{len(ids)} {time.time() - t0:.0f}s', flush=True)
    print('done', len(ids), f'{time.time() - t0:.0f}s')


if __name__ == '__main__':
    main()
