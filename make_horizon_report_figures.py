"""12/06 地平線報告用圖：results/horizon_report_20261206/
  fig_method.png        一張 KITTI 影像，標出左右線、滅點、地平線、光心高度
  fig_carla_vs_kitti.png CARLA 0° 與 KITTI 上下對照，標出地平線與光心高度的像素值
資料：results/horizon_vp_tool/data.js（自動偵測的線）與 auto_measurements.csv
"""
import csv, json
from pathlib import Path
import numpy as np
from PIL import Image

R = Path(__file__).resolve().parent
T = R / 'results/horizon_vp_tool'
OUT = R / 'results/horizon_report_20261206'
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
BLUE, RED, GREEN, PURPLE = '#1f6fd1', '#d23c3c', '#12a150', '#8e2bd9'


def data():
    s = (T / 'data.js').read_text()
    return {e['id']: e for e in json.loads(s[s.index('['):s.rindex(']') + 1])}


def vp(lines):
    h = lambda p: np.array([p[0], p[1], 1.0])
    v = np.cross(np.cross(h(lines[0][0]), h(lines[0][1])), np.cross(h(lines[1][0]), h(lines[1][1])))
    return v[:2] / v[2]


def draw(ax, e, labels=True, title=None):
    ax.imshow(np.asarray(Image.open(T / e['img'])))
    W, H, cy = e['W'], e['H'], e['cy']
    v = vp(e['auto_lines'])
    for k, l in enumerate(e['auto_lines']):
        c = BLUE if k == 0 else RED
        far = l[0] if abs(l[0][1] - v[1]) < abs(l[1][1] - v[1]) else l[1]
        near = l[1] if far is l[0] else l[0]
        ax.plot([near[0], far[0]], [near[1], far[1]], color=c, lw=3)
        ax.plot([far[0], v[0]], [far[1], v[1]], color=c, lw=1.5, ls='--')
    ax.axhline(v[1], color=GREEN, lw=2.2)
    ax.axhline(cy, color=PURPLE, lw=2.2, ls=(0, (6, 4)))
    ax.scatter([v[0]], [v[1]], marker='*', s=380, color='#ffd400', edgecolor='black', zorder=5)
    ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color('#888')
    if title:
        ax.set_title(title, fontsize=15, loc='left', pad=6)
    return v


def main():
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import font_manager
    import matplotlib.pyplot as plt
    font_manager.fontManager.addfont(FONT)
    plt.rcParams['font.family'] = font_manager.FontProperties(fname=FONT).get_name()
    OUT.mkdir(parents=True, exist_ok=True)
    D = data()

    # 方法示意：KITTI 005727，旁邊用文字標註每條線
    e = D['KITTI_005727']
    fig, ax = plt.subplots(figsize=(13, 4.6))
    v = draw(ax, e)
    kw = dict(fontsize=14, fontweight='bold', bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='none', alpha=0.85))
    ax.annotate('左側道路邊線', xy=(250, 338), xytext=(40, 300), color=BLUE, **kw)
    ax.annotate('右側道路邊線', xy=(1080, 330), xytext=(1000, 290), color=RED, **kw)
    ax.annotate('兩線延長的交點＝滅點', xy=(v[0], v[1]), xytext=(v[0] - 330, 60), color='black',
                arrowprops=dict(arrowstyle='->', lw=1.5), **kw)
    ax.text(10, v[1] - 8, f'地平線（量到的）v = {v[1]:.1f} px', color=GREEN, va='bottom', **kw)
    ax.text(10, e['cy'] + 26, f'光心高度 cy = {e["cy"]:.1f} px（calib 給定）', color=PURPLE, va='top', **kw)
    fig.tight_layout()
    fig.savefig(OUT / 'fig_method.png', dpi=170, bbox_inches='tight', facecolor='white')
    plt.close(fig)

    # CARLA 0° vs KITTI 上下對照
    rows = {r['dataset'] + '_' + r['image']: r for r in csv.DictReader(open(T / 'auto_measurements.csv'))}
    fig, axs = plt.subplots(2, 1, figsize=(13, 8.4))
    for ax, key, name in [(axs[0], 'CARLA_p00', 'CARLA 模擬（相機設定 0°）'),
                          (axs[1], 'KITTI_005727', 'KITTI 真實道路（005727）')]:
        e = D[key]; r = rows[key]
        v = draw(ax, e, title=f'{name}　地平線 {float(r["horizon_y_px"]):.1f} px　俯仰角 {float(r["pitch_up_est_deg"]):+.2f}°')
        ax.text(e['W'] - 8, v[1] - 6, f'地平線 {v[1]:.1f} px', color=GREEN, ha='right', va='bottom', **kw)
        ax.text(e['W'] - 8, e['cy'] + 22, f'光心 cy {e["cy"]:.1f} px', color=PURPLE, ha='right', va='top', **kw)
    fig.tight_layout(h_pad=2.5)
    fig.savefig(OUT / 'fig_carla_vs_kitti.png', dpi=170, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('wrote', sorted(p.name for p in OUT.glob('*.png')))


if __name__ == '__main__':
    main()
