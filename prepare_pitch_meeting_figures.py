from pathlib import Path
import json,csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
R=Path(__file__).resolve().parent;O=R/'results/pitch_meeting_20261129';N=O/'rerun'
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font.get_name();plt.rcParams['axes.unicode_minus']=False
rr=list(csv.DictReader((N/'per_frame.csv').open()));kk=json.loads((O/'kitti_summary.json').read_text())
cols=['#1a6b9a','#27a6b7','#333333','#e19a24','#c93f49'];cases=['m10','m05','p00','p05','p10'];ang=[-10,-5,0,5,10]
fig,ax=plt.subplots(figsize=(9,5))
for c,a,col in zip(cases,ang,cols):
 rs=sorted([r for r in rr if r['case']==c and r['common_position']=='True'],key=lambda r:float(r['gt_depth_m']))
 ax.plot([float(r['gt_depth_m']) for r in rs],[float(r['signed_error_m']) for r in rs],'.-',label=f'{a:+}°',c=col)
ax.axhline(0,c='gray',lw=1);ax.set(xlabel='真實前向距離（公尺）',ylabel='預測距離 − 真實距離（公尺）',title='CARLA 新一輪實驗：不同俯仰角的距離與偏差');ax.grid(alpha=.2);ax.legend(title='相機角度');fig.tight_layout();fig.savefig(O/'distance_bias_zh.png',dpi=180);plt.close(fig)
# Identical metric for cross-domain magnitude comparison: camera optical Z.
comp=[]
for lo,hi in [(5,10),(10,20),(20,30),(30,40),(5,40)]:
 for c,a in zip(cases,ang):
  rs=[r for r in rr if r['case']==c and r['matched']=='True' and lo<=float(r['gt_camera_z_m'])<hi]
  e=np.array([float(r['camera_z_error_m']) for r in rs]);comp.append(dict(dataset='CARLA',pitch=a,distance_bin=f'{lo}-{hi}',n=len(e),bias=float(e.mean()) if len(e) else None,mae=float(abs(e).mean()) if len(e) else None,rmse=float(np.sqrt((e*e).mean())) if len(e) else None))
 k=kk['bins'][f'{lo}-{hi}'];comp.append(dict(dataset='KITTI',pitch='unknown',distance_bin=f'{lo}-{hi}',n=k['n'],bias=k['bias_m'],mae=k['mae_m'],rmse=k['rmse_m']))
with (O/'comparison.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(comp[0]));w.writeheader();w.writerows(comp)
fig,ax=plt.subplots(figsize=(9,4.4));bins=['5-10','10-20','20-30','30-40']
for dataset,a,label,col in [('CARLA',0,'CARLA 0°','#333333'),('CARLA',10,'CARLA +10°','#c93f49'),('KITTI','unknown','真實 KITTI 歷史預測','#1a6b9a')]:
 vals=[next(x for x in comp if x['dataset']==dataset and x['pitch']==a and x['distance_bin']==b)['mae'] for b in bins];ax.plot(bins,vals,'o-',label=label,color=col)
ax.set(xlabel='真實相機 Z 距離區間（公尺）',ylabel='平均絕對誤差 MAE（公尺）',title='同指標的誤差量級比較：推論設定尚未完全對齊');ax.grid(alpha=.2);ax.legend();fig.tight_layout();fig.savefig(O/'kitti_comparison_zh.png',dpi=180);plt.close(fig)
fig,ax=plt.subplots(figsize=(9,2.5));ax.axis('off')
for x,title,body in [(0.02,'1 估計相機與路面的角度','車道線或道路邊線\n輸出角度、信心值、時間戳'),(.36,'2 使用角度修正幾何','地面法向量與相機高度\n或影像旋轉到水平後重跑'),(.70,'3 檢查剩餘偏差','以未參與建模的資料測試\n再決定是否需要殘差補償')]:
 ax.add_patch(plt.Rectangle((x,.20),.28,.67,fc='#edf4fa',ec='#316082',lw=1.5));ax.text(x+.14,.70,title,ha='center',fontsize=12,fontweight='bold');ax.text(x+.14,.46,body,ha='center',va='center',fontsize=11)
for x in [.31,.65]:ax.annotate('',xy=(x+.035,.52),xytext=(x,.52),arrowprops=dict(arrowstyle='->',lw=1.5))
fig.tight_layout();fig.savefig(O/'integration_zh.png',dpi=180);plt.close(fig)
print('figure generation and comparison complete')
