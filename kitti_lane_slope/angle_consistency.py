"""回應郭教授 12/13：「圖的 ±0.6° 與表的 −0.04°／0.02° 差 10 倍，哪個對？」
同一份資料重算 Mean／Std／Min／Max，並重畫成「主軸就是角度（度）」的圖，平均與個別影像分開標示。
公式只有一條：θ_up = atan((v − c_y)/f_y)（單位：度，正＝相機抬頭），不經任何絕對值或弧度混用。
輸入：results/horizon_report_20261206/senior_carla_horizon.csv、results/horizon_vp_tool/auto_measurements.csv
輸出：results/kitti_slope_20261213/angle_consistency.csv、fig_angle_consistency.png
"""
import os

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
plt.rcParams['font.size'] = 12

sen = pd.read_csv(os.path.join(ROOT, 'results/horizon_report_20261206/senior_carla_horizon.csv'))
auto = pd.read_csv(os.path.join(ROOT, 'results/horizon_vp_tool/auto_measurements.csv'))
kit = auto[auto.dataset == 'KITTI']
groups = [('學姊 Sedan Dodge Charger', sen[sen.set == 'sed']), ('學姊 Sedan Lincoln MKZ', sen[sen.set == 'sed_lincoln']),
          ('學姊 SUV Audi e-tron', sen[sen.set == 'suv']), ('學姊 小型車 Mini Cooper', sen[sen.set == 'com']),
          ('學姊 四組合計', sen), ('KITTI 13 張', kit)]
rows = []
for name, d in groups:
    # 由像素重算，核對 CSV 內的角度欄位
    th = np.degrees(np.arctan((d.horizon_y_px.astype(float) - d.cy.astype(float)) / d.fy.astype(float)))
    assert np.allclose(th, d.pitch_up_est_deg.astype(float), atol=2e-3), name
    rows.append(dict(group=name, n=len(d), v_mean_px=d.horizon_y_px.mean(), mean_deg=th.mean(), std_deg=th.std(ddof=1),
                     min_deg=th.min(), max_deg=th.max(), mean_abs_deg=th.abs().mean()))
t = pd.DataFrame(rows)
t.to_csv(os.path.join(OUT, 'angle_consistency.csv'), index=False, float_format='%.4f')
print(t.round(3).to_string())

fig, ax = plt.subplots(figsize=(10.5, 5.4))
rng = np.random.default_rng(0)
cols = ['#F28E2B'] * 4 + ['#B5651D', '#1F77B4']
for i, ((name, d), c) in enumerate(zip(groups, cols)):
    th = d.pitch_up_est_deg.astype(float).values
    ax.scatter(i + rng.uniform(-0.18, 0.18, len(th)), th, s=10 if len(th) > 50 else 36, color=c, alpha=0.3 if len(th) > 50 else 0.6, lw=0)
    ax.errorbar(i, th.mean(), yerr=th.std(ddof=1), fmt='o', color=c, ms=11, capsize=7, lw=2.2)
    ax.text(i, -0.8, f'平均 {th.mean():+.2f}°\n標準差 {th.std(ddof=1):.2f}°\n範圍 {th.min():+.2f}～{th.max():+.2f}°',
            ha='center', va='center', fontsize=9.5, bbox=dict(fc='white', ec='#cccccc', lw=0.6))
ax.axhline(0, color='#9467BD', ls='--', lw=1.6)
ax.set_xticks(range(len(groups)))
ax.set_xticklabels([g[0].replace(' ', '\n', 1) + f'\nn={len(g[1])}' for g in groups], fontsize=10)
ax.set_ylabel('量到的相機俯仰角（°，正＝抬頭）')
ax.set_ylim(-1.0, 0.6)
ax.grid(axis='y', alpha=0.3)
ax.set_title('大點＝平均（表格的數字），誤差線＝±1 標準差，小點＝每張影像（圖的刻度範圍）', fontsize=12)
fig.tight_layout()
fig.savefig(os.path.join(OUT, 'fig_angle_consistency.png'), dpi=150)
