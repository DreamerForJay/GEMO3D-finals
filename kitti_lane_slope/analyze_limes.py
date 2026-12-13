"""整理 LIMES 全 KITTI 結果＋標註等效角，挑最壞情況，畫動機圖與分佈圖。

輸入：results/kitti_slope_20261213/limes_kitti_all.csv、label_elevation_images.csv、label_elevation_objects.csv
輸出：limes_summary.json、worst_cases.csv、fig_motivation_worst.png、fig_kitti_distribution.png、fig_motivation_combined.png
用法：~/Documents/ext/limes-venv/bin/python kitti_lane_slope/analyze_limes.py --limes ~/Documents/ext/lane-width-road-elevation \
        --kitti ~/KITTI_ROOT/training [--pick 00xxxx]
"""
import argparse
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'results/kitti_slope_20261213')
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font_manager.fontManager.addfont(FONT)
plt.rcParams['font.family'] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams['font.size'] = 12
H_CAM = 1.65


def stats(v):
    v = np.asarray(v, float)
    return dict(n=int(len(v)), mean=float(v.mean()), std=float(v.std(ddof=1)), min=float(v.min()), max=float(v.max()),
                p5=float(np.percentile(v, 5)), p50=float(np.percentile(v, 50)), p95=float(np.percentile(v, 95)),
                frac_abs_gt_0p5=float((abs(v) > 0.5).mean()), frac_abs_gt_1=float((abs(v) > 1).mean()))


def lanes_for(limes, kitti, iid):
    """重跑 LIMES 取得自車道線曲線（原始影像座標）。"""
    sys.path.insert(0, limes)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from utils.env_setup import setup_env
    setup_env()
    import yaml
    from libs.inference.lane_detector import CLRNet
    from libs.inference.pipeline_clrnet import infer_one_clrnet
    from libs.inference.pitch_estimation import NearfieldWidthCalibrator
    from run_limes_kitti import RESIZE, centered, read_p2, KITTI_CAM_H
    cfg = yaml.safe_load(open(os.path.join(limes, 'config/inference_road_lane_segmentation.yaml'), encoding='utf-8'))
    ccfg = yaml.safe_load(open(os.path.join(limes, 'config/lane_detector_clrnet.yaml'), encoding='utf-8'))
    fit, lf, pe = ccfg['fitting'], cfg['lane_fitting'], cfg['pitch_estimation']
    det, cut, mode = CLRNet.from_config(ccfg['clrnet'], device='cuda')
    fx, fy, cx, cy = read_p2(os.path.join(kitti, 'calib', iid + '.txt'))
    img = Image.open(os.path.join(kitti, 'image_2', iid + '.png')).convert('RGB')
    Wo, Ho = img.size
    f_x, f_y = fx * RESIZE[1] / Wo, fy * RESIZE[0] / Ho
    cal = NearfieldWidthCalibrator(f_x, f_y, RESIZE[0], KITTI_CAM_H, sequence=False)
    res = infer_one_clrnet(det, centered(img, cx, cy), RESIZE, lf['num_samples'], f_x, f_y, KITTI_CAM_H,
                           w_real_calibrator=cal, cut_frac=cut, detector_mode=mode, tail=fit['tail'], refine=fit['refine'],
                           nearfield_source=fit['nearfield_source'], ego_guard=fit['ego_guard'], keep_wide=fit['keep_wide'],
                           scale_tolerance=fit['scale_tolerance'], widening_cut=fit['widening_cut'],
                           max_depth_m=fit['max_depth_m'], samples_per_meter=lf['samples_per_meter'], method=pe['method'],
                           last_resort_lane_width=fit['last_resort_lane_width'], return_debug=True)
    res['_nf'] = cal.last_estimate   # 近場寬度校正結果（theta0_deg、quality_ok）
    sx, sy = Wo / RESIZE[1], Ho / RESIZE[0]
    dx, dy = Wo / 2.0 - cx, Ho / 2.0 - cy
    out = []
    for c in (res['debug']['left_curve'], res['debug']['right_curve']):
        if c is None:
            continue
        x = np.asarray(c['x']) * sx - dx; y = np.asarray(c['y']) * sy - dy   # 回到原始影像座標
        out.append((x, y))
    return img, out, (fx, fy, cx, cy), res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limes', required=True)
    ap.add_argument('--kitti', required=True)
    ap.add_argument('--pick', default='', help='人工確認後指定的影像編號（2026-12-13 選 003853）')
    a = ap.parse_args()
    lm = pd.read_csv(os.path.join(OUT, 'limes_kitti_all.csv'), dtype={'image': str})
    li = pd.read_csv(os.path.join(OUT, 'label_elevation_images.csv'), dtype={'image': str})
    lo = pd.read_csv(os.path.join(OUT, 'label_elevation_objects.csv'), dtype={'image': str})
    n = len(lm)
    est = lm[lm.nf_theta0_deg.notna()]
    ok = lm[lm.nf_quality_ok == 1]
    s = dict(images=n,
             funnel=dict(has_ego_pair=int(lm.has_pair.sum()), nearfield_estimate=int(len(est)),
                         quality_ok=int(len(ok)), profile_output=int(lm.output.sum())),
             status_counts=lm.w_real_status.value_counts().to_dict(),
             theta0_quality_ok=stats(ok.nf_theta0_deg),
             theta0_raw_abs_lt5=stats(est.nf_theta0_deg[est.nf_theta0_deg.abs() < 5]),
             grade_change_output=stats(lm.grade_change_deg.dropna()) if lm.output.sum() > 2 else None,
             sec_per_image_median=float(lm.sec.median()))
    m = ok.merge(li[li.n_cars >= 2], on='image')
    d = m.a_img_deg - m.nf_theta0_deg
    s['vs_label'] = dict(n=int(len(m)), corr=float(np.corrcoef(m.a_img_deg, m.nf_theta0_deg)[0, 1]),
                         diff_mean=float(d.mean()), diff_std=float(d.std(ddof=1)),
                         diff_robust_sigma=float(1.4826 * np.median(abs(d - d.median()))))
    # 最壞情況：LIMES 有輸出且自車道線對正常（非路緣／過寬、車道寬 2.8–4.0 m），
    # 並以「自車道附近（|x| < 4 m）、25 m 以外最遠的一台車」的車底高低差換成角度；
    # 不用整張影像的擬合角，避免旁邊另一條高低不同的道路（例如隔著軌道的平行道路）被當成前方坡度。
    g = lm[(lm.output == 1) & (lm.ego_guard == 'ok') & lm.nf_width_m.between(2.8, 4.0)]
    eo = lo[(lo.x.abs() < 4) & (lo.z >= 25)]
    eo = eo.loc[eo.groupby('image').z.idxmax()].rename(columns={'z': 'z_far', 'e_m': 'e_far_m', 'alpha_deg': 'a_img_deg', 'x': 'x_far'})
    c = g.merge(eo[['image', 'z_far', 'x_far', 'e_far_m', 'a_img_deg']], on='image')
    c = c.assign(abs_a=c.a_img_deg.abs()).sort_values('abs_a', ascending=False)
    s['worst_candidates'] = int(len(c))
    c.head(30).to_csv(os.path.join(OUT, 'worst_cases.csv'), index=False, float_format='%.4f')
    # 自動排序第一名常是右側路緣（KITTI 市區右側多無標線）；--pick 指定經人工目視確認兩側都是標線的影像
    pick = a.pick or c.image.iloc[0]
    s['picked_worst'] = pick
    row = c[c.image == pick].iloc[0].to_dict() if (c.image == pick).any() else lm[lm.image == pick].iloc[0].to_dict()
    s['picked_row'] = {k: ((None if not np.isfinite(float(v)) else float(v)) if isinstance(v, (int, float, np.floating, np.integer)) else v) for k, v in row.items()}
    json.dump(s, open(os.path.join(OUT, 'limes_summary.json'), 'w'), indent=1, ensure_ascii=False, default=str)
    print(json.dumps(s, indent=1, ensure_ascii=False, default=str))
    print(c.head(12)[['image', 'nf_theta0_deg', 'a_img_deg', 'z_far', 'x_far', 'e_far_m']].to_string())

    # ---- 動機圖（a）最壞情況 ----
    img, lanes, (fx, fy, cx, cy), res = lanes_for(a.limes, a.kitti, pick)
    th0 = res and row.get('nf_theta0_deg')
    ai = row.get('a_img_deg')
    W, Hh = img.size
    fig, ax = plt.subplots(figsize=(12.4, 4.6))
    ax.imshow(img); ax.set_xlim(0, W); ax.set_ylim(Hh, 0); ax.axis('off')
    for x, y in lanes:
        ax.plot(x, y, color='#00B0F0', lw=3)
    ax.axhline(cy, color='#9467BD', ls='--', lw=2.2)
    ax.text(8, cy - 5, f'光心 $c_y$（相機水平時的地平線）= {cy:.1f} px', color='#9467BD', fontsize=11, va='bottom',
            bbox=dict(fc='white', ec='none', alpha=0.75))
    if ai is not None and np.isfinite(ai):
        vh = cy - fy * np.tan(np.radians(ai))
        ax.axhline(vh, color='#2CA02C', lw=2.4)
        ax.text(W - 8, vh - 5, f'前方路面的實際地平線（由 {row["z_far"]:.0f} m 處同車道車輛的標註）：{ai:+.2f}°，差 {abs(cy - vh):.0f} px',
                color='#1B6E1B', fontsize=11, ha='right', va='bottom', bbox=dict(fc='white', ec='none', alpha=0.75))
    objs = lo[lo.image == pick]
    for _, o in objs.iterrows():
        u = cx + fx * o.x / o.z; v = cy + fy * o.y / o.z
        ax.plot(u, v, 'o', color='#FF7F0E', ms=7, mec='k')
        if abs(o.z - row.get('z_far', -1)) < 0.05:
            ax.annotate(f'同車道 {o.z:.0f} m 的車\n車底比平地高 {o.e_m:+.2f} m', (u, v), xytext=(u + 170, v + 95), color='white', fontsize=10,
                        ha='left', va='top', bbox=dict(fc='#333333', ec='none', alpha=0.8), arrowprops=dict(arrowstyle='->', color='#333333'))
    ax.set_title(f'KITTI {pick}：藍線＝爬坡隊 LIMES 抓到的自車道線，橘點＝車底（KITTI 3D 標註），'
                 f'近場相機俯仰 θ0 = {th0:+.2f}°', fontsize=12)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_motivation_worst.png'), dpi=160); plt.close(fig)

    # ---- （b）全資料集分佈 ----
    fig, ax = plt.subplots(figsize=(12.4, 4.0))
    bins = np.arange(-3.25, 3.3, 0.25)
    ax.hist(li.a_img_deg, bins=bins, color='#2CA02C', alpha=0.55, label=f'前方路面等效角（3D 標註，{len(li)} 張）')
    ax.hist(ok.nf_theta0_deg, bins=bins, color='#1F77B4', alpha=0.55, label=f'近場相機俯仰 θ0（LIMES 車道線，{len(ok)} 張）')
    for v in (-1, 1):
        ax.axvline(v, color='gray', ls=':')
    ax.axvline(ai, color='#C00000', lw=2, label=f'動機圖 {pick}：{ai:+.2f}°')
    ax.set_xlabel('角度（°）；標註：正＝前方路面較高（上坡）；θ0：正＝相機低頭'); ax.set_ylabel('影像數')
    ax.legend(fontsize=10); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_kitti_distribution.png'), dpi=160); plt.close(fig)

    # 合併成計畫書用的一張圖
    A_ = Image.open(os.path.join(OUT, 'fig_motivation_worst.png')); B_ = Image.open(os.path.join(OUT, 'fig_kitti_distribution.png'))
    Wc = max(A_.width, B_.width)
    comb = Image.new('RGB', (Wc, A_.height + B_.height + 40), 'white')
    comb.paste(A_, (0, 0)); comb.paste(B_, (0, A_.height + 40))
    from PIL import ImageDraw, ImageFont
    dr = ImageDraw.Draw(comb); f = ImageFont.truetype(FONT, 36)
    dr.text((10, 8), '(a)', fill='black', font=f); dr.text((10, A_.height + 30), '(b)', fill='black', font=f)
    comb.save(os.path.join(OUT, 'fig_motivation_combined.png'))


if __name__ == '__main__':
    main()
