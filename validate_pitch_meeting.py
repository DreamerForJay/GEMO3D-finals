from pathlib import Path
import csv,json,hashlib
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parent;O=R/'results/pitch_meeting_20261129';D=Path('/home/e114/KITTI_ROOT/pitch_oncoming_20261129_v1');P=Path('/home/e114/eval_kitti/build/results/pitch_oncoming_20261129_v1')
checks={};n=0
for case,angle in [('m10',-10),('m05',-5),('p00',0),('p05',5),('p10',10)]:
 base=D/case/'KITTIDataset_Carla';ids=(base/'ImageSets/val.txt').read_text().split();assert 60<=len(ids)<=64
 for i in ids:
  for f in [base/'training/meta'/f'{i}.json',base/'training/image_2'/f'{i}.png',base/'training/label_2'/f'{i}.txt',base/'training/calib'/f'{i}.txt',P/case/'pred/data'/f'{i}.txt']:assert f.is_file()
  meta=json.loads((base/'training/meta'/f'{i}.json').read_text());assert meta['camera']['mount_rpy'][1]==angle
  im=np.array(Image.open(base/'training/image_2'/f'{i}.png'));assert im.shape==(375,1242,3) and im.std()>5
 manifest=(P/case/'experiment_manifest.txt').read_text();assert f'true_pitch_deg={angle}\n' in manifest
 assert (P/case/'pairs.csv').exists();checks[case]=len(ids);n+=len(ids)
rows=list(csv.DictReader((O/'rerun/per_frame.csv').open()));assert n==len(rows)
for r in rows:
 if r['matched']=='True':
  assert abs(float(r['pred_depth_m'])-float(r['gt_depth_m'])-float(r['signed_error_m']))<1e-9
  assert abs(abs(float(r['signed_error_m']))-float(r['absolute_error_m']))<1e-9
  assert abs(float(r['pred_camera_z_m'])-float(r['gt_camera_z_m'])-float(r['camera_z_error_m']))<1e-9
# Source/model immutability during the experiment.
for p,h in json.loads((O/'inference_source_hashes.json').read_text()).items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p
k=list(csv.DictReader((O/'kitti_matches.csv').open()));seen=set()
for r in k:
 assert (r['image_id'],r['gt_index']) not in seen;seen.add((r['image_id'],r['gt_index']))
 assert abs(float(r['pred_z_m'])-float(r['gt_z_m'])-float(r['error_m']))<1e-9
check=dict(new_carla_frames=n,frames_by_angle=checks,all_rgb_images_nonblank=True,new_metric_identities=True,inference_source_hashes_unchanged=True,kitti_matched_rows=len(k),kitti_gt_one_to_one=True)
(O/'validation.json').write_text(json.dumps(check,indent=2));print(json.dumps(check,indent=2))
