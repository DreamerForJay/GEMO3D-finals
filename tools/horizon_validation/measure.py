"""Four-click road VP measurement. Requires numpy and opencv-python (GUI build)."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np


def calibration(path):
    for line in Path(path).read_text().splitlines():
        if line.strip().startswith('P2:'):
            p = np.array([float(x) for x in line.split(':', 1)[1].split()])
            if len(p) != 12 or not np.isfinite(p).all() or p[5] <= 0:
                raise ValueError('P2 must contain 12 finite values and positive fy')
            if not np.allclose(p[[4, 8, 9, 10]], [0, 0, 0, 1]):
                raise ValueError('Expected rectified pinhole P2')
            return float(p[5]), float(p[6])
    raise ValueError('Missing P2')


def vanishing_point(points):
    p = np.asarray(points, dtype=float)
    if p.shape != (4, 2) or not np.isfinite(p).all():
        raise ValueError('Need four finite 2D points')
    h = np.column_stack([p, np.ones(4)])
    a, b = np.cross(h[0], h[1]), np.cross(h[2], h[3])
    scale = np.linalg.norm(a[:2]) * np.linalg.norm(b[:2])
    v = np.cross(a, b)
    if scale == 0 or abs(v[2]) / scale < 1e-4:
        raise ValueError('Duplicate points or nearly parallel lines; select again')
    return v[:2] / v[2]


def depth_error(z, pitch, height=1.65, assumed_pitch=0):
    """Horizontal road distance, up-positive angles; not GEMO3D measured error."""
    if z <= 0 or height <= 0:
        raise ValueError('Distance and camera height must be positive')
    beta = math.atan(height / z) + math.radians(pitch - assumed_pitch)
    if not 1e-9 < beta < math.pi / 2:
        return None  # no finite forward ground intersection
    return height / math.tan(beta) - z


def calculate(points, fy, cy, width, height):
    if fy <= 0 or not all(math.isfinite(x) for x in (fy, cy)):
        raise ValueError('fy must be positive; intrinsics must be finite')
    u, v = vanishing_point(points)
    return dict(W=width, H=height, fy=fy, cy=cy, u_h=float(u), v_h=float(v),
                ratio=float(v / height), q=float((v-cy)/fy),
                pitch_deg=math.degrees(math.atan((v-cy)/fy)))


def draw(image, points, fy, cy):
    out = image.copy()
    h, w = out.shape[:2]
    def dashed(y, color):
        if math.isfinite(y) and 0 <= y < h:
            for x in range(0, w, 24):
                cv2.line(out, (x, round(y)), (min(w-1, x+12), round(y)), color, 2)
    dashed(cy, (0, 210, 0))
    for p in points:
        cv2.circle(out, tuple(map(round, p)), 5, (255, 160, 0), -1)
    message = 'Click left near/far, right near/far | s save | r reset | n next | q quit'
    result = None
    if len(points) == 4:
        try:
            result = calculate(points, fy, cy, w, h)
            for a, b in [(points[0], points[1]), (points[2], points[3])]:
                d = np.subtract(b, a); d = d / np.linalg.norm(d) * 4 * max(w, h)
                ok, start, end = cv2.clipLine((0, 0, w, h), tuple(np.rint(np.subtract(a,d)).astype(int)), tuple(np.rint(np.add(a,d)).astype(int)))
                if ok: cv2.line(out, start, end, (255, 180, 0), 2)
            dashed(result['v_h'], (0, 0, 255))
            u, v = result['u_h'], result['v_h']
            if 0 <= u < w and 0 <= v < h:
                cv2.drawMarker(out, (round(u), round(v)), (0,255,255), cv2.MARKER_CROSS, 18, 2)
            message = f"VP=({u:.2f},{v:.2f})  v/H={result['ratio']:.4f}  pitch={result['pitch_deg']:+.3f} deg"
        except ValueError as exc:
            message = str(exc)
    cv2.rectangle(out, (0, 0), (w-1, 54), (30,30,30), -1)
    cv2.putText(out, message, (8,21), cv2.FONT_HERSHEY_SIMPLEX, .45, (255,255,255), 1)
    cv2.putText(out, 'RED dashed: horizon (roll=0 assumed) | GREEN dashed: cy', (8,43), cv2.FONT_HERSHEY_SIMPLEX, .45, (255,255,255), 1)
    return out, result


def save(out, image_path, calib_path, dataset, points, annotated, result, height, assumed):
    out.mkdir(parents=True, exist_ok=True)
    identity = hashlib.sha256(str(image_path.resolve()).encode()).hexdigest()[:10]
    stem = f'{dataset}_{image_path.stem}_{identity}'
    row = dict(dataset=dataset, image=str(image_path.resolve()), calib=str(calib_path or ''),
               **result, points=points, camera_height_m=height, assumed_pitch_deg=assumed,
               review_status='manual_points_pending_road_validation',
               image_sha256=hashlib.sha256(image_path.read_bytes()).hexdigest())
    if calib_path: row['calib_sha256'] = hashlib.sha256(calib_path.read_bytes()).hexdigest()
    row['theoretical_errors_m'] = {str(z): depth_error(z, result['pitch_deg'], height, assumed) for z in (20,30,40,50,60)}
    (out / (stem+'.json')).write_text(json.dumps(row, indent=2, ensure_ascii=False))
    if not cv2.imwrite(str(out / (stem+'.png')), annotated): raise IOError('PNG save failed')
    records = [json.loads(p.read_text()) for p in sorted(out.glob('*.json')) if p.name != 'summary.json']
    records = [r for r in records if 'pitch_deg' in r]
    columns = ['dataset','image','calib','W','H','fy','cy','u_h','v_h','ratio','q','pitch_deg','review_status']
    with (out/'measurements.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f, fieldnames=columns, extrasaction='ignore');writer.writeheader();writer.writerows(records)
    summary = {}
    for group in sorted({r['dataset'] for r in records}):
        values = np.array([r['pitch_deg'] for r in records if r['dataset']==group])
        summary[group] = dict(n=len(values), mean_deg=float(values.mean()), sample_sd_deg=float(values.std(ddof=1)) if len(values)>1 else None)
    (out/'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(row, ensure_ascii=False, indent=2));print('Saved:', out/stem)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input', type=Path);ap.add_argument('--dataset', choices=['CARLA','KITTI'], required=True)
    ap.add_argument('--calib', type=Path, help='Single calibration file; single image only')
    ap.add_argument('--calib-dir', type=Path);ap.add_argument('--fy',type=float);ap.add_argument('--cy',type=float)
    ap.add_argument('--height',type=float,default=1.65);ap.add_argument('--assumed-pitch',type=float,default=0)
    ap.add_argument('--out',type=Path,default=Path('horizon_measurements'))
    ap.add_argument('--points',type=Path,help='JSON array of four original-resolution points, headless single-image replay')
    args=ap.parse_args()
    paths=sorted(p for p in args.input.iterdir() if p.suffix.lower() in ('.png','.jpg','.jpeg')) if args.input.is_dir() else [args.input]
    if not paths: ap.error('No images')
    if len(paths)>1 and (args.calib or args.points): ap.error('--calib/--points requires single image; use --calib-dir for folders')
    if (args.fy is None)!=(args.cy is None): ap.error('Supply both --fy and --cy')
    if args.height<=0 or not math.isfinite(args.height) or not math.isfinite(args.assumed_pitch): ap.error('Invalid height or assumed pitch')
    for path in paths:
        img=cv2.imread(str(path))
        if img is None: raise ValueError(f'Cannot read {path}')
        cp=args.calib or ((args.calib_dir or path.parent.parent/'calib')/(path.stem+'.txt'))
        if args.fy is not None: fy,cy=args.fy,args.cy;cp=None
        elif cp.exists(): fy,cy=calibration(cp)
        else: fy=float(input(f'{path.name} fy: '));cy=float(input('cy: '));cp=None
        if fy<=0 or not np.isfinite([fy,cy]).all(): raise ValueError('Invalid intrinsics')
        points=json.loads(args.points.read_text()) if args.points else []
        if args.points:
            annotated,result=draw(img,points,fy,cy)
            if result is None: raise ValueError('Invalid replay points')
            save(args.out,path,cp,args.dataset,points,annotated,result,args.height,args.assumed_pitch);continue
        scale=min(1,1400/img.shape[1],850/img.shape[0]);window='GEMO3D horizon'
        cv2.namedWindow(window,cv2.WINDOW_AUTOSIZE)
        def click(event,x,y,flags,param):
            if event==cv2.EVENT_LBUTTONDOWN and len(points)<4:
                points.append([x/scale,y/scale])
                if len(points)==4:
                    try:
                        r=calculate(points,fy,cy,img.shape[1],img.shape[0]);print(r)
                        for z in (20,40,60): print(f'{z} m theoretical signed error:',depth_error(z,r['pitch_deg'],args.height,args.assumed_pitch))
                    except ValueError as e: print(e)
            elif event==cv2.EVENT_RBUTTONDOWN and points: points.pop()
        cv2.setMouseCallback(window,click)
        while True:
            annotated,result=draw(img,points,fy,cy)
            cv2.imshow(window,cv2.resize(annotated,None,fx=scale,fy=scale))
            key=cv2.waitKey(30)&255
            if key==ord('s') and result is not None: save(args.out,path,cp,args.dataset,points,annotated,result,args.height,args.assumed_pitch)
            elif key==ord('r'): points.clear()
            elif key==ord('n'): break
            elif key==ord('q') or cv2.getWindowProperty(window,cv2.WND_PROP_VISIBLE)<1: cv2.destroyAllWindows();return
        cv2.destroyAllWindows()


if __name__=='__main__': main()
