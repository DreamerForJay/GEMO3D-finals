# 診斷：預測以影像水平位置配最近 GT Car，比較深度。僅診斷，不篩除任何預測。
import os,numpy as np,sys
R=sys.argv[1]; K=os.path.expanduser('~/KITTI_ROOT')
ids=[l.strip() for l in open(K+'/ImageSets/val.txt') if l.strip()]
r=[];n=0;ngt=0
for i in ids:
    gt=[l.split() for l in open(f'{K}/training/label_2/{i}.txt') if l.startswith('Car')]
    pr=[l.split() for l in open(f'{R}/pred/data/{i}.txt')] if os.path.exists(f'{R}/pred/data/{i}.txt') else []
    n+=len(pr);ngt+=len(gt)
    for p in pr:
        pu=(float(p[4])+float(p[6]))/2
        b=min(((abs((float(g[4])+float(g[6]))/2-pu),g) for g in gt),default=None,key=lambda t:t[0])
        if b and b[0]<20: r.append((float(b[1][13]),float(p[13]),float(b[1][11]),float(p[11])))
r=np.array(r);print(len(ids),'preds',n,'GT cars',ngt,'matched',len(r))
print('median z ratio',np.median(r[:,1]/r[:,0]),'median|dz|',np.median(abs(r[:,1]-r[:,0])),'median|dx|',np.median(abs(r[:,3]-r[:,2])),'corr z',np.corrcoef(r[:,0],r[:,1])[0,1])
