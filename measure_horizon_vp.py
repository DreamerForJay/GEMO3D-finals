"""CARLA vs KITTI 滅點／地平線量測工具（人工點選車道線）。

在平坦直線路段上，左右車道線延伸交點（滅點 VP）的 Y 就是地平線位置。
已知相機內參時可換算俯仰角：pitch_up = atan((Y_vp - cy) / fy)
（相機往上抬為正，與 CARLA rotation.pitch / meta camera.mount_rpy[1] 同號）。

用法（GUI 點選）：
  MPLCONFIGDIR=/tmp/gemo3d-mpl /home/e114/anaconda3/envs/mono3d/bin/python measure_horizon_vp.py \
    --carla /home/e114/KITTI_ROOT/pitch_oncoming_20261129_v1/p00/KITTIDataset_Carla/training/image_2/000000.png \
    --kitti /home/e114/KITTI_ROOT/training/image_2/000000.png
  每張圖依序點 4 下：左車道線 2 點 → 右車道線 2 點。
  右鍵＝復原上一點；r＝清除滑鼠所在圖；s＝存檔；q＝離開。
重放（不開視窗，重建圖表與 CSV）：
  ... measure_horizon_vp.py --points results/horizon_vp_20261206/points.json --no-gui
"""
import argparse, csv, hashlib, json, math, sys
from pathlib import Path
import numpy as np

R = Path(__file__).resolve().parent
DEFAULT_OUT = R / 'results/horizon_vp_20261206'
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
NAMES = ('CARLA', 'KITTI')


# ---------- 純計算（可測試） ----------
def intersect(p1, p2, p3, p4):
    """回傳直線 p1p2 與 p3p4 的交點 (x, y)；近平行時回傳 None。"""
    h = lambda p: np.array([p[0], p[1], 1.0])
    l1, l2 = np.cross(h(p1), h(p2)), np.cross(h(p3), h(p4))
    v = np.cross(l1, l2)
    scale = np.linalg.norm(l1[:2]) * np.linalg.norm(l2[:2])
    if scale == 0 or abs(v[2]) / scale < 1e-6:
        return None
    return float(v[0] / v[2]), float(v[1] / v[2])


def pitch_up_deg(y_vp, fy, cy):
    """相機上抬為正（CARLA 慣例）。地平線在主點下方 → 相機往上看。"""
    return math.degrees(math.atan2(y_vp - cy, fy))


def read_p2(calib_path):
    for line in Path(calib_path).read_text().splitlines():
        if line.startswith('P2:'):
            v = [float(x) for x in line.split()[1:]]
            return dict(fx=v[0], fy=v[5], cx=v[2], cy=v[6])
    raise ValueError(f'P2 not found in {calib_path}')


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sidecar(img, folder, ext):
    p = Path(img).resolve().parent.parent / folder / (Path(img).stem + ext)
    return p if p.exists() else None


def measure(info, pts):
    """info: 影像資訊；pts: 4 點。回傳量測結果 dict。"""
    vp = intersect(*pts)
    r = dict(dataset=info['name'], image=info['path'], width=info['W'], height=info['H'],
             points=[list(map(float, p)) for p in pts], vp_x=None, horizon_y_px=None,
             relative_height_pct=None, fy=None, cy=None, pitch_up_est_deg=None,
             pitch_up_gt_deg=info.get('gt_pitch'), pitch_err_deg=None)
    if vp is None:
        return r
    r.update(vp_x=vp[0], horizon_y_px=vp[1], relative_height_pct=vp[1] / info['H'] * 100)
    if info.get('K'):
        r.update(fy=info['K']['fy'], cy=info['K']['cy'])
        r['pitch_up_est_deg'] = pitch_up_deg(vp[1], r['fy'], r['cy'])
        if r['pitch_up_gt_deg'] is not None:
            r['pitch_err_deg'] = r['pitch_up_est_deg'] - r['pitch_up_gt_deg']
    return r


def load_info(name, path, calib=None):
    import cv2
    img = cv2.imread(str(path))
    if img is None:
        sys.exit(f'讀不到影像：{path}')
    H, W = img.shape[:2]
    calib = Path(calib) if calib else sidecar(path, 'calib', '.txt')
    meta = sidecar(path, 'meta', '.json')
    gt = None
    if meta:
        try:
            gt = float(json.loads(meta.read_text())['camera']['mount_rpy'][1])
        except (KeyError, IndexError, ValueError):
            gt = None
    return dict(name=name, path=str(Path(path).resolve()), img=img[:, :, ::-1], H=H, W=W,
                calib=str(calib) if calib else None, K=read_p2(calib) if calib else None,
                meta=str(meta) if meta else None, gt_pitch=gt)


def text_block(r):
    if r['horizon_y_px'] is None:
        return '兩線近乎平行，無法求交點'
    s = [f"地平線 Y = {r['horizon_y_px']:.1f} px",
         f"相對高度 = {r['relative_height_pct']:.2f} %（H={r['height']}）"]
    if r['pitch_up_est_deg'] is not None:
        s.append(f"估計 pitch = {r['pitch_up_est_deg']:+.2f}°（cy={r['cy']:.1f}, fy={r['fy']:.1f}）")
    if r['pitch_up_gt_deg'] is not None:
        s.append(f"meta 真值 = {r['pitch_up_gt_deg']:+.2f}°，誤差 {r['pitch_err_deg']:+.2f}°")
    return '\n'.join(s)


def compare_lines(res):
    a, b = res
    if a['horizon_y_px'] is None or b['horizon_y_px'] is None:
        return []
    out = [f"ΔY (KITTI−CARLA) = {b['horizon_y_px'] - a['horizon_y_px']:+.1f} px",
           f"Δ相對高度 = {b['relative_height_pct'] - a['relative_height_pct']:+.2f} 個百分點"]
    if a['pitch_up_est_deg'] is not None and b['pitch_up_est_deg'] is not None:
        out.append(f"Δpitch (KITTI−CARLA) = {b['pitch_up_est_deg'] - a['pitch_up_est_deg']:+.2f}°"
                   "（跨資料集以此為準；影像高度與 cy 不同時 % 僅供直觀參考）")
    return out


# ---------- 繪圖與存檔 ----------
def setup_mpl():
    import matplotlib
    from matplotlib import font_manager
    import matplotlib.pyplot as plt
    if Path(FONT).exists():
        font_manager.fontManager.addfont(FONT)
        plt.rcParams['font.family'] = font_manager.FontProperties(fname=FONT).get_name()
    plt.rcParams['axes.unicode_minus'] = False
    return plt


def draw(ax, info, pts, r):
    ax.clear()
    ax.imshow(info['img'])
    ax.set_title(f"{info['name']}：{info['path'].replace('/home/e114/KITTI_ROOT/', '')}"
                 f"  ({info['W']}×{info['H']})", fontsize=9)
    ax.set_xticks([]); ax.set_yticks([])
    for i, p in enumerate(pts):
        ax.plot(*p, 'o', ms=6, mfc='#1f77b4' if i < 2 else '#d62728', mec='white')
    ylim = [info['H'] - 0.5, -0.5]
    if info.get('K'):
        ax.axhline(info['K']['cy'], color='0.6', ls=':', lw=1)
    if r is not None and r['horizon_y_px'] is not None:
        vx, vy = r['vp_x'], r['horizon_y_px']
        for (a, b), c in [((pts[0], pts[1]), '#1f77b4'), ((pts[2], pts[3]), '#d62728')]:
            far = a if abs(a[1] - vy) > abs(b[1] - vy) else b
            ax.plot([far[0], vx], [far[1], vy], '--', c=c, lw=1.5)
        ax.axhline(vy, color='#2ca02c', lw=2)
        ax.plot(vx, vy, '*', ms=16, mfc='gold', mec='k')
        ylim = [max(ylim[0], vy + 20), min(ylim[1], vy - 20)]
        ax.text(0.01, 0.97, text_block(r), transform=ax.transAxes, fontsize=9, va='top',
                bbox=dict(fc='white', alpha=0.8, ec='0.5'))
    elif r is not None:
        ax.text(0.01, 0.97, text_block(r), transform=ax.transAxes, va='top', color='red')
    ax.set_xlim(-0.5, info['W'] - 0.5); ax.set_ylim(*ylim)


def save(out, infos, pts, res, fig):
    out.mkdir(parents=True, exist_ok=True)
    (out / 'points.json').write_text(json.dumps(
        {i['name']: dict(image=i['path'], calib=i['calib'], points=p) for i, p in zip(infos, pts)},
        indent=2, ensure_ascii=False))
    done = [r for r in res if r is not None]
    if not done:
        return
    cols = ['dataset', 'image', 'width', 'height', 'vp_x', 'horizon_y_px', 'relative_height_pct',
            'fy', 'cy', 'pitch_up_est_deg', 'pitch_up_gt_deg', 'pitch_err_deg', 'points']
    with (out / 'horizon_measurements.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
        for r in done:
            w.writerow({k: json.dumps(r[k]) if k == 'points' else r[k] for k in cols})
    src = {}
    for i in infos:
        for k in ('path', 'calib', 'meta'):
            if i[k]:
                src[i[k]] = sha256(i[k])
    (out / 'sources.json').write_text(json.dumps(src, indent=2))
    fig.savefig(out / 'horizon_compare_zh.png', dpi=200, bbox_inches='tight')
    print(f'已存檔：{out}')


def report(res):
    for r in res:
        if r is not None:
            print(f"\n[{r['dataset']}] {r['image']}\n  " + text_block(r).replace('\n', '\n  '))
    if all(r is not None for r in res):
        for s in compare_lines(res):
            print('  ' + s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--carla'); ap.add_argument('--kitti')
    ap.add_argument('--carla-calib'); ap.add_argument('--kitti-calib')
    ap.add_argument('--points', help='重放先前存下的 points.json')
    ap.add_argument('--no-gui', action='store_true', help='搭配 --points，直接輸出圖表')
    ap.add_argument('--out', default=str(DEFAULT_OUT))
    a = ap.parse_args()

    saved = json.loads(Path(a.points).read_text()) if a.points else {}
    paths = [a.carla or saved.get('CARLA', {}).get('image'), a.kitti or saved.get('KITTI', {}).get('image')]
    calibs = [a.carla_calib or saved.get('CARLA', {}).get('calib'), a.kitti_calib or saved.get('KITTI', {}).get('calib')]
    if not all(paths):
        ap.error('需要 --carla 與 --kitti，或提供含兩者的 --points')
    infos = [load_info(n, p, c) for n, p, c in zip(NAMES, paths, calibs)]
    pts = [[tuple(p) for p in saved.get(n, {}).get('points', [])][:4] for n in NAMES]
    out = Path(a.out)

    import matplotlib
    if a.no_gui:
        matplotlib.use('Agg')
    plt = setup_mpl()
    fig, axes = plt.subplots(1, 2, figsize=(16, 3.4), layout='constrained')
    res = [None, None]
    state = dict(dirty=False)  # 有未存檔的點選變更

    def refresh():
        for k in range(2):
            res[k] = measure(infos[k], pts[k]) if len(pts[k]) == 4 else None
            draw(axes[k], infos[k], pts[k], res[k])
        need = [f"{NAMES[k]}：{'左' if len(pts[k]) < 2 else '右'}車道線第 {len(pts[k]) % 2 + 1} 點"
                for k in range(2) if len(pts[k]) < 4]
        cmp_ = compare_lines(res) if all(r is not None for r in res) else []
        fig.suptitle(('  |  '.join(cmp_) if cmp_ else '下一步 → ' + '；'.join(need))
                     + ('\n右鍵復原 · r 清除 · s 存檔 · q 離開' if not a.no_gui else ''), fontsize=11)
        fig.canvas.draw_idle()

    def on_click(ev):
        if ev.inaxes not in axes or ev.xdata is None:
            return
        k = list(axes).index(ev.inaxes)
        state['dirty'] = True
        if ev.button == 3:
            if pts[k]: pts[k].pop()
        elif ev.button == 1 and len(pts[k]) < 4:
            pts[k].append((float(ev.xdata), float(ev.ydata)))
            if len(pts[k]) == 4:
                refresh(); report([measure(infos[k], pts[k]) if j == k else None for j in range(2)])
                if all(len(p) == 4 for p in pts):
                    report(res)
                return
        refresh()

    def on_key(ev):
        if ev.key == 'r' and ev.inaxes in axes:
            pts[list(axes).index(ev.inaxes)].clear(); state['dirty'] = True; refresh()
        elif ev.key == 's':
            save(out, infos, pts, res, fig); state['dirty'] = False
        elif ev.key == 'q':
            plt.close(fig)

    plt.rcParams['keymap.save'] = []; plt.rcParams['keymap.quit'] = []
    plt.rcParams['keymap.home'] = ['h', 'home']  # 讓 r 留給「清除」
    refresh()
    if a.no_gui:
        report(res); save(out, infos, pts, res, fig); return
    fig.canvas.mpl_connect('button_press_event', on_click)
    fig.canvas.mpl_connect('key_press_event', on_key)
    plt.show()
    if state['dirty'] and any(pts):  # 關窗前未按 s：自動存一次，避免點選遺失
        report(res); save(out, infos, pts, res, fig)


if __name__ == '__main__':
    main()
