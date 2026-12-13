"""KITTI 全訓練集中「光心 c_y 與前方路面地平線差距」最大（往上、往下）與最小的影像。
地平線由 3D 標註擬合的每張等效角 a 換算：v_h = c_y − f_y·tan(a)（a 正＝前方路面較高＝地平線在光心上方）。
候選：≥3 台有效車、擬合殘差 < 0.15 m、最遠車 ≥ 30 m（避免只靠近處一兩台車就下結論）。
輸出：extremes.csv（各類前 3 名）、fig_extremes_images.png、fig_extremes_hist.png
用法：python kitti_lane_slope/extremes.py --limes ~/Documents/ext/lane-width-road-elevation --kitti ~/KITTI_ROOT/training
"""
import argparse, os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, '..', 'results', 'kitti_slope_20261213')
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font_manager.fontManager.addfont(FONT)
plt.rcParams['font.family'] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams['mathtext.fontset'] = 'cm'
H = 1.65


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--limes', required=True); ap.add_argument('--kitti', required=True)
    a = ap.parse_args()
    from analyze_limes import lanes_for
    from run_limes_kitti import read_p2
    li = pd.read_csv(os.path.join(OUT, 'label_elevation_images.csv'), dtype={'image': str})
    lo = pd.read_csv(os.path.join(OUT, 'label_elevation_objects.csv'), dtype={'image': str})
    lm = pd.read_csv(os.path.join(OUT, 'limes_kitti_all.csv'), dtype={'image': str})
    c = li[(li.n_cars >= 3) & (li.fit_rms_m < 0.15) & (li.z_far >= 30)].merge(
        lm[['image', 'cy', 'fy', 'nf_theta0_deg', 'nf_quality_ok']], on='image')
    c['gap_px'] = c.fy * np.tan(np.radians(c.a_img_deg))            # 正＝地平線在光心上方幾 px
    groups = {'差距最大（地平線在光心上方）': c.sort_values('a_img_deg', ascending=False).head(3),
              '差距最大（地平線在光心下方）': c.sort_values('a_img_deg').head(3),
              '差距最小（幾乎重合）': c.assign(k=c.a_img_deg.abs()).sort_values('k').head(3)}
    rows = []
    for g, t in groups.items():
        for _, r in t.iterrows():
            ob = lo[lo.image == r.image]; far = ob.loc[ob.z.idxmax()]
            zf = H * far.z / far.y if far.y > 0 else np.inf
            rows.append(dict(group=g, image=r.image, n_cars=int(r.n_cars), a_img_deg=r.a_img_deg, gap_px=r.gap_px,
                             z_far=far.z, z_far_flat=zf, limes_theta0_deg=r.nf_theta0_deg if r.nf_quality_ok == 1 else np.nan))
    ex = pd.DataFrame(rows); ex.to_csv(os.path.join(OUT, 'extremes.csv'), index=False, float_format='%.3f')
    print(ex.round(2).to_string())
    picks = [groups[g].image.iloc[0] for g in groups]

    fig, axs = plt.subplots(3, 1, figsize=(13, 12.5))
    for ax, g, iid in zip(axs, groups, picks):
        img, lanes, K, res = lanes_for(os.path.expanduser(a.limes), os.path.expanduser(a.kitti), iid)
        fx, fy, cx, cy = K; r = c[c.image == iid].iloc[0]
        vh = cy - fy * np.tan(np.radians(r.a_img_deg))
        ax.imshow(img); ax.axis('off'); W, Hh = img.size
        if res.get('ego_guard') == 'ok':
            for x, y in lanes: ax.plot(x, y, color='#00B0F0', lw=2.5)
        ax.axhline(cy, color='#8E44AD', ls='--', lw=2.2); ax.axhline(vh, color='#1E9E4A', lw=2.4)
        ob = lo[lo.image == iid]
        for _, o in ob.iterrows():
            u = cx + fx * o.x / o.z; v = cy + fy * o.y / o.z
            ax.plot(u, v, 'o', color='#FF7F0E', mec='k', ms=7)
        far = ob.loc[ob.z.idxmax()]; u = cx + fx * far.x / far.z; v = cy + fy * far.y / far.z
        zf = H * far.z / far.y if far.y > 0 else np.inf
        msg = f'假設路平會估成 {zf:.0f} m' if np.isfinite(zf) else '假設路平：車底在光心上方，\n推不出距離'
        ax.annotate(f'最遠的車：實際 {far.z:.0f} m\n' + msg, (u, v), xytext=(u + (150 if u < W * 0.7 else -330), v + 110),
                    color='white', fontsize=11, bbox=dict(fc='#333333', ec='none', alpha=0.85), arrowprops=dict(arrowstyle='->', color='#333333'))
        if abs(r.gap_px) < 1: ax.text(10, cy - 6, '綠線與紫虛線重合', color='white', fontsize=11, va='bottom', bbox=dict(fc='#1E9E4A', ec='none'))
        ax.set_title(f'{g}：KITTI {iid}　地平線（綠）與光心 $c_y$（紫虛線）差 {abs(r.gap_px):.0f} px（{r.a_img_deg:+.2f}°）', fontsize=13)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_extremes_images.png'), dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.hist(li.a_img_deg, bins=np.arange(-3.4, 3.41, 0.1), color='#8CC084', edgecolor='white', label=f'全部 {len(li):,} 張（≥2 台車）')
    for (g, t), col in zip(groups.items(), ['#C00000', '#1F6FD1', '#555555']):
        ax.axvline(t.a_img_deg.iloc[0], color=col, lw=2.2, label=f'{g}：{t.image.iloc[0]}（{t.a_img_deg.iloc[0]:+.2f}°）')
    ax.set_xlabel('前方路面等效角 a（°；正＝地平線在光心上方／前方較高）'); ax.set_ylabel('影像數')
    ax.legend(fontsize=10); ax.grid(alpha=0.3); ax.set_xlim(-3.4, 3.4)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_extremes_hist.png'), dpi=160)


if __name__ == '__main__':
    main()
