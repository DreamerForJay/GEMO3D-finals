"""Export existing local model factors; not new fitting or pitch compensation."""
from pathlib import Path
import sys,pickle,json,csv,hashlib
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,'/home/e114/Desktop/mono3d/GEMO3D')
from submodule.config import _numpy_pickle_compat_shim
_numpy_pickle_compat_shim()
OUT=Path(__file__).resolve().parent/'results/rank1_components_20261129';OUT.mkdir(exist_ok=True)
fig,axs=plt.subplots(1,3,figsize=(15,4.6));meta=[]
for prefix,label,color in [('com','Compact','#3366aa'),('sed','Sedan','#d78325'),('suv2','SUV','#21846d')]:
 p=Path('/home/e114/Desktop/mono3d/GEMO3D/comp')/(prefix+'_rank_ratio_linear_model.pkl');m=pickle.load(p.open('rb'))
 a=np.asarray(m['coeffs_a_theta'])[:,0];b=np.asarray(m['b_theta']);c=np.asarray(m['basis_curves_C'])[0];theta=np.asarray(m['angle_grid']);rho=np.asarray(m['rho_grid']);z=np.asarray(m['depth_grid'])
 err=float(np.max(np.abs(b[:,None]+a[:,None]*c[None,:]-m['R_reconstructed_grid'])));assert err<1e-8
 axs[0].plot(theta,a,label=label,color=color);axs[1].plot(theta,b,label=label,color=color);axs[2].plot(rho,c,label=label,color=color)
 for filename,cols,rows in [('angle_'+prefix+'.csv',['theta_deg','a','b'],zip(theta,a,b)),('depth_'+prefix+'.csv',['z_model_m','rho','C'],zip(z,rho,c))]:
  with (OUT/filename).open('w') as f:w=csv.writer(f);w.writerow(cols);w.writerows(rows)
 meta.append(dict(vehicle=label,path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),reconstruction_max_abs=err,energy=m['metrics']['explained_variance_grid'],model_depth_definition=m['model_depth_definition'],used_columns=m['used_columns']))
for ax,title,x,y in zip(axs,['(a) Angle amplitude','(b) Angle baseline','(c) Shared depth basis'],['Viewing angle theta (deg)','Viewing angle theta (deg)','Normalized model depth rho'],['a(theta)','b(theta)','C(rho)']):
 ax.set(title=title,xlabel=x,ylabel=y);ax.grid(alpha=.2);ax.legend()
fig.suptitle('Existing three-class Rank-1 models | recovered factors, NOT pitch-conditioned',fontsize=14)
fig.tight_layout();fig.savefig(OUT/'rank1_components.png',dpi=180);fig.savefig(OUT/'rank1_components.svg');plt.close(fig)
(OUT/'validation.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
print([(r['vehicle'],r['reconstruction_max_abs'],r['energy']) for r in meta])
