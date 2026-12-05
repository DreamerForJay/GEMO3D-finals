"""把相機俯仰角落差換算成距離估算誤差（規格書步驟 4）。

模型：相機高 h，焦距 fy，地面點在真實距離 Z 時，與光軸夾角 a = atan(h / Z)。
相機實際上仰 d 度（d>0 抬頭），但估算端仍假設 pitch=0，則看到的夾角為 a + d，
Z_est = h / tan(a + d)。d<0（低頭）時 Z_est 偏大。

用法：
  python horizon_distance_error.py                 # 預設掃描 + 輸出 CSV
  python horizon_distance_error.py --delta -0.13   # 指定單一落差（度）
"""
import argparse, csv, math
from pathlib import Path

H_CAM = 1.65   # 相機離地高度 (m)，KITTI 約 1.65
FY = 721.5377  # KITTI P2 垂直焦距 (px)
DISTANCES = (20, 30, 40, 50, 60)
OUT = Path(__file__).resolve().parent / 'results/horizon_vp_tool/distance_error.csv'


def z_est(z_true, delta_deg, h=H_CAM):
    a = math.atan(h / z_true) + math.radians(delta_deg)
    return h / math.tan(a) if a > 0 else float('inf')


def row(delta, z):
    ze = z_est(z, delta)
    # 該距離的地面點在影像上 v - cy 的像素量，用來說明「差幾個 px」
    px = FY * math.tan(math.atan(H_CAM / z) + math.radians(delta)) - FY * H_CAM / z
    return dict(delta_deg=delta, z_true=z, z_est=round(ze, 3), err_m=round(ze - z, 3),
                err_pct=round((ze - z) / z * 100, 2), shift_px=round(px, 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--delta', type=float, nargs='*')
    ap.add_argument('--out', default=str(OUT))
    a = ap.parse_args()
    # -0.13: 目前自動偵測 KITTI 平均 − CARLA 0°；±0.28: KITTI 張間標準差；0.3: 情境 B 門檻；1.0: 情境 A 門檻
    deltas = a.delta or [-0.13, 0.28, -0.28, 0.3, 1.0, -1.0, 3.0]
    rows = [row(d, z) for d in deltas for z in DISTANCES]
    print(f'h_cam={H_CAM} m, fy={FY} px')
    print(f"{'Δθ(°)':>7} {'Z真(m)':>7} {'Z估(m)':>8} {'誤差(m)':>8} {'誤差%':>7} {'影像位移px':>10}")
    for r in rows:
        print(f"{r['delta_deg']:>7} {r['z_true']:>7} {r['z_est']:>8} {r['err_m']:>8} {r['err_pct']:>7} {r['shift_px']:>10}")
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print('wrote', out)


if __name__ == '__main__':
    main()
