"""論文風格的地平線比較圖與可直接貼上的表格。

輸入：results/horizon_vp_tool/auto_measurements.csv（或人工確認後匯出、欄位相同的 CSV）
輸出：results/horizon_vp_tool/figures_paper/
  fig1_horizon_y_carla_vs_kitti.png  地平線位置 CARLA 0° vs KITTI
  fig2_method_validation.png         方法驗證：CARLA 設定角度 vs 估計角度
  table_horizon.png / .csv / .md     可貼上的數據表（含欄位說明）
用法：python build_horizon_figures.py [--csv 路徑] [--exclude 000792,002907]
"""
import argparse, csv, math, statistics as st
import numpy as np
from pathlib import Path

R = Path(__file__).resolve().parent
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
C_CARLA, C_KITTI, C_CY, C_GRAY = '#D55E00', '#0072B2', '#7B2CBF', '#555555'


def load(path, exclude):
    rows = list(csv.DictReader(open(path, encoding='utf-8')))
    out = []
    for r in rows:
        if r['image'] in exclude:
            continue
        out.append(dict(ds=r['dataset'], img=r['image'], y=float(r['horizon_y_px']),
                        pct=float(r['relative_height_pct']), cy=float(r['cy']), fy=float(r['fy']),
                        th=float(r['pitch_up_est_deg']),
                        gt=float(r['pitch_up_gt_deg']) if r['pitch_up_gt_deg'] else None))
    return out


def setup():
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import font_manager
    import matplotlib.pyplot as plt
    font_manager.fontManager.addfont(FONT)
    plt.rcParams.update({
        'font.family': font_manager.FontProperties(fname=FONT).get_name(),
        'axes.unicode_minus': False, 'font.size': 11, 'axes.labelsize': 12,
        'axes.spines.top': False, 'axes.spines.right': False,
        'axes.grid': True, 'grid.color': '#dddddd', 'grid.linewidth': 0.6,
        'savefig.dpi': 300, 'figure.facecolor': 'white'})
    return plt


def fig1(plt, rows, out):
    carla0 = next(r for r in rows if r['ds'] == 'CARLA' and r['gt'] == 0.0)
    kitti = [r for r in rows if r['ds'] == 'KITTI']
    cy, fy = carla0['cy'], carla0['fy']
    noise = abs(carla0['y'] - cy)  # CARLA 0° 的量測誤差（px），當作雜訊參考
    ys = [r['y'] for r in kitti]
    m, sd = st.mean(ys), st.stdev(ys)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    xs = list(range(1, len(kitti) + 1))
    ax.axhspan(cy - noise, cy + noise, color=C_CY, alpha=0.10, lw=0,
               label=f'量測雜訊帶 ±{noise:.1f} px（CARLA 0° 的量測誤差）')
    ax.axhline(cy, color=C_CY, ls='--', lw=1.6, label=f'光心高度 $c_y$ = {cy:.2f} px（calib 給定）')
    ax.axhline(m, color=C_KITTI, ls=':', lw=1.6, label=f'KITTI 平均 = {m:.1f} px（SD {sd:.1f} px）')
    ax.axhline(carla0['y'], color=C_CARLA, lw=1.6, label=f'CARLA 0° 地平線 = {carla0["y"]:.1f} px')
    ax.scatter(xs, ys, s=46, color=C_KITTI, zorder=3, label='KITTI 各張地平線')
    ax.set_xticks(xs)
    ax.set_xticklabels([r['img'] for r in kitti], rotation=60, ha='right', fontsize=9)
    ax.set_xlabel(f'KITTI 影像編號（平坦直路，{len(kitti)} 張）；影像上緣 $v=0$')
    ax.set_ylabel('地平線高度 $v_h$（px，向下為正）')
    pad = 3
    ax.set_ylim(min(ys + [cy]) - pad, max(ys + [cy]) + pad)
    sec = ax.secondary_yaxis('right',
                             functions=(lambda v: np.degrees(np.arctan((np.asarray(v) - cy) / fy)),
                                        lambda d: cy + fy * np.tan(np.radians(np.asarray(d)))))
    sec.set_ylabel('對應俯仰角（°，正＝抬頭）')
    sec.spines['right'].set_visible(True)
    ax.set_title('CARLA 0° 與 KITTI 平坦路面的地平線位置比較', fontsize=13, pad=10)
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.30), ncol=2, frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(out / 'fig1_horizon_y_carla_vs_kitti.png', bbox_inches='tight')
    plt.close(fig)


def fig2(plt, rows, out):
    cs = sorted([r for r in rows if r['ds'] == 'CARLA' and r['gt'] is not None], key=lambda r: r['gt'])
    gt = [r['gt'] for r in cs]; est = [r['th'] for r in cs]
    err = [e - g for e, g in zip(est, gt)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.5, 4.2), gridspec_kw={'width_ratios': [1.1, 1]})
    a.plot([-11, 11], [-11, 11], color=C_GRAY, ls='--', lw=1.2, label='理想（估計＝設定）')
    a.scatter(gt, est, s=56, color=C_CARLA, zorder=3, label='CARLA 估計值')
    a.set_xlabel('CARLA 設定的相機俯仰角（°）'); a.set_ylabel('滅點法估計的俯仰角（°）')
    a.set_xlim(-11, 11); a.set_ylim(-11, 11); a.set_aspect('equal'); a.legend(frameon=False, fontsize=9)
    a.set_title('(a) 估計值 vs 設定值', fontsize=12)
    b.axhline(0, color=C_GRAY, lw=1)
    b.bar([f'{g:+.0f}' for g in gt], err, color=C_CARLA, width=0.55)
    b.set_xlabel('CARLA 設定的相機俯仰角（°）'); b.set_ylabel('估計誤差 = 估計 − 設定（°）')
    lim = max(0.15, max(abs(e) for e in err) * 1.5); b.set_ylim(-lim, lim)
    for i, e in enumerate(err):
        b.text(i, e + (0.012 if e >= 0 else -0.012), f'{e:+.2f}', ha='center',
               va='bottom' if e >= 0 else 'top', fontsize=9)
    b.set_title(f'(b) 逐角度誤差（最大 {max(abs(e) for e in err):.2f}°）', fontsize=12)
    fig.suptitle('方法驗證：已知角度的 CARLA 影像上，滅點法能否還原俯仰角', fontsize=13)
    fig.tight_layout()
    fig.savefig(out / 'fig2_method_validation.png', bbox_inches='tight')
    plt.close(fig)


NOTE = ('欄位說明：$v_h$＝地平線（滅點）的垂直像素座標，影像上緣為 0；$v_h/H$＝$v_h$ 除以影像高度 H=375；'
        'θ＝arctan(($v_h$−$c_y$)/$f_y$)，正＝抬頭、負＝低頭；$c_y$=172.85 px、$f_y$=721.54 px 為 calib P2 給定。'
        'Δθ＝該張 θ 減去 CARLA 0° 的 θ。數值為自動偵測，尚未逐張人工確認。')


def table(plt, rows, out):
    carla0 = next(r for r in rows if r['ds'] == 'CARLA' and r['gt'] == 0.0)
    kitti = [r for r in rows if r['ds'] == 'KITTI']
    hdr = ['資料集', '影像', 'v_h (px)', 'v_h / H (%)', 'θ (°)', 'Δθ vs CARLA 0° (°)']
    body = [['CARLA 0°', carla0['img'], f"{carla0['y']:.1f}", f"{carla0['pct']:.2f}", f"{carla0['th']:+.2f}", '—']]
    for r in kitti:
        body.append(['KITTI', r['img'], f"{r['y']:.1f}", f"{r['pct']:.2f}", f"{r['th']:+.2f}",
                     f"{r['th'] - carla0['th']:+.2f}"])
    ys = [r['y'] for r in kitti]; ps = [r['pct'] for r in kitti]; ts = [r['th'] for r in kitti]
    body.append(['KITTI 平均', f'n={len(kitti)}', f'{st.mean(ys):.1f}', f'{st.mean(ps):.2f}',
                 f'{st.mean(ts):+.2f}', f'{st.mean(ts) - carla0["th"]:+.2f}'])
    body.append(['KITTI 標準差', '', f'{st.stdev(ys):.1f}', f'{st.stdev(ps):.2f}', f'{st.stdev(ts):.2f}', ''])
    with (out / 'table_horizon.csv').open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(body)
    with (out / 'table_horizon.md').open('w', encoding='utf-8') as f:
        f.write('| ' + ' | '.join(hdr) + ' |\n|' + '---|' * len(hdr) + '\n')
        for b in body:
            f.write('| ' + ' | '.join(b) + ' |\n')
        f.write('\n' + NOTE.replace('$', '') + '\n')
    fig, ax = plt.subplots(figsize=(9, 0.21 * (len(body) + 1) + 0.9))
    ax.axis('off')
    fig.subplots_adjust(bottom=0.17, top=0.99)
    t = ax.table(cellText=body, colLabels=hdr, loc='upper center', cellLoc='center')
    t.auto_set_font_size(False); t.set_fontsize(9.5); t.scale(1, 1.35)
    for (i, j), c in t.get_celld().items():
        c.set_edgecolor('#bbbbbb')
        if i == 0:
            c.set_facecolor('#e8eef6'); c.set_text_props(weight='bold')
        elif i == 1:
            c.set_facecolor('#fbe9dd')
        elif i >= len(body) - 1:
            c.set_facecolor('#f2f2f2'); c.set_text_props(weight='bold')
    import textwrap
    fig.text(0.02, 0.0, '\n'.join(textwrap.wrap(NOTE.replace('$', ''), 62)), fontsize=7.5, color='#333', va='bottom')
    fig.savefig(out / 'table_horizon.png', bbox_inches='tight', pad_inches=0.15)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', default=str(R / 'results/horizon_vp_tool/auto_measurements.csv'))
    ap.add_argument('--exclude', default='')
    ap.add_argument('--out', default=str(R / 'results/horizon_vp_tool/figures_paper'))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rows = load(a.csv, set(filter(None, a.exclude.split(','))))
    plt = setup()
    fig1(plt, rows, out); fig2(plt, rows, out); table(plt, rows, out)
    print('wrote', *sorted(p.name for p in out.iterdir()))


if __name__ == '__main__':
    main()
