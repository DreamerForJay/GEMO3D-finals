"""用 KITTI 真實標註做「俯仰角 → 距離誤差」的發現與補償（仿 CVGIP GEMO3D 論文圖 3、圖 4 的呈現）。

做法（只隔離角度造成的誤差，不是 GEMO3D 的輸出）：
  1. 每台車的車底在影像中的列 v_b 由標註換算：(v_b − c_y)/f_y = y/z（y＝車底在相機座標往下的距離）。
  2. 「假設路面平、相機水平」的接地點測距：Z_flat = h·z / y   （h＝1.65 m）。
  3. 用爬坡隊 LIMES 由近場車道線量到的相機俯仰 θ0（正＝相機相對路面低頭）補償：
         Z_comp = h / tan( arctan(y/z) + θ0 )
  4. 對照：θ 用 3D 標註擬合的每張等效角（in-sample，只當理想上限，不能當預測）。
只用 LIMES θ0 通過品質檢查的影像；其餘影像另列數量，不隱去。
輸出：results/kitti_slope_20261213/compensation_real.json、comp_bins.csv、
      fig_comp_error_vs_depth.png、fig_comp_error_vs_angle.png、fig_comp_common_curve.png
"""
import json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'results/kitti_slope_20261213')
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font_manager.fontManager.addfont(FONT)
plt.rcParams['font.family'] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams['mathtext.fontset'] = 'cm'
plt.rcParams['font.size'] = 13
H = 1.65
BLUE, ORANGE, GREEN = '#1F77B4', '#FF7F0E', '#2CA02C'

o = pd.read_csv(os.path.join(OUT, 'label_elevation_objects.csv'), dtype={'image': str})
li = pd.read_csv(os.path.join(OUT, 'label_elevation_images.csv'), dtype={'image': str})
lm = pd.read_csv(os.path.join(OUT, 'limes_kitti_all.csv'), dtype={'image': str})
q = lm[(lm.nf_quality_ok == 1) & np.isfinite(lm.nf_theta0_deg)][['image', 'nf_theta0_deg']]
d = o.merge(q, on='image', how='left').merge(li[['image', 'a_img_deg']], on='image', how='left')
n_all_obj, n_all_img = len(d), d.image.nunique()
d = d[d.nf_theta0_deg.notna()].copy()
beta = np.arctan2(d.y, d.z)
d['z_flat'] = np.where(d.y > 0, H * d.z / d.y.clip(lower=1e-6), np.inf)
th = np.radians(d.nf_theta0_deg)
ang = beta + th
d['z_comp'] = np.where(ang > 0, H / np.tan(ang.clip(lower=1e-9)), np.inf)
ai = np.radians(d.a_img_deg.fillna(0))
ang2 = beta + ai
d['z_ideal'] = np.where(ang2 > 0, H / np.tan(ang2.clip(lower=1e-9)), np.inf)
for k in ('flat', 'comp', 'ideal'):
    d['err_' + k] = d['z_' + k] - d.z

BINS = [(5, 20), (20, 40), (40, 70)]
rows = []
for lo, hi in BINS:
    m = (d.z >= lo) & (d.z < hi)
    r = dict(bin=f'{lo}-{hi} m', n=int(m.sum()))
    for k in ('flat', 'comp', 'ideal'):
        e = d.loc[m, 'err_' + k]; fin = np.isfinite(e)
        r[f'{k}_mae'] = float(e[fin].abs().mean()); r[f'{k}_median_abs'] = float(e[fin].abs().median())
        r[f'{k}_median_signed'] = float(e[fin].median()); r[f'{k}_n_inf'] = int((~fin).sum())
        r[f'{k}_rel_mae_pct'] = float((e[fin].abs() / d.loc[m, 'z'][fin]).mean() * 100)
    rows.append(r)
tb = pd.DataFrame(rows)
tb.to_csv(os.path.join(OUT, 'comp_bins.csv'), index=False, float_format='%.3f')
print(tb.round(2).to_string())
summ = dict(objects_total=n_all_obj, images_total=n_all_img, objects_used=int(len(d)), images_used=int(d.image.nunique()),
            note='只用 LIMES θ0 通過品質檢查的影像；Z_flat 用標註車底位置模擬接地點測距，非 GEMO3D 輸出；ideal 為 in-sample 上限',
            bins=rows)
json.dump(summ, open(os.path.join(OUT, 'compensation_real.json'), 'w'), indent=1, ensure_ascii=False)

# 圖 A：誤差 vs 真實距離（仿論文圖 3）
fig, ax = plt.subplots(figsize=(9.5, 5.2))
fin = np.isfinite(d.err_flat) & np.isfinite(d.err_comp)
ax.scatter(d.z[fin], d.err_flat[fin], s=5, color=BLUE, alpha=0.35, lw=0, label='未補償：假設路面平（raw）')
ax.scatter(d.z[fin], d.err_comp[fin], s=5, color=ORANGE, alpha=0.3, lw=0, label='補償：用 LIMES 量到的 $\\theta_0$')
for k, c in (('flat', BLUE), ('comp', ORANGE)):
    zc = np.arange(7.5, 70, 5); med = [d.loc[fin & (d.z >= z - 2.5) & (d.z < z + 2.5), 'err_' + k].median() for z in zc]
    ax.plot(zc, med, color=c, lw=2.6, marker='o', ms=5, mec='k', mew=0.6)
ax.axhline(0, color='k', lw=0.8)
ax.set_ylim(-30, 40); ax.set_xlim(5, 70)
ax.set_xlabel('真實距離 $Z_{gt}$（m）'); ax.set_ylabel('距離誤差 $Z_{est}-Z_{gt}$（m）')
ax.legend(loc='upper left', markerscale=3, fontsize=12); ax.grid(alpha=0.3)
ax.set_title(f'KITTI {d.image.nunique()} 張、{len(d):,} 台車（粗線＝每 5 m 中位數）', fontsize=13)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_comp_error_vs_depth.png'), dpi=160); plt.close(fig)

# 圖 B：固定距離 20–30 m，誤差 vs 角度（仿論文圖 4：發現誤差跟角度有固定關係）
m = (d.z >= 20) & (d.z < 30) & np.isfinite(d.err_flat)
fig, ax = plt.subplots(figsize=(9.5, 5.2))
ax.scatter(d.nf_theta0_deg[m], d.err_flat[m], s=8, color=BLUE, alpha=0.35, lw=0, label='每台車（20–30 m）')
tg = np.linspace(-1, 1, 41)
md = [d.loc[m & (abs(d.nf_theta0_deg - t) < 0.05), 'err_flat'].median() for t in tg]
ax.plot(tg, md, color='k', lw=2.4, label='每 0.1° 的中位數')
tt = np.radians(np.linspace(-1, 1, 200))
ax.plot(np.degrees(tt), H / np.tan(np.arctan(H / 25) - tt) - 25, color='#C00000', lw=2, ls='--', label='幾何公式（Z = 25 m）')
ax.axhline(0, color='gray', lw=0.8); ax.axvline(0, color='gray', lw=0.8)
ax.set_ylim(-15, 25)
ax.set_xlabel('LIMES 量到的相機俯仰 $\\theta_0$（°，正＝相機相對路面低頭）'); ax.set_ylabel('未補償距離誤差（m）')
ax.legend(loc='upper left', fontsize=12); ax.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_comp_error_vs_angle.png'), dpi=160); plt.close(fig)

# 圖 C：共同曲線——不同距離用 x = θ0 / arctan(h/Z) 正規化後疊在同一條曲線上
fig, ax = plt.subplots(figsize=(8.2, 5.2))
alpha_z = np.degrees(np.arctan(H / d.z)); x = d.nf_theta0_deg / alpha_z; r = d.z_flat / d.z
cols = ['#9ecae1', '#4292c6', '#08306b']
for (lo, hi), c in zip(BINS, cols):
    mm = (d.z >= lo) & (d.z < hi) & np.isfinite(r)
    xb = np.linspace(-0.6, 0.6, 25)
    med = [r[mm & (abs(x - v) < 0.025)].median() if (mm & (abs(x - v) < 0.025)).sum() >= 15 else np.nan for v in xb]
    ax.plot(xb, med, 'o-', color=c, ms=5, lw=1.5, label=f'{lo}–{hi} m 中位數')
xs = np.linspace(-0.6, 0.6, 200)
ax.plot(xs, 1 / (1 - xs), color='#C00000', lw=2.2, ls='--', label='共同曲線 $1/(1-x)$')
ax.axhline(1, color='gray', lw=0.8); ax.axvline(0, color='gray', lw=0.8)
ax.set_ylim(0.5, 2.6)
ax.set_xlabel('$x=\\theta_0\\,/\\,\\arctan(h/Z)$（角度誤差占「看向車底角度」的比例）')
ax.set_ylabel('$Z_{flat}/Z_{gt}$（估計／真實）')
ax.legend(fontsize=11); ax.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_comp_common_curve.png'), dpi=160); plt.close(fig)
print(json.dumps({k: v for k, v in summ.items() if k != 'bins'}, ensure_ascii=False))
