"""用 KITTI 3D 標註統計整個 object training（7481 張）的「前方路面高低」分佈（不靠車道線）。

KITTI label_2 的 location (x, y, z) 是物體底面中心在相機座標的位置（y 向下為正）。
相機離地 1.65 m，所以若路面平且相機水平，車底 y ≈ 1.65。定義
    e = 1.65 - y            車底處路面比「相機正下方的水平面」高多少（m，正＝較高／上坡）
    alpha = atan(e / z)      從相機看，這個高低差等效的角度（度）＝光軸俯仰＋路面坡度的合效果
只用 Car / Van / Truck、截斷 <= 0.3、遮擋 <= 1、深度 5–70 m 的標註。
每張影像再以過原點的最小平方 e = tan(a)·z 求一個等效角 a_img（至少 2 台車）。

輸出 results/kitti_slope_20261213/label_elevation_objects.csv、label_elevation_images.csv、label_elevation_summary.json
用法：python kitti_lane_slope/kitti_label_elevation.py --kitti ~/KITTI_ROOT/training
"""
import argparse
import csv
import json
import os

import numpy as np

H_CAM = 1.65
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results/kitti_slope_20261213')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kitti', required=True)
    a = ap.parse_args()
    lab = os.path.join(a.kitti, 'label_2')
    objs, imgs = [], []
    for f in sorted(os.listdir(lab)):
        iid = f[:-4]
        rows = []
        for line in open(os.path.join(lab, f)):
            p = line.split()
            if p[0] not in ('Car', 'Van', 'Truck'):
                continue
            trunc, occ = float(p[1]), int(p[2])
            x, y, z = map(float, p[11:14])
            if trunc > 0.3 or occ > 1 or not (5 <= z <= 70):
                continue
            e = H_CAM - y
            rows.append((iid, p[0], z, x, y, e, np.degrees(np.arctan2(e, z))))
        objs += rows
        if len(rows) >= 2:
            z = np.array([r[2] for r in rows]); e = np.array([r[5] for r in rows])
            t = float((z * e).sum() / (z * z).sum())
            res = e - t * z
            imgs.append((iid, len(rows), np.degrees(np.arctan(t)), float(z.max()),
                         float(e[np.argmax(z)]), float(np.sqrt(np.mean(res ** 2)))))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'label_elevation_objects.csv'), 'w', newline='') as fo:
        w = csv.writer(fo); w.writerow(['image', 'type', 'z', 'x', 'y', 'e_m', 'alpha_deg'])
        w.writerows([(r[0], r[1], f'{r[2]:.2f}', f'{r[3]:.2f}', f'{r[4]:.2f}', f'{r[5]:.3f}', f'{r[6]:.4f}') for r in objs])
    with open(os.path.join(OUT, 'label_elevation_images.csv'), 'w', newline='') as fo:
        w = csv.writer(fo); w.writerow(['image', 'n_cars', 'a_img_deg', 'z_far', 'e_far_m', 'fit_rms_m'])
        w.writerows([(r[0], r[1], f'{r[2]:.4f}', f'{r[3]:.2f}', f'{r[4]:.3f}', f'{r[5]:.3f}') for r in imgs])

    al = np.array([r[6] for r in objs]); ai = np.array([r[2] for r in imgs])
    z = np.array([r[2] for r in objs]); e = np.array([r[5] for r in objs])

    def st(v):
        q = np.percentile(v, [1, 5, 25, 50, 75, 95, 99])
        return dict(n=int(len(v)), mean=float(v.mean()), std=float(v.std(ddof=1)), min=float(v.min()), max=float(v.max()),
                    p1=q[0], p5=q[1], p25=q[2], p50=q[3], p75=q[4], p95=q[5], p99=q[6],
                    frac_abs_gt_0p5=float((abs(v) > 0.5).mean()), frac_abs_gt_1=float((abs(v) > 1).mean()),
                    frac_abs_gt_2=float((abs(v) > 2).mean()))
    bins = {}
    for lo, hi in [(5, 10), (10, 20), (20, 30), (30, 40), (40, 50), (50, 70)]:
        m = (z >= lo) & (z < hi)
        bins[f'{lo}-{hi}'] = dict(n=int(m.sum()), e_mean=float(e[m].mean()), e_std=float(e[m].std(ddof=1)),
                                  e_p5=float(np.percentile(e[m], 5)), e_p95=float(np.percentile(e[m], 95)),
                                  alpha_std=float(al[m].std(ddof=1)))
    s = dict(per_object_alpha_deg=st(al), per_image_a_deg=st(ai), e_by_depth=bins,
             images_total=len(os.listdir(lab)), images_with_2plus=len(imgs))
    json.dump(s, open(os.path.join(OUT, 'label_elevation_summary.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(s, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
