#!/usr/bin/env python3
"""系統反應時間上界：障礙物被估在 Z_est（偏遠），實際在 Z_true。
可用時間 T_sys = (Z_true - v*t_h - v^2/(2a)) / v ；t_h＝駕駛反應時間，a＝減速度（皆為假設，須在文中列出）。
負值代表即使系統零延遲也煞不住。"""
import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--z_true', type=float, default=43.0); ap.add_argument('--t_human', type=float, default=1.5)
ap.add_argument('--decel', type=float, default=7.0)
a = ap.parse_args()
print(f'Z_true={a.z_true} m, t_human={a.t_human} s, decel={a.decel} m/s^2 (assumed)')
print(f"{'km/h':>5} {'react_m':>8} {'brake_m':>8} {'T_sys_s':>8}")
for kmh in (36, 50, 70):
    v = kmh / 3.6
    r, b = v * a.t_human, v * v / (2 * a.decel)
    print(f'{kmh:>5} {r:>8.1f} {b:>8.1f} {(a.z_true - r - b) / v:>8.2f}')
