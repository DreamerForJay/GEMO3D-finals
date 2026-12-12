#!/usr/bin/env python3
"""KITTI 全資料集的路面俯仰／坡度變化分佈（回應 1213 會議：不要只看 13 張）。

優先用光達 velodyne（training/velodyne/*.bin）估路面；沒有光達時退回用 label_2 車輛底部中心（較不可靠，會標示 source）。
  near_pitch_deg  : 近段 5–20 m 路面相對相機光軸的俯仰角（正＝前方路面往上）
  slope_change_deg: 遠段 20–40 m 減近段（正＝前方開始上坡）
用法： python3 kitti_slope_stats.py --kitti_root ~/KITTI_ROOT --out slope_out
"""
import argparse, csv, math
from pathlib import Path
import numpy as np


def read_calib(p):
    d = {}
    for line in Path(p).read_text().splitlines():
        if ':' in line:
            k, v = line.split(':', 1); d[k.strip()] = np.array([float(x) for x in v.split()])
    return d


def theil_sen(x, y):
    i, j = np.triu_indices(len(x), 1)
    dx = x[j] - x[i]; ok = np.abs(dx) > 1e-6
    k = np.median((y[j] - y[i])[ok] / dx[ok])
    return k, np.median(y - k * x)


def ground_bins(xyz, zmin, zmax, step=1.5, half_width=2.0):
    """相機座標 (X 右, Y 下, Z 前)。每個距離分箱取走廊內最低處附近點的中位數當路面。"""
    zs, ys = [], []
    for z0 in np.arange(zmin, zmax, step):
        m = (np.abs(xyz[:, 0]) < half_width) & (xyz[:, 2] >= z0) & (xyz[:, 2] < z0 + step) & (xyz[:, 1] > 0.5) & (xyz[:, 1] < 4.0)
        if m.sum() < 15:
            continue
        y = xyz[m, 1]
        low = np.percentile(y, 90)                      # Y 向下，大值＝低處
        g = y[np.abs(y - low) < 0.15]
        zs.append(z0 + step / 2); ys.append(np.median(g))
    return np.array(zs), np.array(ys)


def fit_from_velodyne(vel, cal):
    pts = np.fromfile(vel, dtype=np.float32).reshape(-1, 4)[:, :3]
    Tr = cal['Tr_velo_to_cam'].reshape(3, 4); R0 = cal['R0_rect'].reshape(3, 3)
    xyz = (R0 @ (Tr[:, :3] @ pts.T + Tr[:, 3:4])).T
    out = {}
    for name, a, b in (('near', 5, 20), ('far', 20, 40)):
        z, y = ground_bins(xyz, a, b)
        if len(z) >= 4 and z.max() - z.min() >= 6:
            out[name] = theil_sen(z, y)[0]
    return out


def fit_from_labels(label):
    p = []
    for s in Path(label).read_text().split('\n'):
        f = s.split()
        if f and f[0] in ('Car', 'Van') and abs(float(f[11])) < 8:
            p.append((float(f[13]), float(f[12])))       # (Z, Y 底部)
    if len(p) < 3:
        return {}
    z, y = np.array(p).T
    if z.max() - z.min() < 10:
        return {}
    return {'near': theil_sen(z, y)[0]}


def deg(slope_y_down):
    return math.degrees(math.atan(-slope_y_down))        # Y 向下 → 往上坡為正


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kitti_root', required=True); ap.add_argument('--split', default=None, help='ImageSets 檔；預設全部')
    ap.add_argument('--out', default='slope_out')
    a = ap.parse_args()
    tr = Path(a.kitti_root).expanduser() / 'training'
    ids = (Path(a.split).read_text().split() if a.split else sorted(p.stem for p in (tr / 'calib').glob('*.txt')))
    rows = []
    for n, i in enumerate(ids):
        vel = tr / 'velodyne' / f'{i}.bin'
        if vel.exists():
            fit, src = fit_from_velodyne(vel, read_calib(tr / 'calib' / f'{i}.txt')), 'velodyne'
        else:
            fit, src = fit_from_labels(tr / 'label_2' / f'{i}.txt'), 'labels'
        if 'near' not in fit:
            continue
        near = deg(fit['near']); change = deg(fit['far']) - near if 'far' in fit else float('nan')
        rows.append(dict(image_id=i, source=src, near_pitch_deg=round(near, 3), slope_change_deg=round(change, 3)))
        if n % 500 == 0:
            print(n, '/', len(ids), flush=True)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if not rows:
        print('沒有可用影像（缺 velodyne 且標註車輛不足）'); return
    with (out / 'kitti_slope_per_image.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    lines = [f'images_total={len(ids)} usable={len(rows)} sources={sorted({r["source"] for r in rows})}']
    for key in ('near_pitch_deg', 'slope_change_deg'):
        v = np.array([r[key] for r in rows], float); ok = ~np.isnan(v); v = v[ok]
        if not len(v):
            continue
        q = np.percentile(v, [1, 5, 50, 95, 99])
        lines.append(f'{key}: n={len(v)} mean={v.mean():.3f} sd={v.std():.3f} min={v.min():.3f} max={v.max():.3f} p1/p5/p50/p95/p99=' + '/'.join(f'{x:.3f}' for x in q))
        h, e = np.histogram(v, bins=np.arange(-6, 6.5, 0.5))
        lines += [f'  {e[k]:+.1f}~{e[k+1]:+.1f}: {h[k]}' for k in range(len(h))]
        lines.append(f'  |{key}| worst 10: ' + ', '.join(f"{r['image_id']}({r[key]:+.2f})" for r in sorted((r for r in rows if not math.isnan(r[key])), key=lambda r: -abs(r[key]))[:10]))
        try:
            import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
            plt.figure(figsize=(6, 3.5), dpi=200); plt.hist(v, bins=np.arange(-6, 6.25, 0.25), color='#3F78C9')
            plt.xlabel(key + ' (deg)'); plt.ylabel('images'); plt.tight_layout(); plt.savefig(out / f'hist_{key}.png'); plt.close()
        except ImportError:
            pass
    (out / 'summary.txt').write_text('\n'.join(lines) + '\n'); print('\n'.join(lines))
    print('注意：worst 清單要逐張看原圖確認（光達走廊內可能有分隔島、停放車輛、路緣）。')


if __name__ == '__main__':
    main()
