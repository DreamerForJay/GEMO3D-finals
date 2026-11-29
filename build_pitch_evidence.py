"""Recompute pitch evidence from current CARLA metadata, KITTI labels and predictions."""
import csv,json,hashlib,math,argparse
from pathlib import Path
from itertools import product
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--output',default='results/pitch_evidence_20261129')
ap.add_argument('--oncoming-study')
args=ap.parse_args()
OUT=ROOT/args.output
OUT.mkdir(exist_ok=True)
A=np.array([[0,1,0],[0,0,-1],[1,0,0.]])
CASES=dict(m10=-10,m05=-5,p00=0,p05=5,p10=10)
STUDIES={'oncoming':'pitch_oncoming_20261022_v1','overtake':'pitch_same_direction_overtake_20261022_v1'}
if args.oncoming_study: STUDIES={'oncoming':args.oncoming_study}
rows=[];sources={};pictures={};inventory={}
def digest(p):
 sources[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
def tf(p,w):return np.c_[p,np.ones(len(p))]@w.T[:,:3]
def iou(a,b):
 d=np.maximum(0,np.minimum(a[2:],b[2:])-np.maximum(a[:2],b[:2]));it=np.prod(d)
 return it/(np.prod(a[2:]-a[:2])+np.prod(b[2:]-b[:2])-it+1e-12)
for scene,study in STUDIES.items():
 inventory[scene]=set()
 for case,pitch in CASES.items():
  base=Path('/home/e114/KITTI_ROOT')/study/case/'KITTIDataset_Carla';split=base/'ImageSets/val.txt';digest(split)
  for ident in split.read_text().split():
   mp=base/'training/meta'/f'{ident}.json';lp=base/'training/label_2'/f'{ident}.txt';pp=Path('/home/e114/eval_kitti/build/results')/study/case/'pred/data'/f'{ident}.txt'
   for path in [mp,lp,pp]:digest(path)
   m=json.loads(mp.read_text());assert len(m['objects'])==1;o=m['objects'][0];inventory[scene].add(o['blueprint'])
   assert max(abs(o['rotation'][i]) for i in (0,2))<.01
   assert abs(m['camera']['mount_rpy'][1]-pitch)<1e-5
   w=np.array(m['extrinsics']).reshape(4,4);l,ww,h=o['dimensions'];y=np.deg2rad(o['rotation'][1]);c,s=np.cos(y),np.sin(y)
   R=np.array([[c,-s,0],[s,c,0],[0,0,1]])
   world=np.array(list(product([-l/2,l/2],[-ww/2,ww/2],[0,h])))@R.T+o['location'];cam=tf(world,w)@A.T
   k=m['intrinsics'];K=np.array([[k['fx'],0,k['cx']],[0,k['fy'],k['cy']],[0,0,1]])
   uv=cam@K.T;uv=uv[:,:2]/uv[:,2,None];box=np.r_[uv.min(0),uv.max(0)];clip=np.clip(box,[0,0,0,0],[1242,375,1242,375])
   labels=[x.split() for x in lp.read_text().splitlines()];assert len(labels)==1;lab=labels[0]
   bottom=tf(np.array([o['location']]),w)[0]@A.T;res=np.linalg.norm(bottom-np.array(lab[11:14],float))
   ang=np.deg2rad(pitch);c,s=np.cos(ang),np.sin(ang);level=np.array([[c,0,-s],[0,1,0],[s,0,c]])
   gt=(cam@A@level.T@A.T).mean(0)[2]
   cand=[]
   for line in pp.read_text().splitlines():
    f=line.split()
    if f and f[0]=='Car':
     b=np.clip(np.array(f[4:8],float),[0,0,0,0],[1242,375,1242,375]);cand.append((iou(clip,b),f,b))
   best=max(cand,key=lambda x:x[0]) if cand else None;matched=bool(best and best[0]>=.3)
   r=dict(scene=scene,case=case,pitch_deg=pitch,image_id=ident,vehicle=o['blueprint'],position_key=str(o.get('manual_gap_m',ident)),gt_depth_m=gt,gt_camera_z_m=float(cam.mean(0)[2]),bottom_transform_residual_m=res,gt_bbox_height_px=box[3]-box[1],matched=matched,world_location=o['location'])
   # Ratio here uses camera optical center depth, not Figure 5's projected vertical segment.
   r['bbox_over_fyH_Zcam']=(box[3]-box[1])*cam.mean(0)[2]/(k['fy']*h)
   r['center_representation_difference_m']=float(np.linalg.norm(cam.mean(0)-(bottom+[0,-h/2,0])))
   if matched:
    f=best[1];pc=np.array(f[11:14],float)+[0,-float(f[8])/2,0];pz=(pc@A@level.T@A.T)[2]
    r.update(pred_camera_z_m=float(pc[2]),camera_z_error_m=float(pc[2]-cam.mean(0)[2]),pred_depth_m=pz,signed_error_m=pz-gt,absolute_error_m=abs(pz-gt),yaw_error_deg=abs((np.rad2deg(float(f[14])-float(lab[14]))+180)%360-180),center_error_m=float(np.linalg.norm(pc-cam.mean(0))))
   rows.append(r);pictures[scene,case,r['position_key']]=(base/'training/image_2'/f'{ident}.png',clip,best[2] if matched else None)
summary={}
for scene in STUDIES:
 groups={c:{r['position_key']:r for r in rows if r['scene']==scene and r['case']==c and r['matched']} for c in CASES}
 common=set.intersection(*(set(g) for g in groups.values()))
 common={x for x in common if max(np.linalg.norm(np.array(groups[c][x]['world_location'])-groups['p00'][x]['world_location']) for c in CASES)<.02}
 assert common
 summary[scene]={'vehicles':sorted(inventory[scene]),'common_positions':len(common),'cases':{}}
 for c in CASES:
  rr=[groups[c][x] for x in common];allr=[r for r in rows if r['scene']==scene and r['case']==c]
  summary[scene]['cases'][c]=dict(pitch=CASES[c],total=len(allr),matched=sum(r['matched'] for r in allr),**{key:float(np.mean([r[key] for r in rr])) for key in ['absolute_error_m','signed_error_m','yaw_error_deg','bbox_over_fyH_Zcam']})
  for r in allr:r['common_position']=r['position_key'] in common and r['matched']
 # Same physical position nearest 20m, not a best-performing frame.
 pos=min(common,key=lambda x:abs(groups['p00'][x]['gt_depth_m']-20))
 font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',26)
 sheet=Image.new('RGB',(1242,445*5),'white');d=ImageDraw.Draw(sheet)
 for j,c in enumerate(CASES):
  r=groups[c][pos];ip,gb,pb=pictures[scene,c,pos];digest(ip);im=Image.open(ip).convert('RGB');di=ImageDraw.Draw(im)
  # Green dashed GT and red solid predicted 2D boxes.
  x1,y1,x2,y2=gb
  for start,end in [((x1,y1),(x2,y1)),((x2,y1),(x2,y2)),((x2,y2),(x1,y2)),((x1,y2),(x1,y1))]:
   a=np.array(start);b=np.array(end);dist=np.linalg.norm(b-a)
   for t in np.arange(0,dist,12):di.line([tuple(a+(b-a)*t/dist),tuple(a+(b-a)*min(t+7,dist)/dist)],fill='#00af60',width=3)
  if pb is not None:di.rectangle(tuple(pb),outline='#ed334b',width=3)
  sheet.paste(im,(0,j*445+70));d.text((12,j*445+6),f'{CASES[c]:+d}°   GT {r["gt_depth_m"]:.2f} m   Pred {r["pred_depth_m"]:.2f} m   Bias {r["signed_error_m"]:+.2f} m   |Yaw error| {r["yaw_error_deg"]:.1f}°',font=font,fill='#192b3c')
  d.text((12,j*445+38),'綠虛線：真值投影外框   紅實線：模型2D框 ｜ 深度：水平相機前向分量',font=font,fill='#192b3c')
 sheet.save(OUT/f'{scene}_images.jpg',quality=90)
# Clearly separated figures.
for metric,title,unit,name in [('absolute_error_m','Depth error vs camera pitch','Mean absolute error (m)','depth'),('signed_error_m','Signed depth bias vs camera pitch','Mean(predicted - GT) (m)','bias'),('yaw_error_deg','Heading error vs camera pitch','Mean wrapped rotation_y error (deg)','yaw'),('bbox_over_fyH_Zcam','Projected box-height geometry vs pitch','Mean h_bbox / (fy H / Z_camera)','height')]:
 fig,ax=plt.subplots(figsize=(8,4.5))
 for scene,ss in summary.items():
  vals=[ss['cases'][c][metric] for c in CASES];ax.plot(list(CASES.values()),vals,'o-',label=f'{scene} (n={ss["common_positions"]})')
  for x,v in zip(CASES.values(),vals):ax.annotate(f'{v:.2f}',(x,v),xytext=(3,5),textcoords='offset points',fontsize=8)
 ax.set(xlabel='CARLA camera pitch (deg; positive = upward)',ylabel=unit,title=title,xticks=list(CASES.values()));ax.grid(alpha=.2);ax.legend();fig.tight_layout();fig.savefig(OUT/f'{name}.png',dpi=170);plt.close(fig)
for scene in STUDIES:
 fig,ax=plt.subplots(figsize=(8,4.5))
 for c in CASES:
  rr=sorted([r for r in rows if r['scene']==scene and r['case']==c and r['common_position']],key=lambda r:r['gt_depth_m'])
  ax.plot([r['gt_depth_m'] for r in rr],[r['signed_error_m'] for r in rr],'.-',label=f'{CASES[c]:+d} deg')
 ax.axhline(0,color='black',lw=.7);ax.set(xlabel='GT level-frame depth (m)',ylabel='Predicted - GT depth (m)',title=scene+' | matched common positions');ax.legend();ax.grid(alpha=.2);fig.tight_layout();fig.savefig(OUT/f'{scene}_distance.png',dpi=170);plt.close(fig)
fields=sorted(set().union(*(r.keys() for r in rows)))
with (OUT/'per_frame.csv').open('w') as f:
 wr=csv.DictWriter(f,fieldnames=fields);wr.writeheader();wr.writerows(rows)
(OUT/'summary.json').write_text(json.dumps(summary,indent=2))
(OUT/'provenance.json').write_text(json.dumps({'sources':sources,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'max_bottom_residual_m':max(r['bottom_transform_residual_m'] for r in rows),'rows':len(rows)},indent=2))
print(json.dumps(summary,indent=2));print('MAX transform residual',max(r['bottom_transform_residual_m'] for r in rows))
