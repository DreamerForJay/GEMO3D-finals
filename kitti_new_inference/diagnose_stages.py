# 診斷：預測深度偏差出在哪一個階段（只診斷，不篩除任何預測）。
# 以「2D 框 IoU >= 0.5」配對 GT Car（比只看水平位置可靠），逐階段比較 z 與 GT 的比值：
#   z_est（針孔）→ z_pre_fb（補償後）→ z_final（最佳化後）；另看框高是否與「GT 車高＋GT 深度」預期一致。
# 用法： python diagnose_stages.py <OUT 資料夾（含 pred_meta.csv）> <KITTI_ROOT>
import csv, os, sys
import numpy as np

OUT, K = sys.argv[1], os.path.expanduser(sys.argv[2])
rows = list(csv.DictReader(open(os.path.join(OUT, 'pred_meta.csv'), encoding='utf-8-sig')))

def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i + 1e-9)

by_img = {}
for r in rows: by_img.setdefault(r['image_id'], []).append(r)
rec = []; n_pred = len(rows); n_gt = 0
for iid, prs in by_img.items():
    lp = f'{K}/training/label_2/{iid}.txt'
    if not os.path.exists(lp): continue
    gts = [l.split() for l in open(lp) if l.startswith('Car')]
    n_gt += len(gts)
    fy = None
    cp = f'{K}/training/calib/{iid}.txt'
    for l in open(cp):
        if l.startswith('P2'): fy = float(l.split()[6])        # P2: 3x4 展開，第 6 個數為 fy
    used = set()
    for r in sorted(prs, key=lambda r: -float(r['yolo_conf'])):
        b = [float(r[k]) for k in ('x1', 'y1', 'x2', 'y2')]
        best = max(((iou(b, [float(g[4]), float(g[5]), float(g[6]), float(g[7])]), j) for j, g in enumerate(gts) if j not in used), default=(0, -1))
        if best[0] >= 0.5:
            used.add(best[1]); g = gts[best[1]]; zg = float(g[13]); hg = float(g[8])
            rec.append(dict(zg=zg, hg=hg, fy=fy, bh=b[3] - b[1], zest=float(r['z_est']), zpre=float(r['z_pre_fb']), zfin=float(r['z_final']),
                            cinit=float(r['comp_init']), cfin=float(r['comp_final'])))
print('預測', n_pred, 'GT Car', n_gt, '以 2D IoU>=0.5 配上', len(rec))
if not rec: sys.exit(0)
A = {k: np.array([r[k] for r in rec]) for k in rec[0]}
def line(name, z): print(f'{name:22s} 中位數 z/GT = {np.median(z / A["zg"]):.3f}   中位 |dz| = {np.median(abs(z - A["zg"])):.2f} m')
line('針孔 z_est', A['zest']); line('補償後 z_pre_fb', A['zpre']); line('最佳化後 z_final', A['zfin'])
print(f'補償量 comp（m，z=z_est−comp）  初始中位 {np.median(A["cinit"]):.2f}  最終中位 {np.median(A["cfin"]):.2f}')
exp_h = A['fy'] * A['hg'] / A['zg']
print(f'框高 / 依 GT 車高與深度預期的框高 = {np.median(A["bh"] / exp_h):.3f}（接近1表示框高與固定車高假設一致；偏離表示 H 或框有系統偏差）')
print('依 GT 深度分箱（z_final/GT 中位數；z_est/GT 中位數）：')
for a, b in ((0, 10), (10, 20), (20, 30), (30, 40), (40, 80)):
    m = (A['zg'] >= a) & (A['zg'] < b)
    if m.sum(): print(f'  {a:>2}-{b:<2} m  n={m.sum():5d}  z_final/GT={np.median(A["zfin"][m] / A["zg"][m]):.3f}  z_est/GT={np.median(A["zest"][m] / A["zg"][m]):.3f}')
