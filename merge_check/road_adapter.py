"""合併介面原型：LIMES 道路剖面 → GEMO3D 相機座標的路面高度（尚未接進 pipeline）。
LIMES：y_samples 以相機為 0、向上為正。GEMO3D/KITTI：Y 向下為正。Z 為同一個相機的前方距離。"""
import numpy as np


class RoadProfile:
    def __init__(self, z_samples, y_up_samples):
        z, y = np.asarray(z_samples, float), np.asarray(y_up_samples, float)
        o = np.argsort(z)
        self.z, self.y_down = z[o], -y[o]

    @classmethod
    def from_pitch_curve(cls, pc):
        """pc = infer_one_clrnet(...)['pitch_curve']；沒有輸出時回傳 None。"""
        return None if pc.get('pitch_at') is None else cls(pc['z_samples'], pc['y_samples'])

    def ground_y(self, z):
        """距離 z 的路面 Y（向下為正）；超出剖面範圍回傳 None（呼叫端應回退，不可外插）。"""
        if not (self.z[0] <= z <= self.z[-1]):
            return None
        return float(np.interp(z, self.z, self.y_down))


if __name__ == '__main__':
    zs = np.linspace(8, 45, 200)
    flat = RoadProfile(zs, np.full_like(zs, -1.65))
    assert abs(flat.ground_y(20) - 1.65) < 1e-9 and flat.ground_y(60) is None
    up = RoadProfile(zs, -1.65 + np.where(zs > 18, (zs - 18) * np.tan(np.radians(6)), 0.0))
    assert abs(up.ground_y(30) - (1.65 - 12 * np.tan(np.radians(6)))) < 1e-3
    print('road_adapter self-test ok')
