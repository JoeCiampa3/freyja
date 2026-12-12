import numpy as np, csv
V=[];F=[]
for l in open('cad/workbench/mesh/freyja-body-v3-workbench.obj'):
    if l.startswith('v '): V.append([float(t) for t in l.split()[1:4]])
    elif l.startswith('f '): F.append([int(t.split('/')[0])-1 for t in l.split()[1:]])
V=np.array(V); 
tris=[]
for f in F:
    for i in range(1,len(f)-1): tris.append([f[0],f[i],f[i+1]])
T=np.array(tris)
ymin,ymax=V[:,1].min(),V[:,1].max(); print('mesh y range',ymin,ymax,'stature',ymax-ymin)
def section(h):
    a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]
    pts=[]
    for p,q in ((a,b),(b,c),(c,a)):
        s=(h-p[:,1])/(q[:,1]-p[:,1]+1e-12); m=(s>=0)&(s<=1)
        pts.append(p[m]+(q[m]-p[m])*s[m,None])
    return np.vstack(pts)
def mid_xs(h, zhalf=5):
    P=section(h); m=np.abs(P[:,2])<zhalf
    return P[m,0].max(), P[m,0].min(), P[:,0].max(), P[:,0].min(), P[:,2].max()-P[:,2].min()
rows=list(csv.DictReader(open('data/ansur2/raw/ANSUR_II_FEMALE_Public.csv',encoding='latin-1')))
def col(n): return np.array([float(r[n]) for r in rows])
st=col('stature'); wt=col('weightkg')/10.0
S=ymax-ymin
X=np.c_[np.ones_like(st),st,wt]
def pred(n):
    y=col(n); b,*_=np.linalg.lstsq(X,y,rcond=None); res=y-X@b; sd=res.std(ddof=3)
    return b@[1,S,65.0], sd, b@[1,1700,65.0]
for name,hcol in (('waistdepth','waistheightomphalion'),('buttockdepth','buttockheight'),('chestdepth',None)):
    pass
for hc in ('waistheightomphalion','buttockheight','iliocristaleheight','trochanterionheight','crotchheight'):
    h,sd,_=pred(hc); print(hc,'pred at mesh stature %.1f sd %.1f'%(h,sd))
for dn,hc in (('waistdepth','waistheightomphalion'),('buttockdepth','buttockheight')):
    h,_,_=pred(hc); d,sd,d1700=pred(dn)
    fmid,bmid,fmax,bmin,w=mid_xs(ymin+h)
    # buttock: max over band +-30mm
    best=max((mid_xs(ymin+h+o)[2]-mid_xs(ymin+h+o)[3],o) for o in range(-40,41,5))
    print(f'{dn}: ANSUR(st,wt=65) {d:.1f} sd {sd:.1f}; sculpt at h {h:.0f}: midline {fmid-bmid:.1f} full-section {fmax-bmin:.1f}; max full depth +-40mm {best}')
print('ANSUR BMI women mean', np.mean(wt/(st/1000)**2), 'n',len(st))
for h in (874.2, 900, 940, 979, 1030, 1060, 1103.7):
    fmid,bmid,fmax,bmin,w=mid_xs(h); print('h',h,'mid front %.1f back %.1f | section x %.1f..%.1f width %.1f'%(fmid,bmid,fmax,bmin,w))
print('--- torso-only (|z|<Z) sections')
def tors(h,Z):
    P=section(h); P=P[np.abs(P[:,2])<Z]; return P[:,0].max(),P[:,0].min(),P[:,2].min(),P[:,2].max()
for h in range(820,1120,20):
    print(h, ['%.1f'%v for v in tors(h,175)], ['%.1f'%v for v in tors(h,120)])
print('--- hip breadth')
d,sd,_=pred('hipbreadth'); print('ANSUR hipbreadth %.1f sd %.1f'%(d,sd))
for h in range(840,960,20):
    P=section(h); P=P[np.abs(P[:,2])<230]; zs=np.sort(P[:,2]); print(h, '%.1f..%.1f'%(zs.min(),zs.max()), 'gaps', [ (round(a,1),round(b,1)) for a,b in zip(zs[:-1],zs[1:]) if b-a>8])
print('--- exact')
f,b,_,_=tors(1035.8,175); print('waist depth at omphalion ht', f-b, f, b)
best=max(((lambda t:(t[0]-t[1],h))(tors(h,175))) for h in np.arange(850,960,2)); print('max buttock-level depth',best)
P=section(874.229); P=P[(P[:,2]>0)&(P[:,2]<175)]; print('right-half hip section x range',P[:,0].min(),P[:,0].max())
