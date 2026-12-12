import sys, json
sys.path.insert(0,'tools')
from pathlib import Path
from envelope import trunk_joints as tj
orig=tj._frame
for d in [0.0, 21.0]:
    tj._frame=lambda inp,reg,d=d: (lambda f: {**f,'dx':f['dx']-d})(orig(inp,reg))
    r=tj.run(Path('.'), n=60)
    p=r['placed']; print('shift',d, {k:(v if not hasattr(v,'__len__') else [round(float(x),1) for x in v]) for k,v in p.items() if k in ('cjc','tjc','ljc')})
    ss=r.get('sculpt_stance',{}); print('  angles', r['angles_deg']); print('  gates', {k:v.get('pass', v) if isinstance(v,dict) else v for k,v in r['gates'].items()})
    print('  stance', json.dumps(ss)[:600])
