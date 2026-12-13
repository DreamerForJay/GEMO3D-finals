"""1213 報告用的說明動畫（GIF，PowerPoint 放映時會播放；LibreOffice／PDF 只顯示第一張）。
gif_theta.gif   ：相機上下轉 → 地平線在影像中上下移動 → θ = arctan((v − c_y)/f_y)
gif_theta0.gif  ：爬坡隊 LIMES 的近場 θ0：車道寬在影像中隨列線性變窄，延長到寬度 0 的那一列就是地平線
gif_equiv.gif   ：前方路面等效角：車底比「相機正下方的水平面」高 e，α = arctan(e/z)；假設路平會把距離估錯
用法：python kitti_lane_slope/make_gifs.py --limes ~/Documents/ext/lane-width-road-elevation --kitti ~/KITTI_ROOT/training
"""
import argparse, os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.animation import FuncAnimation, PillowWriter

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, '..', 'results', 'kitti_slope_20261213')
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font_manager.fontManager.addfont(FONT)
plt.rcParams['font.family'] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams['mathtext.fontset'] = 'cm'
plt.rcParams['font.size'] = 13
PUR, GRN, RED, BLU, ORG = '#8E44AD', '#1E9E4A', '#C00000', '#1F6FD1', '#FF7F0E'
FY, CY, H = 721.5, 172.9, 1.65


def gif_theta():
    fig = plt.figure(figsize=(11, 4.2))
    ax = fig.add_axes([0.02, 0.05, 0.42, 0.85]); bx = fig.add_axes([0.5, 0.12, 0.48, 0.72])
    th_seq = np.concatenate([np.linspace(0, 2, 12), np.linspace(2, -2, 24), np.linspace(-2, 0, 12), np.zeros(6)])

    def draw(k):
        th = th_seq[k]; ax.clear(); bx.clear()
        r = np.radians(th * 4)    # 側視圖角度放大 4 倍以便看清
        ax.set_xlim(-1, 10); ax.set_ylim(-3.5, 2.5); ax.set_aspect('equal'); ax.axis('off')
        ax.plot([-1, 10], [-H * 1.3, -H * 1.3], color='#555555', lw=3); ax.text(9.8, -H * 1.3 - 0.45, '路面', ha='right', fontsize=11)
        ax.annotate('', (8 * np.cos(r), 8 * np.sin(r)), (0, 0), arrowprops=dict(arrowstyle='->', color=PUR, lw=2.2, ls='--'))
        ax.text(8 * np.cos(r), 8 * np.sin(r) + 0.25, '光軸（相機正前方）', color=PUR, ha='right', fontsize=11)
        ax.annotate('', (9, 0), (0, 0), arrowprops=dict(arrowstyle='->', color=GRN, lw=2.2))
        ax.text(9, -0.45, '看向地平線（與路面平行）', color=GRN, ha='right', fontsize=11)
        body = np.array([[-0.6, -0.35], [0.5, -0.35], [0.5, 0.35], [-0.6, 0.35], [-0.6, -0.35]])
        R = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]]); b = body @ R.T
        ax.fill(b[:, 0], b[:, 1], color='#333333'); ax.text(-0.6, 0.65, '相機', fontsize=11)
        ax.set_title('側視（角度放大 4 倍）', fontsize=12)
        # 影像
        v = CY + FY * np.tan(np.radians(th))
        bx.set_xlim(0, 1242); bx.set_ylim(375, 0); bx.set_xticks([]); bx.set_yticks([0, 100, 200, 300])
        bx.fill_between([0, 1242], v, 375, color='#B8B8B8'); bx.fill_between([0, 1242], 0, v, color='#D9ECFF')
        bx.fill([621 - 700, 621 + 700, 621], [375, 375, v], color='#8C8C8C')
        for s in (-1, 1): bx.plot([621 + s * 700, 621], [375, v], color='white', lw=2)
        bx.axhline(CY, color=PUR, ls='--', lw=2.2); bx.axhline(v, color=GRN, lw=2.6)
        bx.text(10, CY - 5, '$c_y$（光心，固定）', color=PUR, fontsize=12, va='bottom')
        bx.text(1232, v + 5, '$v$（地平線）', color=GRN, fontsize=12, ha='right', va='top')
        bx.set_ylabel('影像列（px，往下為正）', fontsize=11)
        state = '相機往上抬' if th > 0.05 else ('相機往下低頭' if th < -0.05 else '相機與路面平行')
        bx.set_title(f'{state}：$v-c_y$ = {v - CY:+.1f} px　→　$\\theta$ = {th:+.2f}°', fontsize=13)
    an = FuncAnimation(fig, draw, frames=len(th_seq))
    an.save(os.path.join(OUT, 'gif_theta.gif'), writer=PillowWriter(fps=8), dpi=80); plt.close(fig)


def gif_theta0(limes, kitti, iid='005727'):
    from analyze_limes import lanes_for
    img, lanes, K, res = lanes_for(limes, kitti, iid)
    fx, fy, cx, cy = K
    (xl, yl), (xr, yr) = lanes
    y0, y1 = max(yl.min(), yr.min()), min(yl.max(), yr.max())
    span = y1 - y0
    rows = np.linspace(y1 - 4, y1 - 0.5 * span, 8)               # 近場：兩線下半段
    w = np.interp(rows, np.sort(yr), xr[np.argsort(yr)]) - np.interp(rows, np.sort(yl), xl[np.argsort(yl)])
    a, b = np.polyfit(rows, w, 1); vh = -b / a                    # 寬度＝0 的那一列
    th0 = np.degrees(np.arctan((cy - vh) / fy))
    fig = plt.figure(figsize=(12, 4.3))
    ax = fig.add_axes([0.01, 0.08, 0.56, 0.8]); bx = fig.add_axes([0.64, 0.15, 0.34, 0.72])
    n = len(rows); frames = n + 14

    def draw(k):
        ax.clear(); bx.clear()
        ax.imshow(img); ax.set_xlim(250, 1000); ax.set_ylim(375, 120); ax.axis('off')
        ax.plot(xl, yl, color='#00B0F0', lw=2.2); ax.plot(xr, yr, color='#00B0F0', lw=2.2)
        ax.axhline(cy, color=PUR, ls='--', lw=1.8)
        m = min(k + 1, n)
        for i in range(m):
            xa = np.interp(rows[i], np.sort(yl), xl[np.argsort(yl)]); ax.plot([xa, xa + w[i]], [rows[i]] * 2, color=ORG, lw=2.5)
        bx.scatter(rows[:m], w[:m], color=ORG, s=40, zorder=3)
        bx.set_xlim(150, 380); bx.set_ylim(-20, max(w) * 1.1)
        bx.set_xlabel('影像列 $v$（px）'); bx.set_ylabel('車道寬（px）'); bx.grid(alpha=0.3)
        bx.axhline(0, color='k', lw=0.8); bx.axvline(cy, color=PUR, ls='--', lw=1.5)
        t = '① 在近處每一列量左右車道線的距離（橘線）'
        if k >= n:
            f = min(1.0, (k - n + 1) / 6); ve = rows[0] + (vh - rows[0]) * f
            vv = np.linspace(rows[0], ve, 30); bx.plot(vv, a * vv + b, color=RED, lw=2)
            t = '② 車道實際寬度固定，所以影像寬度隨列「直線」變窄 → 延長'
            if f >= 1:
                bx.plot(vh, 0, '*', color=GRN, ms=16, mec='k'); ax.axhline(vh, color=GRN, lw=2.4)
                t = f'③ 寬度 = 0 的列就是地平線 $v_h$ = {vh:.1f} px　→　$\\theta_0$ = {th0:+.2f}°'
        ax.set_title(t, fontsize=13, loc='left')
    an = FuncAnimation(fig, draw, frames=frames)
    an.save(os.path.join(OUT, 'gif_theta0.gif'), writer=PillowWriter(fps=3), dpi=80); plt.close(fig)
    print('theta0 demo', iid, round(vh, 1), round(th0, 3), 'LIMES', res.get('_nf', {}).get('theta0_deg') if res.get('_nf') else None)


def gif_equiv():
    S = 12.0   # 垂直放大倍數
    slope = np.radians(1.5)
    road = lambda z: np.where(z < 20, 0, (z - 20) * np.tan(slope))   # 20 m 後開始上坡（真實高度，m）
    zs = np.concatenate([np.linspace(15, 60, 30), np.full(8, 60)])
    fig, ax = plt.subplots(figsize=(11.5, 4.2))

    def draw(k):
        z = zs[k]; ax.clear()
        zz = np.linspace(0, 80, 400)
        ax.plot(zz, -H * S + 0 * zz, color='gray', ls='--', lw=1.5); ax.text(79, -H * S - 1.5, '假設的平地（相機正下方的水平面）', ha='right', color='gray', fontsize=11, va='top')
        ax.plot(zz, -H * S + road(zz) * S, color='#333333', lw=3); ax.text(75, -H * S + road(75) * S + 1, '實際路面（20 m 後上坡）', ha='right', fontsize=11)
        ax.plot(0, 0, 's', color='k', ms=12); ax.text(0.5, 1.5, f'相機（高 h = {H} m）', fontsize=11)
        e = float(road(z)); yb = -H * S + e * S
        ax.add_patch(plt.Rectangle((z - 2, yb), 4, 1.5 * S / 3, color=BLU))
        ax.plot([0, z], [0, yb], color=ORG, lw=2)                                         # 看向車底的視線
        zf = H * z / (H - e) if e < H else np.inf
        if np.isfinite(zf) and zf < 80:
            ax.plot([z, zf], [yb, -H * S], color=RED, lw=1.8, ls=':'); ax.plot(zf, -H * S, 'x', color=RED, ms=12, mew=3)
            ax.text(zf, -H * S - 2.6, f'假設路平：估成 {zf:.1f} m', color=RED, ha='center', fontsize=12)
        if e > 0.01:
            ax.annotate('', (z + 3, yb), (z + 3, -H * S), arrowprops=dict(arrowstyle='<->', color=GRN, lw=2))
            ax.text(z + 3.6, (yb - H * S) / 2, f'e = {e:.2f} m', color=GRN, fontsize=12, va='center')
        al = np.degrees(np.arctan(e / z))
        ax.set_title(f'車在實際 z = {z:.0f} m：車底比平地高 e = {e:.2f} m　→　等效角 α = arctan(e / z) = {al:+.2f}°（垂直方向放大 {S:.0f} 倍）', fontsize=12.5)
        ax.set_xlim(-2, 82); ax.set_ylim(-H * S - 5, 10); ax.set_xlabel('距離（m）'); ax.set_yticks([])
        for sp in ('left', 'right', 'top'): ax.spines[sp].set_visible(False)
    an = FuncAnimation(fig, draw, frames=len(zs))
    an.save(os.path.join(OUT, 'gif_equiv.gif'), writer=PillowWriter(fps=6), dpi=80); plt.close(fig)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--limes', required=True); ap.add_argument('--kitti', required=True)
    a = ap.parse_args()
    gif_theta(); gif_equiv(); gif_theta0(os.path.expanduser(a.limes), os.path.expanduser(a.kitti))
    for f in ('gif_theta.gif', 'gif_theta0.gif', 'gif_equiv.gif'):
        print(f, os.path.getsize(os.path.join(OUT, f)) // 1024, 'KB')
