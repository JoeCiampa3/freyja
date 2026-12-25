# Scratch check for memo 154, kept for the record: the joint positions and skin depths. Run from the repo root.
import sys,json,numpy as np
sys.path[:0]=['tools','sim/scripts']
from envelope import field
P={p['name']:p['value'] for p in json.load(open('cad/workbench/params.json'))['parameters']}
tj=json.load(open('data/envelope/trunk_joints.json')); hx=P['hjc_x'];hy=P['hjc_y']
W=np.array([[float(v) for v in l.split()[1:4]] for l in open('cad/workbench/mesh/freyja-body-v3-workbench.obj') if l.startswith('v ')])
F=[]
for l in open('cad/workbench/mesh/freyja-body-v3-workbench.obj'):
    if l.startswith('f '):
        i=[int(x.split('/')[0])-1 for x in l.split()[1:]]
        for k in range(1,len(i)-1):F.append((i[0],i[k],i[k+1]))
F=np.array(F);F=F[(F<len(W)).all(1)];T=W[F]
def dist(p):
    a,b,c=T[:,0],T[:,1],T[:,2]; # dense barycentric sampling + refinement by exact projection
    ab=b-a;ac=c-a;n=np.cross(ab,ac);A=(n**2).sum(1);ok=A>1e-9
    ap=p-a; g=(np.cross(ab,ap)*n).sum(1)/np.where(ok,A,1); be=(np.cross(ap,ac)*n).sum(1)/np.where(ok,A,1); al=1-g-be
    d=np.where(ok&(al>=0)&(be>=0)&(g>=0),abs((ap*n).sum(1))/np.sqrt(np.where(ok,A,1)),1e9)
    for u,v in((a,b),(b,c),(c,a)):
        e=v-u;t=np.clip(((p-u)*e).sum(1)/np.maximum((e**2).sum(1),1e-12),0,1);d=np.minimum(d,np.linalg.norm(p-u-t[:,None]*e,axis=1))
    return d.min()
def cross_x(y,z):
    # x hits of the line
    a=T[:,:,1]-y;b=T[:,:,2]-z
    d=lambda i,j:a[:,i]*b[:,j]-a[:,j]*b[:,i]
    w0,w1,w2=d(1,2),d(2,0),d(0,1);s=w0+w1+w2;m=((w0>=0)&(w1>=0)&(w2>=0)|(w0<=0)&(w1<=0)&(w2<=0))&(abs(s)>1e-9)
    return np.sort((w0*T[:,0,0]+w1*T[:,1,0]+w2*T[:,2,0])[m]/s[m])
th=np.radians(3.819);tl=np.radians(tj['angles_deg']['thorax_deg'])
cjcM=np.array([P['cjc_x'],P['cjc_y']]); cjcL=np.array([hx+tj['placed']['cjc'][0],hy+tj['placed']['cjc'][1]])
tjc=np.array([P['tjc_x'],P['tjc_y']]); tjcP=np.array([hx+tj['placed']['tjc'][0],hy+tj['placed']['tjc'][1]])
o=np.array([P['sh_off_x'],P['sh_off_y']])
def place(c,ang):
    s,k=np.sin(ang),np.cos(ang);return c+np.array([o[0]*k+o[1]*s,-o[0]*s+o[1]*k])
ax=lambda a,b:np.arctan2(b[0]-a[0],b[1]-a[1])
z=P['sjc_z']
sup=np.array([hx+tj['landmarks']['sup'][0],hy+tj['landmarks']['sup'][1]]);c7=np.array([hx+tj['landmarks']['c7'][0],hy+tj['landmarks']['c7'][1]])
print('C7',c7,'SUP',sup,'cjc model',cjcM,'landmark',cjcL,'tjc',tjc,tjcP,'axis model',np.degrees(ax(tjc,cjcM)),'placed',np.degrees(ax(tjcP,cjcL)))
C={'sculpt':np.array([P['sjc_x'],P['sjc_y'],z]),
 'model via stance CJC':np.r_[place(cjcM,ax(tjc,cjcM)),z],
 'dumas via landmark CJC, 3.8':np.r_[place(cjcL,tl),z],
 'dumas via landmark CJC, 1.05':np.r_[place(cjcL,ax(tjcP,cjcL)),z],
 'MakeHuman rig':np.array([20.3,1356.5,158.9]),'BP3D wide':np.array([8.3,1378.4,165.3]),'BP3D narrow':np.array([8.0,1378.4,134.4])}
for k,v in C.items():print(k,v.round(1),'skin depth',round(dist(v),1),'front/back x at own y,z',cross_x(v[1],v[2]).round(1), 'behind SUP',round(sup[0]-v[0],1),'frac C7->SUP',round((v[0]-c7[0])/(sup[0]-c7[0]),2))
for x in range(-20,70,5):print(x,round(dist(np.array([x,P['sjc_y'],z])),1),end='; ')
print()
