"""1213 報告用的說明圖：
fig_angle_symbols.png      ：θ = arctan((v − c_y)/f_y) 每個符號在影像與相機側視圖中的位置
fig_angle_magnitude.png    ：同一份資料的「平均」與「每一張」，把 −0.04° 與 ±0.5° 放在同一張圖說清楚
"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.patches import Arc, FancyArrowPatch
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'results/kitti_slope_20261213')
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font_manager.fontManager.addfont(FONT)
plt.rcParams['font.family'] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams['mathtext.fontset'] = 'cm'
plt.rcParams['font.size'] = 13
GREEN, PURPLE, BLUE, RED = '#1E9E4A', '#8E44AD', '#1F6FD1', '#C00000'

# ---------- 1. 符號說明 ----------
KITTI = os.path.expanduser('~/KITTI_ROOT/training')
iid = '005727'   # 13 張平直路段之一，LIMES 量到地平線在光心下方約 6 px
fy, cy = 721.5377, 172.854
v = 179.2
img = np.asarray(Image.open(os.path.join(KITTI, 'image_2', iid + '.png')).convert('RGB'))
H, W = img.shape[:2]
fig = plt.figure(figsize=(15, 5.2))
ax = fig.add_axes([0.01, 0.08, 0.6, 0.84])
ax.imshow(img); ax.set_xlim(0, W); ax.set_ylim(H, -30); ax.axis('off')
ax.axhline(cy, color=PURPLE, ls='--', lw=2)
ax.axhline(v, color=GREEN, lw=2.4)
ax.text(10, cy - 8, r'光心高度 $c_y$ = 172.9 px（相機正前方＝光軸打到的列）', color='white', fontsize=12, va='bottom',
        bbox=dict(fc=PURPLE, ec='none', alpha=0.85))
ax.text(W - 10, v + 10, r'地平線 $v$ = 179.2 px（兩條車道線延長的交點＝滅點）', color='white', fontsize=12, va='top', ha='right',
        bbox=dict(fc=GREEN, ec='none', alpha=0.9))
ax.add_patch(FancyArrowPatch((1170, -25), (1170, cy), arrowstyle='->', mutation_scale=14, color='yellow', lw=1.8))
ax.text(1160, 30, r'$v$、$c_y$ 都是從影像頂端往下數的像素列' + '\n' + rf'$v-c_y$ = {v - cy:.1f} px → $\theta$ = {np.degrees(np.arctan((v - cy) / fy)):+.2f}°',
        color='black', fontsize=12, ha='right', va='top', bbox=dict(fc='yellow', ec='none', alpha=0.85))
ax.set_title(f'影像上：KITTI {iid}（像素座標，y 往下為正）', fontsize=13)

bx = fig.add_axes([0.63, 0.08, 0.36, 0.84]); bx.set_aspect('equal'); bx.axis('off')
f, d = 4.0, 1.1           # 示意長度：焦距、像差（放大畫）
bx.plot([0], [0], 'ko', ms=8); bx.text(-0.15, 0.25, '相機\n中心', ha='right', fontsize=11)
bx.annotate('', (7.5, 0), (0, 0), arrowprops=dict(arrowstyle='->', color=PURPLE, lw=2, ls='--'))
bx.text(7.6, 0, '光軸（相機正前方）', color=PURPLE, va='center', fontsize=11)
th = np.arctan(d / f)
bx.annotate('', (7.5 * np.cos(th), -7.5 * np.sin(th)), (0, 0), arrowprops=dict(arrowstyle='->', color=GREEN, lw=2.2))
bx.text(7.6 * np.cos(th), -7.6 * np.sin(th) - 0.1, '看向地平線\n（＝路面方向）', color=GREEN, va='top', fontsize=11)
bx.plot([f, f], [1.8, -2.2], color='gray', lw=3, alpha=0.6); bx.text(f, 2.0, '影像平面', ha='center', fontsize=11, color='gray')
bx.plot([f], [0], 'o', color=PURPLE, ms=7); bx.plot([f], [-d], 'o', color=GREEN, ms=7)
bx.annotate('', (f + 0.35, -d), (f + 0.35, 0), arrowprops=dict(arrowstyle='<->', color=RED, lw=1.8))
bx.text(f + 0.5, -d / 2, r'$v-c_y$（像素）', color=RED, va='center', fontsize=13)
bx.annotate('', (f, 0.45), (0, 0.45), arrowprops=dict(arrowstyle='<->', color=BLUE, lw=1.8))
bx.text(f / 2, 0.6, r'$f_y$（焦距，像素）', color=BLUE, ha='center', fontsize=13)
bx.add_patch(Arc((0, 0), 3.2, 3.2, theta1=-np.degrees(th), theta2=0, color=RED, lw=2))
bx.text(1.75, -0.32, r'$\theta$', color=RED, fontsize=18, va='center')
bx.set_xlim(-1.2, 11.5); bx.set_ylim(-3.2, 2.6)
bx.set_title(r'側視圖：$\tan\theta = (v-c_y)/f_y$（示意，角度放大）', fontsize=13)
fig.savefig(os.path.join(OUT, 'fig_angle_symbols.png'), dpi=170, bbox_inches='tight', pad_inches=0.05)
plt.close(fig)

# ---------- 2. 平均 vs 每一張 ----------
sen = pd.read_csv(os.path.join(ROOT, 'results/horizon_report_20261206/senior_carla_horizon.csv'))
auto = pd.read_csv(os.path.join(ROOT, 'results/horizon_vp_tool/auto_measurements.csv'))
groups = [('學姊 CARLA（776 張）', sen.pitch_up_est_deg.values, '#E07B1A'),
          ('KITTI（13 張）', auto[auto.dataset == 'KITTI'].pitch_up_est_deg.values, '#1F77B4')]
fig, ax = plt.subplots(figsize=(9, 5.0))
rng = np.random.default_rng(0)
for i, (name, th, c) in enumerate(groups):
    ax.scatter(i + rng.uniform(-0.12, 0.12, len(th)), th, s=12 if len(th) > 50 else 45, color=c, alpha=0.35 if len(th) > 50 else 0.75, lw=0,
               label='每一張影像' if i == 0 else None)
    ax.plot([i - 0.25, i + 0.25], [th.mean()] * 2, color='k', lw=3.5, label='平均（上週表格的數字）' if i == 0 else None)
    ax.annotate('', (i + 0.33, th.max()), (i + 0.33, th.min()), arrowprops=dict(arrowstyle='|-|', color=c, lw=1.6, mutation_scale=4))
    ax.text(i + 0.38, th.mean(), f'平均 {th.mean():+.2f}°\n標準差 {th.std(ddof=1):.2f}°\n範圍 {th.min():+.2f}～{th.max():+.2f}°',
            va='center', fontsize=12, color='k')
ax.axhline(0, color='gray', lw=0.8)
ax.set_xticks([0, 1]); ax.set_xticklabels([g[0] for g in groups], fontsize=13)
ax.set_xlim(-0.5, 1.95); ax.set_ylim(-0.65, 0.45)
ax.set_ylabel(r'$\theta$（°）：正＝相機往上抬', fontsize=13)
ax.grid(axis='y', alpha=0.3); ax.legend(loc='lower left', fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(OUT, 'fig_angle_magnitude.png'), dpi=170)
print('ok')
