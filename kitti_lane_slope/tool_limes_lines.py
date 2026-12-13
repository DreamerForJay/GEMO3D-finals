"""把爬坡隊 LIMES 抓到的自車道線放進 results/horizon_vp_tool（滅點／地平線量測網頁）。

對網頁裡每張影像重跑 LIMES（同 analyze_limes.lanes_for：主點置中、縮放 512×1024、相機高 1.65 m），
取自車道左右兩條線「下半段」（近場，LIMES 最可靠的部分）各擬合一條直線，存成 limes_lines；
另存 LIMES 近場寬度校正的俯仰 θ0（limes_theta0_deg，正＝相機低頭，品質未過則為 null）。
舊的 Hough 自動線保留在 auto_lines，網頁可切換。

用法：python kitti_lane_slope/tool_limes_lines.py --limes ~/Documents/ext/lane-width-road-elevation
"""
import argparse, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, '..', 'results', 'horizon_vp_tool')
sys.path.insert(0, HERE)


def near_line(x, y, frac=0.5):
    """取曲線 y 範圍的下 frac 段，擬合 x = a·y + b，回傳兩個端點（下、上）。"""
    y0, y1 = y.max(), y.min()
    m = y >= y0 - frac * (y0 - y1)
    a, b = np.polyfit(y[m], x[m], 1)
    ys = [float(y[m].max()), float(y[m].min())]
    return [[round(a * v + b, 1), round(v, 1)] for v in ys]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limes', required=True)
    a = ap.parse_args()
    from analyze_limes import lanes_for
    p = os.path.join(TOOL, 'data.js')
    t = open(p, encoding='utf-8').read()
    D = json.loads(t[t.index('['):t.rindex(']') + 1])
    for e in D:
        kdir = os.path.dirname(os.path.dirname(e['src']))
        iid = os.path.splitext(os.path.basename(e['src']))[0]
        _, lanes, K, res = lanes_for(os.path.expanduser(a.limes), kdir, iid)
        e['limes_lines'] = [near_line(x, y) for x, y in lanes] if len(lanes) == 2 else None
        est = res.get('_nf')
        ok = est is not None and est['quality_ok'] and np.isfinite(est['theta0_deg'])
        e['limes_theta0_deg'] = round(float(est['theta0_deg']), 3) if ok else None
        e['limes_status'] = res.get('w_real_status')
        print(e['id'], 'lines' if e['limes_lines'] else 'NO PAIR', e['limes_theta0_deg'], e['limes_status'], flush=True)
    open(p, 'w', encoding='utf-8').write('window.HVP_DATA = ' + json.dumps(D, ensure_ascii=False, indent=1) + ';\n')


if __name__ == '__main__':
    main()
