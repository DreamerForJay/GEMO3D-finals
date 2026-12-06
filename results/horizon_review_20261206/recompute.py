import sys,json,csv,math,hashlib
from pathlib import Path
import numpy as np,cv2
R=Path('/home/e114/Desktop/GEMO3D-finals');sys.path.insert(0,str(R))
from build_horizon_vp_page import detect,read_p2
out=R/'results/horizon_review_20261206'
items=json.loads((R/'results/horizon_vp_tool/data.js').read_text().split('=',1)[1].strip().rstrip(';'))
rows=[]; tiles=[]
for e in items:
 p=Path(e['src']);im=cv2.imread(str(p));K=read_p2(p.parent.parent/'calib'/(p.stem+'.txt'));d=detect(im)
 if d is None: raise RuntimeError(e['id'])
 a,b,n=d
 l=lambda s:np.cross([s[0],s[1],1],[s[2],s[3],1])
 v=np.cross(l(a),l(b));u,y=v[:2]/v[2];ang=math.degrees(math.atan2(y-K['cy'],K['fy']))
 row=dict(id=e['id'],dataset=e['dataset'],fy=K['fy'],cy=K['cy'],v_h=float(y),pitch_deg=ang,gt_deg=e['gt_pitch'],angle_error_deg=None if e['gt_pitch'] is None else ang-e['gt_pitch'],status='automatic_recomputed_not_manual_flatness_verified',image_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
 rows.append(row)
 for s,col in [(a,(255,180,0)),(b,(0,80,255))]:cv2.line(im,(int(s[0]),int(s[1])),(int(s[2]),int(s[3])),col,3)
 cv2.line(im,(0,round(y)),(im.shape[1]-1,round(y)),(0,220,0),2)
 cv2.line(im,(0,round(K['cy'])),(im.shape[1]-1,round(K['cy'])),(200,0,200),1)
 tile=cv2.resize(im,(621,188));tile=cv2.copyMakeBorder(tile,30,0,0,0,cv2.BORDER_CONSTANT,value=(255,255,255))
 cv2.putText(tile,f"{e['id']}  {ang:+.3f} deg",(8,20),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,0,0),1)
 tiles.append(tile)
c0=next(r['pitch_deg'] for r in rows if r['id']=='CARLA_p00')
for r in rows:r['difference_from_carla0_deg']=r['pitch_deg']-c0
with (out/'recomputed.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
(out/'recomputed.json').write_text(json.dumps(rows,indent=2))
for i in range(0,len(tiles),6):
 part=tiles[i:i+6]
 while len(part)<6:part.append(np.full_like(tiles[0],255))
 cv2.imwrite(str(out/f'review_{i//6+1}.jpg'),np.vstack([np.hstack(part[j:j+2]) for j in range(0,6,2)]))
k=np.array([r['pitch_deg'] for r in rows if r['dataset']=='KITTI'])
print(json.dumps({'n':len(rows),'KITTI_mean':k.mean(),'KITTI_sd':k.std(ddof=1),'CARLA0':c0,'signed_difference':k.mean()-c0,'CARLA_max_abs_error':max(abs(r['angle_error_deg']) for r in rows if r['angle_error_deg'] is not None)},indent=2))
