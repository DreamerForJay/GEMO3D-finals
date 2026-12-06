"""1206 地平線報告用圖（風格參考實驗室 Digital Twin 0806 簡報：白底、標記點折線、誤差棒、清楚的軸標）。

輸出 results/horizon_report_20261206/：
  fig_concept.png        示意：鏡頭低頭／水平／抬頭時地平線在畫面中的位置
  fig_method.png         量法：左右道路邊線 → 滅點 → 地平線，與光心高度比較
  fig_validation.png     CARLA 已知角度驗證（設定角度 vs 量到角度）
  fig_senior_vs_kitti.png 學姊 CARLA 訓練影像與 KITTI 影像對照
  fig_horizon_compare.png 學姊 CARLA 四組 vs KITTI 的地平線高度（平均 ± 標準差，含每張影像）
  fig_kitti_gallery.png  KITTI 13 張，每張標出量到的角度
  fig_distance_error.png 角度落差 × 距離 → 距離估算誤差
資料：results/horizon_vp_tool/{data.js, auto_measurements.csv}、senior_carla_horizon.csv
"""
import csv, json, math
from pathlib import Path
import numpy as np
from PIL import Image

R = Path(__file__).resolve().parent
T = R / 'results/horizon_vp_tool'
OUT = R / 'results/horizon_report_20261206'
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
BLUE, RED, GREEN, PURPLE = '#1f77b4', '#d62728', '#2ca02c', '#8e2bd9'
ORANGE = '#ff7f0e'
H_CAM, FY, CY = 1.65, 721.5377, 172.854
KW = dict(fontsize=13, fontweight='bold', bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='none', alpha=0.85))


def data():
    s = (T / 'data.js').read_text()
    return {e['id']: e for e in json.loads(s[s.index('['):s.rindex(']') + 1])}


def vp(lines):
    h = lambda p: np.array([p[0], p[1], 1.0])
    v = np.cross(np.cross(h(lines[0][0]), h(lines[0][1])), np.cross(h(lines[1][0]), h(lines[1][1])))
    return v[:2] / v[2]


def draw(ax, img, lines, cy, lw=3, labels=True):
    ax.imshow(img)
    H, W = img.shape[:2]
    v = vp(lines)
    for k, l in enumerate(lines):
        c = BLUE if k == 0 else RED
        far = l[0] if abs(l[0][1] - v[1]) < abs(l[1][1] - v[1]) else l[1]
        near = l[1] if far is l[0] else l[0]
        ax.plot([near[0], far[0]], [near[1], far[1]], color=c, lw=lw)
        ax.plot([far[0], v[0]], [far[1], v[1]], color=c, lw=lw / 2, ls='--')
    ax.axhline(v[1], color=GREEN, lw=lw * 0.75)
    ax.axhline(cy, color=PURPLE, lw=lw * 0.75, ls=(0, (6, 4)))
    ax.scatter([v[0]], [v[1]], marker='*', s=120 * lw, color='#ffd400', edgecolor='black', zorder=5)
    ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color('#999')
    if labels:
        ax.text(W - 8, v[1] - 6, f'地平線 {v[1]:.1f} px', color=GREEN, ha='right', va='bottom', **KW)
        ax.text(W - 8, cy + 22, f'光心 cy {cy:.1f} px', color=PURPLE, ha='right', va='top', **KW)
    return v


def setup():
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import font_manager
    import matplotlib.pyplot as plt
    font_manager.fontManager.addfont(FONT)
    plt.rcParams.update({'font.family': font_manager.FontProperties(fname=FONT).get_name(),
                         'axes.unicode_minus': False, 'font.size': 13, 'axes.labelsize': 14,
                         'legend.fontsize': 12, 'xtick.labelsize': 12, 'ytick.labelsize': 12})
    return plt


def save(fig, name):
    fig.savefig(OUT / name, dpi=170, bbox_inches='tight', facecolor='white')


def main():
    plt = setup()
    OUT.mkdir(parents=True, exist_ok=True)
    D = data()
    auto = {r['dataset'] + '_' + r['image']: r for r in csv.DictReader(open(T / 'auto_measurements.csv'))}
    kitti = [r for r in auto.values() if r['dataset'] == 'KITTI']
    senior = list(csv.DictReader(open(OUT / 'senior_carla_horizon.csv')))

    # 1 概念示意：同一張影像用不同裁切位置模擬鏡頭上下轉動
    e = D['KITTI_005727']; img = np.asarray(Image.open(T / e['img'])); v0 = vp(e['auto_lines'])[1]
    fig, axs = plt.subplots(1, 3, figsize=(15, 2.5))
    for ax, top, name in [(axs[0], 70, '鏡頭往下低頭\n→ 地平線在畫面中往上'), (axs[1], 35, '鏡頭水平\n→ 地平線在畫面中央'), (axs[2], 0, '鏡頭往上抬頭\n→ 地平線在畫面中往下')]:
        crop = img[top:top + 305]
        ax.imshow(crop); ax.set_xticks([]); ax.set_yticks([])
        ax.axhline(v0 - top, color=GREEN, lw=2.5)
        ax.axhline(152, color=PURPLE, lw=2, ls=(0, (6, 4)))
        ax.set_title(name, fontsize=14)
    fig.text(0.5, 0.02, '示意圖：用同一張 KITTI 影像的不同裁切位置模擬鏡頭上下轉動。綠線＝地平線，紫虛線＝畫面中央（光心高度）', ha='center', fontsize=12, color='#444')
    save(fig, 'fig_concept.png'); plt.close(fig)

    # 2 量法
    fig, ax = plt.subplots(figsize=(13, 4.4))
    v = draw(ax, img, e['auto_lines'], e['cy'], labels=False)
    ax.text(40, 320, '左側道路邊線', color=BLUE, **KW)
    ax.text(1000, 300, '右側道路邊線', color=RED, **KW)
    ax.annotate('兩線延長的交點（滅點）', xy=(v[0], v[1]), xytext=(v[0] - 360, 60), arrowprops=dict(arrowstyle='->', lw=1.5), **KW)
    ax.text(10, v[1] - 8, f'地平線高度 v = {v[1]:.1f} px（滅點在第幾列像素）', color=GREEN, va='bottom', **KW)
    ax.text(10, e['cy'] + 26, f'光心高度 cy = {e["cy"]:.1f} px（相機水平時地平線應在的位置）', color=PURPLE, va='top', **KW)
    save(fig, 'fig_method.png'); plt.close(fig)

    # 3 方法驗證
    cs = sorted([r for r in auto.values() if r['dataset'] == 'CARLA'], key=lambda r: float(r['pitch_up_gt_deg']))
    gt = [float(r['pitch_up_gt_deg']) for r in cs]; est = [float(r['pitch_up_est_deg']) for r in cs]
    fig, ax = plt.subplots(figsize=(6.4, 5.2))
    ax.plot([-12, 12], [-12, 12], color='gray', ls='--', lw=1.2, label='理想（量到＝設定）')
    ax.plot(gt, est, 'o', color=ORANGE, ms=10, label='CARLA 量到的角度')
    for g, s in zip(gt, est):
        ax.annotate(f'{s:+.2f}°', (g, s), xytext=(8, -14), textcoords='offset points', fontsize=12)
    ax.set_xlabel('CARLA 設定的相機俯仰角（°）'); ax.set_ylabel('用地平線量到的俯仰角（°）')
    ax.set_xlim(-12, 12); ax.set_ylim(-12, 12); ax.set_xticks([-10, -5, 0, 5, 10]); ax.set_yticks([-10, -5, 0, 5, 10])
    ax.grid(alpha=0.3); ax.legend(loc='upper left')
    save(fig, 'fig_validation.png'); plt.close(fig)

    # 4 學姊 CARLA vs KITTI
    s0 = next(r for r in senior if r['set'] == 'sed' and r['image'] == '000000')
    simg = np.asarray(Image.open(s0['src']).convert('RGB'))
    sl = [[[float(x) for x in s0['left'].split()[:2]], [float(x) for x in s0['left'].split()[2:]]],
          [[float(x) for x in s0['right'].split()[:2]], [float(x) for x in s0['right'].split()[2:]]]]
    fig, axs = plt.subplots(2, 1, figsize=(13, 8.2))
    draw(axs[0], simg, sl, float(s0['cy']))
    axs[0].set_title(f'學姊 CARLA 訓練影像（目標車 Dodge Charger，000000，相機 0°）　量到 {float(s0["pitch_up_est_deg"]):+.2f}°', fontsize=15, loc='left')
    k0 = auto['KITTI_005727']
    draw(axs[1], img, e['auto_lines'], e['cy'])
    axs[1].set_title(f'KITTI 真實道路（005727，相機角度未知）　量到 {float(k0["pitch_up_est_deg"]):+.2f}°', fontsize=15, loc='left')
    fig.tight_layout(h_pad=2.0)
    save(fig, 'fig_senior_vs_kitti.png'); plt.close(fig)

    # 5 地平線高度比較：學姊四組 vs KITTI
    groups = [('sed', 'Sedan\nDodge Charger'), ('sed_lincoln', 'Sedan\nLincoln MKZ'), ('suv', 'SUV\nAudi e-tron'), ('com', '小型車\nMini Cooper')]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    rng = np.random.default_rng(0)
    xs, labels = [], []
    for i, (k, lab) in enumerate(groups):
        ys = np.array([float(r['horizon_y_px']) for r in senior if r['set'] == k])
        ax.scatter(i + rng.uniform(-0.18, 0.18, len(ys)), ys, s=8, color=ORANGE, alpha=0.25, lw=0)
        ax.errorbar(i, ys.mean(), yerr=ys.std(ddof=1), fmt='o', color=ORANGE, ms=10, capsize=6, lw=2,
                    label='學姊 CARLA 四組（相機都是 0°）' if i == 0 else None)
        ax.annotate(f'{ys.mean():.1f}', (i, ys.mean()), xytext=(14, -4), textcoords='offset points', fontsize=12)
        labels.append(f'目標車\n{lab}\nn={len(ys)}')
    ky = np.array([float(r['horizon_y_px']) for r in kitti]); i = len(groups)
    ax.scatter(i + rng.uniform(-0.18, 0.18, len(ky)), ky, s=30, color=BLUE, alpha=0.5, lw=0)
    ax.errorbar(i, ky.mean(), yerr=ky.std(ddof=1), fmt='s', color=BLUE, ms=10, capsize=6, lw=2, label='KITTI 實景（角度未知）')
    ax.annotate(f'{ky.mean():.1f}', (i, ky.mean()), xytext=(14, -4), textcoords='offset points', fontsize=12)
    labels.append(f'KITTI\n平坦直路\nn={len(ky)}')
    ax.axhline(CY, color=PURPLE, ls=(0, (6, 4)), lw=1.8, label=f'光心高度 cy = {CY:.1f} px（相機水平的位置）')
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels, fontsize=11)
    ax.set_ylabel('地平線高度 v（px，影像由上往下數）'); ax.set_ylim(181, 163)  # 反轉：影像上方在上
    sec = ax.secondary_yaxis('right', functions=(lambda y: np.degrees(np.arctan((np.asarray(y) - CY) / FY)),
                                                 lambda d: CY + FY * np.tan(np.radians(np.asarray(d)))))
    sec.set_ylabel('對應俯仰角（°，正＝抬頭）')
    ax.grid(axis='y', alpha=0.3); ax.legend(loc='lower left', fontsize=11)
    save(fig, 'fig_horizon_compare.png'); plt.close(fig)

    # 6 KITTI 13 張
    n = len(kitti); cols = 5; rows_ = math.ceil(n / cols)
    fig, axs = plt.subplots(rows_, cols, figsize=(17, rows_ * 1.75 + 0.3))
    for ax in axs.flat:
        ax.axis('off')
    for ax, r in zip(axs.flat, kitti):
        ek = D['KITTI_' + r['image']]
        draw(ax, np.asarray(Image.open(T / ek['img'])), ek['auto_lines'], ek['cy'], lw=1.6, labels=False)
        ax.axis('on'); ax.set_xticks([]); ax.set_yticks([])
        th = float(r['pitch_up_est_deg'])
        ax.set_title(f'{r["image"]}　量到 {th:+.2f}°', fontsize=13, color=('#b00' if abs(th) > 0.3 else 'black'))
    fig.tight_layout(h_pad=0.8, w_pad=0.5)
    save(fig, 'fig_kitti_gallery.png'); plt.close(fig)

    # 7 角度落差 × 距離 → 距離誤差
    z = np.arange(5, 61, 5.0)
    zest = lambda d: H_CAM / np.tan(np.arctan(H_CAM / z) + np.radians(d))
    kd = float(np.mean([float(r['pitch_up_est_deg']) for r in kitti])) - float(np.mean([float(r['pitch_up_est_deg']) for r in senior]))
    fig, ax = plt.subplots(figsize=(9, 5.4))
    for d, c, m, lab in [(kd, 'black', 'o', f'{kd:+.2f}°：KITTI − 學姊 CARLA（實測平均差）'),
                         (0.28, BLUE, 's', '+0.28°：KITTI 張與張之間的變化（1 SD）'),
                         (-0.28, BLUE, 'v', '−0.28°'),
                         (1.0, RED, '^', '+1°：對照'), (-1.0, RED, 'D', '−1°：對照')]:
        ax.plot(z, zest(d) - z, marker=m, color=c, lw=1.8, ms=6, label=lab, ls='-' if d >= 0 else '--')
    ax.axhline(0, color='gray', lw=1)
    ax.set_xlabel('實際距離 GT depth（m）'); ax.set_ylabel('距離估算誤差（m，正＝估太遠）')
    ax.set_ylim(-25, 40); ax.grid(alpha=0.3); ax.legend(fontsize=11, loc='upper left')
    save(fig, 'fig_distance_error.png'); plt.close(fig)
    print('wrote', sorted(p.name for p in OUT.glob('fig_*.png')), 'kd', round(kd, 4))


if __name__ == '__main__':
    main()
