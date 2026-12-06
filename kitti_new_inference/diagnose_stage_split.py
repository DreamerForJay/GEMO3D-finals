# 把深度誤差拆成四階段：針孔 → 補償（z_est−comp_init，未 tight-fit）→ tight-fit 後 z_pre_fb → z_final。
# 只診斷、不篩除；2D IoU>=0.5 配 GT Car。最後一行「針孔×比例」為樣本內示範，不是正式結果。
# 用法：python diagnose_stage_split.py <含 pred_meta.csv 的資料夾> <KITTI_ROOT>
import csv, os, sys, numpy as np
OUT, K = sys.argv[1], os.path.expanduser(sys.argv[2])
rows = list(csv.DictReader(open(os.path.join(OUT, 'pred_meta.csv'), encoding='utf-8-sig')))
def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1])); i = ix*iy
    return i / ((a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - i + 1e-9)
by = {}
for r in rows: by.setdefault(r['image_id'], []).append(r)
rec = []
for iid, prs in by.items():
    gts = [l.split() for l in open(f'{K}/training/label_2/{iid}.txt') if l.startswith('Car')]
    used = set()
    for r in sorted(prs, key=lambda r: -float(r['yolo_conf'])):
        b = [float(r[k]) for k in ('x1','y1','x2','y2')]
        best = max(((iou(b, [float(x) for x in g[4:8]]), j) for j, g in enumerate(gts) if j not in used), default=(0, -1))
        if best[0] >= 0.5:
            used.add(best[1]); zg = float(gts[best[1]][13])
            rec.append((zg, float(r['z_est']), float(r['comp_init']), float(r['z_pre_fb']), float(r['z_final']), r['used_ground_y']))
A = np.array([x[:5] for x in rec]); zg = A[:,0]
stages = {'1 針孔 z_est': A[:,1], '2 補償後 z_est−comp（未 tight-fit）': np.maximum(0.5, A[:,1]-A[:,2]), '3 tight-fit 後 z_pre_fb': A[:,3], '4 最終 z_final': A[:,4]}
print('配對', len(rec), 'used_ground_y 分布', {k: sum(1 for x in rec if x[5]==k) for k in set(x[5] for x in rec)})
print('補償量 comp 中位', np.median(A[:,2]).round(2), 'm；comp/z_est 中位', np.median(A[:,2]/A[:,1]).round(3))
for n, z in stages.items():
    m5 = (zg >= 5) & (zg <= 40)
    print(f'{n:34s} z/GT 中位 {np.median(z/zg):.3f}  |dz| 中位 {np.median(abs(z-zg)):.2f} m  5–40m MAE {np.mean(abs(z[m5]-zg[m5])):.2f} m  偏差 {np.mean(z[m5]-zg[m5]):+.2f} m')
# 只用針孔 + 單一比例校正（示範，比例用中位數，非嚴格交叉驗證）
s = np.median(zg / A[:,1]); z = A[:,1]*s; m5 = (zg >= 5) & (zg <= 40)
print(f'針孔×{s:.3f}（全體中位數比例，僅示範）       5–40m MAE {np.mean(abs(z[m5]-zg[m5])):.2f} m')
for a, b in ((0,10),(10,20),(20,30),(30,40),(40,80)):
    m = (zg>=a)&(zg<b)
    print(f'  {a:>2}-{b:<2} m n={m.sum():5d}  針孔 {np.median(A[m,1]/zg[m]):.3f}  補償 {np.median((A[m,1]-A[m,2])/zg[m]):.3f}  tight-fit {np.median(A[m,3]/zg[m]):.3f}')
