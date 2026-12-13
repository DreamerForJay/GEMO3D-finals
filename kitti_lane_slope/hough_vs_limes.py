"""上週（2026-12-06，Hough 自動抓線）與本週（爬坡隊 LIMES 自車道線）在同 13 張 KITTI 的角度比較。
統一用量測工具的符號：θ = arctan((v − c_y)/f_y)，正＝地平線在光心下方（相機往上抬）。
  θ_Hough   ：上週工具的自動線（results/horizon_vp_tool/data.js auto_lines）
  θ_LIMES   ：本週 LIMES 自車道兩線下半段的滅點（limes_lines）
  −θ0       ：LIMES 近場寬度校正的俯仰（θ0 正＝低頭，換號後同一符號）
  −a        ：3D 標註擬合的每張等效角（參考，非量測）
輸出：hough_vs_limes.csv、fig_hough_vs_limes.png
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
t = open(os.path.join(ROOT, 'results/horizon_vp_tool/data.js'), encoding='utf-8').read()
D = json.loads(t[t.index('['):t.rindex(']') + 1])
li = pd.read_csv(os.path.join(OUT, 'label_elevation_images.csv'), dtype={'image': str}).set_index('image')


def vp_deg(e, L):
    (x1, y1), (x2, y2) = L[0]; (x3, y3), (x4, y4) = L[1]
    a1 = (x2 - x1) / (y2 - y1); b1 = x1 - a1 * y1; a2 = (x4 - x3) / (y4 - y3); b2 = x3 - a2 * y3
    return float(np.degrees(np.arctan(((b2 - b1) / (a1 - a2) - e['cy']) / e['fy'])))


rows = []
for e in D:
    if e['dataset'] != 'KITTI': continue
    lab = li.a_img_deg.get(e['name'], np.nan)
    rows.append(dict(image=e['name'], hough_deg=vp_deg(e, e['auto_lines']), limes_vp_deg=vp_deg(e, e['limes_lines']),
                     limes_theta0_neg_deg=-e['limes_theta0_deg'] if e['limes_theta0_deg'] is not None else np.nan,
                     limes_quality_ok=e['limes_theta0_deg'] is not None, label_neg_a_deg=-lab))
d = pd.DataFrame(rows); d.to_csv(os.path.join(OUT, 'hough_vs_limes.csv'), index=False, float_format='%.3f')
print(d.round(2).to_string())
ok = d[d.limes_quality_ok]
for k in ('hough_deg', 'limes_vp_deg', 'label_neg_a_deg'):
    for nm, x in (('13', d), ('ok9', ok)):
        v = x[k].dropna(); print(k, nm, f'{v.mean():+.3f} ± {v.std(ddof=1):.3f} (n={len(v)})')

fig, ax = plt.subplots(figsize=(12, 4.8))
xs = np.arange(len(d))
ax.scatter(xs - 0.15, d.hough_deg, s=70, color='#7F7F7F', marker='s', label='上週：Hough 自動線', zorder=3)
ax.scatter(xs + 0.0, d.limes_vp_deg, s=80, color='#1F6FD1', marker='o', label='本週：爬坡隊 LIMES 車道線滅點', zorder=3)
ax.scatter(xs + 0.15, d.label_neg_a_deg, s=80, color='#2CA02C', marker='^', label='參考：3D 標註等效角', zorder=3)
for i, r in d.iterrows():
    ax.plot([i - 0.15, i, i + 0.15], [r.hough_deg, r.limes_vp_deg, r.label_neg_a_deg], color='#BBBBBB', lw=1, zorder=1)
    if not r.limes_quality_ok: ax.text(i, 0.95, '⚠', ha='center', fontsize=13, color='#C00000')
ax.axhline(0, color='#8E44AD', ls='--', lw=1.3)
ax.set_xticks(xs); ax.set_xticklabels(d.image, rotation=0, fontsize=10)
ax.set_ylabel('θ（°；正＝地平線在光心下方）'); ax.set_ylim(-1.9, 1.1); ax.grid(axis='y', alpha=0.3)
ax.legend(loc='lower left', fontsize=10, ncol=3)
ax.set_title('同 13 張 KITTI：⚠＝LIMES 近場品質檢查未通過（線段短或彎）', fontsize=12)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_hough_vs_limes.png'), dpi=160)
# 與 3D 標註等效角的差（只當參考）
m = d.limes_quality_ok & d.label_neg_a_deg.notna()
agree = {k: dict(n=int(m.sum()), mae=float((d.loc[m, k] - d.loc[m, 'label_neg_a_deg']).abs().mean()),
                 corr=float(np.corrcoef(d.loc[m, k], d.loc[m, 'label_neg_a_deg'])[0, 1])) for k in ('hough_deg', 'limes_vp_deg')}
json.dump(dict(agree_with_label=agree, n_quality_ok=int(d.limes_quality_ok.sum())), open(os.path.join(OUT, 'hough_vs_limes.json'), 'w'), indent=1)
print(agree)
