"""俯仰角誤差 → 距離誤差 → 補償 → 系統反應時間上界（郭教授 12/13 建議）。

距離模型（以接地點／地平面推距離，BEV 與地面版 tight-fit 都屬此類）：
    相機高 h，真實距離 Z 的車底在光軸下方 atan(h/Z)。若實際相機（或前方路面）多了 Δθ 而系統不知道，
    Z_est = h / tan(atan(h/Z) - Δθ)        Δθ > 0 → 估太遠（危險方向）
補償：每幀量到角度 θ_meas，Z_corr = h / tan(atan(h/Z_est) + θ_meas)，殘差只剩量測誤差 Δθ - θ_meas。
反應時間上界：車速 v，系統以為障礙在 Z_est，實際在 Z_true。
    簡化（郭教授）：t_total = Z_true / v（不煞車就撞上的時間）
    含煞車：需 v·(t_sys + t_human) + v²/(2a) ≤ Z_true → t_sys ≤ (Z_true - v²/(2a))/v - t_human
    誤差吃掉的時間：(Z_est - Z_true)/v
輸入：results/kitti_slope_20261213/label_elevation_images.csv（KITTI 標註等效角）
      results/kitti_slope_20261213/limes_kitti_all.csv（LIMES 每張 θ0，若存在則估量測誤差）
輸出：results/kitti_slope_20261213/error_budget.json、fig_*.png
"""
import json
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
H = 1.65
A_BRAKE, T_HUMAN = 6.0, 1.5


def z_est(Z, dth):
    return H / np.tan(np.arctan(H / Z) - np.radians(dth))


def z_true_from_est(Ze, dth):
    return H / np.tan(np.arctan(H / Ze) + np.radians(dth))


def main():
    res = {}
    Zs = [10, 20, 30, 40, 50, 60]
    dths = [0.1, 0.2, 0.3, 0.5, 1.0]
    res['error_table_m'] = {f'{d}': {f'{Z}': float(z_est(Z, d) - Z) if np.arctan(H / Z) > np.radians(d) else None
                                     for Z in Zs} for d in dths}
    res['error_table_neg_m'] = {f'-{d}': {f'{Z}': float(z_est(Z, -d) - Z) for Z in Zs} for d in dths}

    # KITTI 實際角度分佈（標註）
    li = pd.read_csv(os.path.join(OUT, 'label_elevation_images.csv'), dtype={'image': str})
    a = li.a_img_deg.values
    res['kitti_label_a_img'] = dict(n=int(len(a)), mean=float(a.mean()), std=float(a.std(ddof=1)),
                                    p50_abs=float(np.median(abs(a))), p95_abs=float(np.percentile(abs(a), 95)),
                                    max_abs=float(abs(a).max()))
    # 50 m 處誤差分佈（不補償）：以每張影像的等效角
    Z = 50.0
    ok = np.arctan(H / Z) > np.radians(a)
    err = np.full(len(a), np.inf); err[ok] = z_est(Z, a[ok]) - Z
    res['no_comp_at_50m'] = dict(median_abs=float(np.median(abs(err))), p95_abs=float(np.percentile(abs(err), 95)),
                                 frac_horizon_or_beyond=float((~ok).mean()))

    # 量測誤差：LIMES θ0（正＝相機低頭）vs 標註等效角（正＝前方路面較高）
    lp = os.path.join(OUT, 'limes_kitti_all.csv')
    sig_list = [0.05, 0.1, 0.2, 0.3]
    if os.path.exists(lp):
        lm = pd.read_csv(lp, dtype={'image': str})
        m = lm[(lm.nf_quality_ok == 1)].merge(li[li.n_cars >= 2], on='image')
        if len(m) > 20:
            # 同一事件的兩種看法：相機低頭 θ0 → 前方平路在影像中「較高」→ 等效角 a ≈ +θ0
            d = m.a_img_deg - m.nf_theta0_deg
            res['limes_vs_label'] = dict(n=int(len(m)), corr=float(np.corrcoef(m.a_img_deg, m.nf_theta0_deg)[0, 1]),
                                         diff_mean=float(d.mean()), diff_std=float(d.std(ddof=1)),
                                         diff_mad_sigma=float(1.4826 * np.median(abs(d - d.median()))))
            sig_list = sorted(set(sig_list + [round(res['limes_vs_label']['diff_mad_sigma'], 3)]))
    rng = np.random.default_rng(0)
    comp = {}
    for s in sig_list:
        resid = rng.normal(0, s, len(a))  # 補償後只剩量測誤差
        e = z_est(Z, resid) - Z
        comp[f'{s}'] = dict(median_abs=float(np.median(abs(e))), p95_abs=float(np.percentile(abs(e), 95)))
    res['comp_at_50m_by_meas_sigma'] = comp

    # 反應時間上界
    rt = []
    for kmh in [36, 50, 70]:
        v = kmh / 3.6
        for dth in [0.0, 0.1, 0.3, float(round(np.percentile(abs(a), 95), 2))]:
            Zt = z_true_from_est(50.0, dth)
            rt.append(dict(speed_kmh=kmh, dtheta_deg=dth, z_est=50.0, z_true=float(Zt),
                           t_total_simple_s=float(Zt / v), t_lost_by_error_s=float((50.0 - Zt) / v),
                           brake_dist_m=float(v * v / (2 * A_BRAKE)),
                           t_sys_max_s=float((Zt - v * v / (2 * A_BRAKE)) / v - T_HUMAN)))
    res['reaction'] = rt
    res['assumptions'] = dict(camera_height_m=H, brake_decel_mps2=A_BRAKE, human_reaction_s=T_HUMAN, z_est_m=50.0)
    json.dump(res, open(os.path.join(OUT, 'error_budget.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))

    # 圖：距離誤差曲線（含 KITTI 實測角度的 p50/p95 帶）
    fig, ax = plt.subplots(figsize=(10, 5.4))
    Zg = np.linspace(5, 60, 300)
    for d, c in [(0.1, '#9ecae1'), (0.3, '#3182bd'), (0.5, '#08519c'), (1.0, '#08306b')]:
        y = np.where(np.arctan(H / Zg) > np.radians(d), z_est(Zg, d) - Zg, np.nan)
        ax.plot(Zg, y, color=c, lw=2, label=f'+{d}°（估太遠）')
        ax.plot(Zg, z_est(Zg, -d) - Zg, color=c, lw=2, ls='--', label=f'−{d}°（估太近）')
    ax.axhline(0, color='k', lw=0.8)
    ax.axvline(50, color='gray', ls=':')
    ax.set_xlabel('真實距離 Z（m）'); ax.set_ylabel('距離誤差 Z_est − Z（m）')
    ax.set_ylim(-25, 40); ax.grid(alpha=0.3); ax.legend(ncol=2, fontsize=10, loc='upper left')
    ax.set_title(f'相機高 {H} m，以接地點推距離：角度誤差 Δθ 對距離的影響', fontsize=13)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'fig_error_curve.png'), dpi=150); plt.close(fig)


if __name__ == '__main__':
    main()
