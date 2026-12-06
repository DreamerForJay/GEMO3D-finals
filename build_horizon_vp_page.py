"""產生「滅點／地平線量測」離線網頁的資料：自動偵測車道線、讀 calib／meta、輸出縮圖與 data.js。

  MPLCONFIGDIR=/tmp/gemo3d-mpl /home/e114/anaconda3/envs/mono3d/bin/python build_horizon_vp_page.py
開啟：results/horizon_vp_tool/index.html（離線、雙擊即可）

自動偵測只是「預先畫好線」，供人眼確認與拖曳微調；不保證正確。
"""
import argparse, hashlib, itertools, json, math
from pathlib import Path
import cv2
import numpy as np

R = Path(__file__).resolve().parent
OUT = R / 'results/horizon_vp_tool'
CARLA = Path('/home/e114/KITTI_ROOT/pitch_oncoming_20261129_v1')
KITTI = Path('/home/e114/KITTI_ROOT/training')
# 人工挑選：直線、平坦、車道線清楚（由縮圖目視挑選，可再增減）
KITTI_IDS = [150, 792, 1350, 1356, 1450, 2202, 2907, 3142, 3450, 4129, 4693, 5210, 5727]
CARLA_CASES = ['m10', 'm05', 'p00', 'p05', 'p10']


def read_p2(p):
    for line in Path(p).read_text().splitlines():
        if line.startswith('P2:'):
            v = [float(x) for x in line.split()[1:]]
            return dict(fx=v[0], fy=v[5], cx=v[2], cy=v[6])


def line_of(s):
    a = np.cross([s[0], s[1], 1.0], [s[2], s[3], 1.0])
    return a / np.linalg.norm(a[:2])


def detect(img):
    """以線段投票找滅點，回傳 (左線段, 右線段, 支持線段數)。失敗回傳 None。"""
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    H, W = g.shape
    L = cv2.HoughLinesP(cv2.Canny(g, 60, 180), 1, np.pi / 360, 50, minLineLength=60, maxLineGap=10)
    if L is None:
        return None
    segs = []
    for x1, y1, x2, y2 in L[:, 0]:
        dx, dy = x2 - x1, y2 - y1
        if abs(dy) < 12 or not 0.4 < abs(dx / dy) < 8:  # 排除水平、垂直
            continue
        if y1 > y2:
            x1, y1, x2, y2 = x2, y2, x1, y1  # 讓 (x2,y2) 是下方端點
        segs.append((x1, y1, x2, y2, math.hypot(dx, dy), 'L' if x2 < x1 else 'R'))
    segs.sort(key=lambda s: -s[4])
    segs = segs[:60]
    left = [s for s in segs if s[5] == 'L'][:25]
    right = [s for s in segs if s[5] == 'R'][:25]
    best = None
    for a, b in itertools.product(left, right):
        v = np.cross(line_of(a), line_of(b))
        if abs(v[2]) < 1e-9:
            continue
        vx, vy = v[0] / v[2], v[1] / v[2]
        # 滅點須在兩線段上方、且水平位置合理
        if not (0.15 * W < vx < 0.85 * W) or vy > min(a[1], b[1]) + 3:
            continue
        sup = [s for s in segs if abs(line_of(s) @ [vx, vy, 1.0]) < 2.5 and s[1] > vy]
        score = sum(s[4] for s in sup)
        if best is None or score > best[0]:
            best = (score, a, b, sup)
    if best is None:
        return None
    _, a, b, sup = best
    # 支持者中，左右各取最長
    a = max([s for s in sup if s[5] == 'L'], key=lambda s: s[4])
    b = max([s for s in sup if s[5] == 'R'], key=lambda s: s[4])
    return a, b, len(sup)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def entry(kind, name, img_path, calib, meta=None):
    img = cv2.imread(str(img_path))
    H, W = img.shape[:2]
    K = read_p2(calib)
    det = detect(img)
    if det:
        a, b, n = det
        lines = [[[a[0], a[1]], [a[2], a[3]]], [[b[0], b[1]], [b[2], b[3]]]]
    else:  # 偵測失敗：放一組預設線，請使用者拖曳
        n = 0
        lines = [[[0.40 * W, K['cy'] + 40], [0.05 * W, H - 5]], [[0.60 * W, K['cy'] + 40], [0.95 * W, H - 5]]]
    gt = None
    if meta:
        gt = float(json.loads(Path(meta).read_text())['camera']['mount_rpy'][1])
    rel = f'images/{kind.lower()}_{name}.jpg'
    cv2.imwrite(str(OUT / rel), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
    srcs = {str(img_path): sha(img_path), str(calib): sha(calib)}
    if meta:
        srcs[str(meta)] = sha(meta)
    return dict(id=f'{kind}_{name}', dataset=kind, name=name, src=str(img_path), img=rel, W=W, H=H,
                fy=K['fy'], cy=K['cy'], gt_pitch=gt, auto_lines=[[[float(v) for v in p] for p in l] for l in lines],
                auto_support=n), srcs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kitti-ids', type=int, nargs='*', default=KITTI_IDS)
    a = ap.parse_args()
    (OUT / 'images').mkdir(parents=True, exist_ok=True)
    items, sources = [], {}
    for c in CARLA_CASES:
        base = CARLA / c / 'KITTIDataset_Carla/training'
        e, s = entry('CARLA', c, base / 'image_2/000000.png', base / 'calib/000000.txt', base / 'meta/000000.json')
        items.append(e); sources.update(s)
    for i in a.kitti_ids:
        n = f'{i:06d}'
        e, s = entry('KITTI', n, KITTI / f'image_2/{n}.png', KITTI / f'calib/{n}.txt')
        items.append(e); sources.update(s)
    (OUT / 'data.js').write_text('window.HVP_DATA = ' + json.dumps(items, ensure_ascii=False, indent=1) + ';\n')
    (OUT / 'sources.json').write_text(json.dumps(sources, indent=2))
    for e in items:
        (a_, b_) = e['auto_lines']
        v = np.cross(np.cross([*a_[0], 1], [*a_[1], 1]), np.cross([*b_[0], 1], [*b_[1], 1]))
        e['y'] = v[1] / v[2]; e['vx'] = v[0] / v[2]
        e['pitch'] = math.degrees(math.atan2(e['y'] - e['cy'], e['fy']))
        g = '' if e['gt_pitch'] is None else f"  meta={e['gt_pitch']:+.1f}°"
        print(f"{e['id']:14s} support={e['auto_support']:2d}  Y={e['y']:6.1f}  pitch={e['pitch']:+6.2f}°{g}")
    make_figures(items)


def make_figures(items):
    """簡報用固定圖（自動偵測結果；人工微調後請改用網頁匯出）。"""
    import csv
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    font = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    font_manager.fontManager.addfont(font)
    plt.rcParams['font.family'] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams['axes.unicode_minus'] = False
    F = OUT / 'figures'; F.mkdir(exist_ok=True)
    car = [e for e in items if e['dataset'] == 'CARLA']
    kit = [e for e in items if e['dataset'] == 'KITTI']
    kp = np.array([e['pitch'] for e in kit]); km, ks = kp.mean(), kp.std(ddof=1)
    c0 = next(e for e in car if e['gt_pitch'] == 0)
    with (OUT / 'auto_measurements.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['dataset', 'image', 'source', 'horizon_y_px', 'relative_height_pct', 'cy', 'fy',
                    'pitch_up_est_deg', 'pitch_up_gt_deg', 'auto_support_segments'])
        for e in items:
            w.writerow([e['dataset'], e['name'], e['src'], f"{e['y']:.3f}", f"{e['y'] / e['H'] * 100:.4f}", e['cy'], e['fy'],
                        f"{e['pitch']:.4f}", '' if e['gt_pitch'] is None else e['gt_pitch'], e['auto_support']])
    # 圖1：CARLA 0° vs KITTI 代表張
    rep = min(kit, key=lambda e: abs(e['pitch'] - km))
    fig, axs = plt.subplots(1, 2, figsize=(16, 3.3), layout='constrained')
    for ax, e in zip(axs, [c0, rep]):
        im = cv2.imread(str(OUT / e['img']))[:, :, ::-1]
        ax.imshow(im); ax.set_xticks([]); ax.set_yticks([])
        ax.axhline(e['cy'], color='#b620e0', ls='--', lw=2)
        ax.axhline(e['y'], color='#1e9e4a', lw=2.2)
        for l, c in zip(e['auto_lines'], ['#1f6fd1', '#d23c3c']):
            far = max(l, key=lambda q: q[1])
            ax.plot([far[0], e['vx']], [far[1], e['y']], c=c, lw=2)
        ax.plot(e['vx'], e['y'], '*', ms=16, mfc='#ffd400', mec='k')
        ttl = (f"CARLA 設定 0°　估計 {e['pitch']:+.2f}°" if e is c0 else
               f"KITTI {e['name']}（最接近平均的一張）　估計 {e['pitch']:+.2f}°")
        ax.set_title(ttl + f"　地平線 Y={e['y']:.1f}px（{e['y'] / e['H'] * 100:.1f}%）", fontsize=12)
    fig.savefig(F / 'pair_carla0_vs_kitti.png', dpi=200); plt.close(fig)
    # 圖2：方法驗證 + KITTI 分布
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.2), layout='constrained')
    g = [e['gt_pitch'] for e in car]; p = [e['pitch'] for e in car]
    a1.plot([-12, 12], [-12, 12], '--', c='0.6', lw=1)
    a1.scatter(g, p, s=80, c='#e08a1e', zorder=3)
    for x, y in zip(g, p):
        a1.annotate(f'{y:+.2f}°', (x, y), xytext=(8, -4), textcoords='offset points', fontsize=11)
    a1.set(xlim=(-12, 12), ylim=(-12, 12), xlabel='CARLA 設定的真實俯仰角（°）', ylabel='滅點法估計的俯仰角（°）',
           title=f'A. 方法驗證：最大誤差 {max(abs(a - b) for a, b in zip(g, p)):.2f}°')
    a1.grid(alpha=.25); a1.set_aspect('equal')
    ys = np.arange(len(kit))
    a2.axvspan(km - ks, km + ks, color='0.85', label=f'KITTI 平均 ± 1σ：{km:+.2f}° ± {ks:.2f}°')
    a2.axvline(km, c='#1f6fd1', lw=2)
    a2.axvline(c0['pitch'], c='#e08a1e', lw=2.5, ls='--', label=f"CARLA 0°：{c0['pitch']:+.2f}°")
    a2.scatter(kp, ys, s=55, c='#1f6fd1', zorder=3, label=f'KITTI 各張（n={len(kit)}）')
    a2.set_yticks(ys, [e['name'] for e in kit], fontsize=10); a2.invert_yaxis()
    lim = max(1.0, np.ceil(np.abs(kp).max() * 2 + .2) / 2)
    a2.set(xlim=(-lim, lim), xlabel='俯仰角（°，往上抬為正）',
           title=f"B. KITTI vs CARLA 0°：差 {km - c0['pitch']:+.2f}°（≈{abs(km - c0['pitch']) * math.pi / 180 * c0['fy']:.1f}px）")
    a2.legend(loc='lower right', fontsize=10); a2.grid(axis='x', alpha=.25)
    fig.savefig(F / 'pitch_validation_and_kitti.png', dpi=200); plt.close(fig)
    (OUT / 'auto_summary.json').write_text(json.dumps(dict(
        carla_max_abs_err_deg=max(abs(a - b) for a, b in zip(g, p)),
        kitti_n=len(kit), kitti_mean_deg=km, kitti_sd_deg=ks, kitti_min_deg=kp.min(), kitti_max_deg=kp.max(),
        carla0_est_deg=c0['pitch'], diff_kitti_minus_carla0_deg=km - c0['pitch'],
        note='auto-detected lines, not yet human-verified; single camera calib cy=172.854 for all listed images'),
        indent=2, default=float))


if __name__ == '__main__':
    main()
