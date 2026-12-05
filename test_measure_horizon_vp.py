import math
from measure_horizon_vp import intersect, pitch_up_deg, measure


def test_intersect_known_point():
    # 兩線交於 (600, 200)
    vp = intersect((100, 375), (350, 287.5), (1100, 375), (850, 287.5))
    assert abs(vp[0] - 600) < 1e-6 and abs(vp[1] - 200) < 1e-6


def test_parallel_returns_none():
    assert intersect((0, 0), (10, 10), (0, 5), (10, 15)) is None


def test_pitch_sign_carla_convention():
    fy, cy = 721.5377, 172.854
    # 相機上抬 10° → 地平線落在主點下方 fy*tan(10°)
    y = cy + fy * math.tan(math.radians(10))
    assert abs(pitch_up_deg(y, fy, cy) - 10) < 1e-9
    assert abs(pitch_up_deg(cy, fy, cy)) < 1e-12


def test_measure_fields():
    info = dict(name='T', path='x', W=1242, H=375, K=dict(fy=721.5377, cy=172.854), gt_pitch=0.0)
    r = measure(info, [(100, 375), (350, 287.5), (1100, 375), (850, 287.5)])
    assert abs(r['relative_height_pct'] - 200 / 375 * 100) < 1e-9
    assert abs(r['pitch_err_deg'] - r['pitch_up_est_deg']) < 1e-12


def carla_angle_check():
    """資料相依驗證：CARLA 五角度 000000 以 Hough 取左右最長路緣/護欄線段求 VP，與 meta 真值比對。
    註：只在預期地平線以下找線段（用真值遮罩上半部，避免抓到樹影），因此是公式/符號驗證，
    不是盲測。回傳 [(case, gt, est)]；資料不存在時回傳 []。"""
    import json
    from pathlib import Path
    import cv2, numpy as np
    root = Path('/home/e114/KITTI_ROOT/pitch_oncoming_20261129_v1')
    out = []
    for c in ['m10', 'm05', 'p00', 'p05', 'p10']:
        p = root / c / 'KITTIDataset_Carla/training/image_2/000000.png'
        if not p.exists():
            continue
        gt = json.loads((p.parent.parent / 'meta/000000.json').read_text())['camera']['mount_rpy'][1]
        e = cv2.Canny(cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2GRAY), 80, 200)
        e[:max(int(172.854 + 721.5377 * math.tan(math.radians(gt))), 0) + 5] = 0
        L = cv2.HoughLinesP(e, 1, np.pi / 360, 60, minLineLength=80, maxLineGap=8)[:, 0]
        def side(sgn):
            cand = [s for s in L if abs(s[3] - s[1]) > 15 and sgn * (s[2] - s[0]) * (s[3] - s[1]) < 0
                    and abs((s[2] - s[0]) / (s[3] - s[1])) < 4]
            return max(cand, key=lambda s: np.hypot(s[2] - s[0], s[3] - s[1]))
        a, b = side(1), side(-1)
        vp = intersect(a[:2], a[2:], b[:2], b[2:])
        out.append((c, gt, pitch_up_deg(vp[1], 721.5377, 172.854)))
    return out


def test_carla_angles_against_meta():
    for c, gt, est in carla_angle_check():
        assert abs(est - gt) < 0.3, (c, gt, est)


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'):
            f(); print('PASS', n)
    for c, gt, est in carla_angle_check():
        print(f'{c}: meta={gt:+.1f}°  est={est:+.2f}°  err={est - gt:+.2f}°')
