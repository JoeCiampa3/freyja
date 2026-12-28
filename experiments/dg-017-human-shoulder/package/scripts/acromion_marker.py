"""dg-017, memo 167b: the recorded man's shoulder tip (model marker aa) against his joint centre, arm lowest and about 43 deg out. Usage: acromion_marker.py <rmr-solver clone>, OpenSim 4.6; needs the clone extract_recordings.py cites."""
import sys
import numpy as np, opensim as osim
from pathlib import Path
root=Path(sys.argv[1]); osim.Logger.setLevelString("Off")
m=osim.Model(str(root/"OpenSim Models/for RMR solver/TSM_subject_noWeight.osim")); s=m.initSystem(); T=m.getBodySet().get('thorax'); C=m.getCoordinateSet()
def loc(n):
    k=m.getMarkerSet().get(n); v=k.findLocationInFrame(s,T); return 1000*np.array([v.get(0),v.get(2),v.get(1)])
for f in sorted((root/"Results/IK solutions").glob("*.mot")):
    L=f.read_text().splitlines(); h=next(i for i,x in enumerate(L) if x.startswith('time')); cols=L[h].split('\t'); A=np.array([[float(v) for v in x.split('\t')] for x in L[h+1:] if x.strip()])
    out=[]
    R=[]
    for r in A[::10]:
        for c,v in zip(cols[1:],r[1:]):
            q=C.get(c); q.setValue(s, v if q.getMotionType()==2 else np.radians(v),False)
        m.realizePosition(s); g=loc('HumHead_Center'); e=loc('EpL')*.5+loc('EpM')*.5; R.append(np.r_[np.degrees(np.arccos(-(e-g)[2]/np.linalg.norm(e-g))),g,loc('aa'),loc('ac'),loc('ij'),np.linalg.norm(e-g)])
    R=np.array(R); lo=R[:,0].argmin(); d=lambda i:f"raise {R[i,0]:.0f} gh lat {R[i,2]:.1f} up {R[i,3]:.1f} | aa lat {R[i,5]:.1f} up {R[i,6]:.1f} | ac lat {R[i,8]:.1f}"
    up=abs(R[:R[:,0].argmax()+1,0]-43).argmin(); print(f.stem[:14],'|',d(lo),'||',d(up),'| humerus',R[0,-1].round(0))
