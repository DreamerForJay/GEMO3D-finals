import csv,json,hashlib
from pathlib import Path
import numpy as np
R=Path('/home/e114/Desktop/GEMO3D-finals');out=R/'results/pitch_meeting_20261129'
P=Path('/home/e114/eval_kitti/build/results/kitti/unknown_hwl/pred/data');G=Path('/home/e114/KITTI_ROOT/training/label_2')
rows=[];coverage=[];sources={}
def iou(a,b):
 d=np.maximum(0,np.minimum(a[2:],b[2:])-np.maximum(a[:2],b[:2]));x=np.prod(d);return x/(np.prod(a[2:]-a[:2])+np.prod(b[2:]-b[:2])-x+1e-12)
for pp in sorted(P.glob('*.txt')):
 gp=G/pp.name
 if not gp.exists():continue
 for p in [pp,gp]:sources[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
 gt=[s.split() for s in gp.read_text().splitlines() if s.split()[0]=='Car'];pr=[s.split() for s in pp.read_text().splitlines() if s.split()[0]=='Car']
 cand=sorted([(iou(np.array(g[4:8],float),np.array(p[4:8],float)),i,j) for i,g in enumerate(gt) for j,p in enumerate(pr)],reverse=True);ug=set();up=set()
 for score,i,j in cand:
  if score<.3:break
  if i in ug or j in up:continue
  ug.add(i);up.add(j);g,p=gt[i],pr[j];z=float(g[13]);pz=float(p[13])
  rows.append(dict(image_id=pp.stem,gt_index=i,pred_index=j,iou2d=score,gt_z_m=z,pred_z_m=pz,error_m=pz-z,gt_truncation=float(g[1]),gt_occlusion=int(g[2])))
 coverage.append(dict(image_id=pp.stem,gt_car=len(gt),pred_car=len(pr),matched=len(ug),unmatched_gt=len(gt)-len(ug),unmatched_pred=len(pr)-len(up)))
for name,rs in [('kitti_matches',rows),('kitti_coverage',coverage)]:
 with (out/(name+'.csv')).open('w') as f:w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def stats(rs):
 e=np.array([x['error_m'] for x in rs]);return dict(n=len(e),bias_m=float(e.mean()),mae_m=float(abs(e).mean()),rmse_m=float(np.sqrt((e*e).mean()))) if len(e) else dict(n=0)
s=dict(frames=len(coverage),gt_car=sum(x['gt_car'] for x in coverage),pred_car=sum(x['pred_car'] for x in coverage),matched=len(rows),bins={f'{a}-{b}':stats([x for x in rows if a<=x['gt_z_m']<b]) for a,b in [(5,10),(10,20),(20,30),(30,40),(5,40)]},matching='Car only; greedy one-to-one 2D IoU>=0.3; matched-only; not KITTI official AP',depth='KITTI camera optical Z, meters',inference='historical unknown_hwl predictions, not rerun or configuration-matched to CARLA')
s['iou_0_5_sensitivity']={f'{a}-{b}':stats([x for x in rows if a<=x['gt_z_m']<b and x['iou2d']>=.5]) for a,b in [(5,10),(10,20),(20,30),(30,40),(5,40)]}
(out/'kitti_summary.json').write_text(json.dumps(s,indent=2));(out/'kitti_sources.json').write_text(json.dumps(sources,indent=2));print(json.dumps(s,indent=2))
