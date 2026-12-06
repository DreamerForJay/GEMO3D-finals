"""產生網頁第 ② 頁「怎麼判斷」用的實例對照圖 figures/review_examples.png。

(a) 對：KITTI 001450 自動偵測線（兩線壓在路緣上，延長後交在路的盡頭）
(b) 偏了（示範）：同一張，把右線故意拉到路旁的建築／樹上，交點跑離路的盡頭
(c) 要放大看：KITTI 000792 右線只有一小段，可能貼在陰影上
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image

R = Path(__file__).resolve().parent
T = R / 'results/horizon_vp_tool'
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'


def data():
    s = (T / 'data.js').read_text()
    return {e['id']: e for e in json.loads(s[s.index('['):s.rindex(']') + 1])}


def vp(lines):
    h = lambda p: np.array([p[0], p[1], 1.0])
    l1 = np.cross(h(lines[0][0]), h(lines[0][1])); l2 = np.cross(h(lines[1][0]), h(lines[1][1]))
    v = np.cross(l1, l2)
    return v[:2] / v[2]


def panel(ax, e, lines, title, color, note):
    img = np.asarray(Image.open(T / e['img']))
    ax.imshow(img)
    v = vp(lines)
    for k, l in enumerate(lines):
        c = '#1f6fd1' if k == 0 else '#d23c3c'
        (x0, y0), (x1, y1) = l
        ax.plot([x0, x1], [y0, y1], color=c, lw=3)
        far = l[0] if abs(l[0][1] - v[1]) < abs(l[1][1] - v[1]) else l[1]
        ax.plot([far[0], v[0]], [far[1], v[1]], color=c, lw=1.6, ls='--')
        ax.scatter([x0, x1], [y0, y1], s=40, color=c, edgecolor='white', zorder=4)
    ax.scatter([v[0]], [v[1]], marker='*', s=420, color='#ffd400', edgecolor='black', zorder=5)
    ax.set_xlim(0, e['W']); ax.set_ylim(e['H'], 0); ax.axis('off')
    ax.set_title(title, fontsize=15, color=color, loc='left', fontweight='bold')
    ax.text(0, 1.0 + 0.0, '', transform=ax.transAxes)
    ax.text(0.0, -0.04, note, transform=ax.transAxes, va='top', fontsize=11.5, linespacing=1.6)


def main():
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import font_manager
    import matplotlib.pyplot as plt
    font_manager.fontManager.addfont(FONT)
    plt.rcParams['font.family'] = font_manager.FontProperties(fname=FONT).get_name()
    D = data()
    good = D['KITTI_001450']; short = D['KITTI_000792']
    bad_lines = json.loads(json.dumps(good['auto_lines']))
    # 示範錯誤：右線的遠端點拉到路旁建築高處，方向不再和道路平行
    near = max(bad_lines[1], key=lambda p: p[1])
    bad_lines[1] = [near, [near[0] - 260, 120.0]]

    fig, axs = plt.subplots(3, 1, figsize=(11, 13.5))
    panel(axs[0], good, good['auto_lines'], '【對】按「對，有貼齊」', '#17733a',
          '藍線壓在左邊路緣、紅線壓在右邊路緣，兩條都順著道路方向。\n'
          '延長的虛線在「路的盡頭」交會（★），★ 落在遠方道路消失的地方。')
    panel(axs[1], good, bad_lines, '【偏了】示範，故意畫錯 —— 按「偏了，我來修正」', '#a05e00',
          '紅線沒有貼在路緣上，而是斜斜跑到路旁的東西上，方向和道路不平行。\n'
          '結果 ★ 跑到天空或路旁，不在路的盡頭。→ 把紅色圓點拖回右邊路緣上。')
    panel(axs[2], short, short['auto_lines'], '【要放大看】KITTI 000792', '#7a4b00',
          '紅線只有一小段（右下方），可能貼在陰影或短虛線上，方向不可靠。\n'
          '→ 按「偏了，我來修正」，把紅線拉長，兩個圓點都放在右側白色實線上（一近一遠）。')
    fig.tight_layout(h_pad=4.5)
    out = T / 'figures/review_examples.png'
    fig.savefig(out, dpi=110, bbox_inches='tight', facecolor='white')
    print('wrote', out)


if __name__ == '__main__':
    main()
