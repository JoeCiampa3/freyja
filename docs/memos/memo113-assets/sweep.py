import sys, json, shutil, copy, os, tempfile
from pathlib import Path
sys.path.insert(0,'tools'); sys.path.insert(0,'analysis')
import torso_skeleton_fit as tf
# Run from the repo root: python docs/memos/memo113-assets/sweep.py name:dhjc:dljc ...  (BP3D_STL_DIR, NIH_PELVIS_STL set; memo 112c sources)
R=Path('.').resolve(); S=Path(os.environ['BP3D_STL_DIR']); P=Path(os.environ['NIH_PELVIS_STL']); TMP=Path(tempfile.mkdtemp())
files=[tf.MESH,tf.PARAMS,tf.THORAX,tf.PELVIS,tf.ABDOMEN,tf.AUDIT,'tools/skeleton/fit.py','tools/skeleton/geometry.py','tools/skeleton/torso.py','tools/skeleton/register.py','analysis/torso_skeleton_fit.py']
base=json.loads((R/tf.PARAMS).read_text())
out={}
for spec in sys.argv[1:]:
    n,a,b=spec.split(':'); a=float(a); b=float(b)
    root=TMP/n
    for f in files:
        (root/f).parent.mkdir(parents=True,exist_ok=True); shutil.copy(R/f, root/f)
    d=copy.deepcopy(base)
    for p in d['parameters']:
        if p['name']=='hjc_x': p['value']+=a
        if p['name']=='ljc_x': p['value']+=b
    (root/tf.PARAMS).write_text(json.dumps(d))
    r=tf.run(root,S,P)
    out[n]={'dhjc':a,'dljc':b,'depth':{k:v['skin_depth_mm'] for k,v in r['landmarks'].items() if 'skin_depth_mm' in v},
            'tilt':r['pelvis_map']['tilt_deg'],'app':r['against_model']['anterior_pelvic_plane_tilt_deg'],
            'out_pelvis_ml':r['bone']['pelvis']['outside_skin_ml'],'out_lumbar_ml':r['bone']['lumbar']['outside_skin_ml'],
            }
    print(n, out[n]['depth'], flush=True)
Path(os.environ.get('SWEEP_OUT','sweep.json')).write_text(json.dumps(out,indent=1))
