# Scratch check for memo 154, kept for the record: draws shoulder-joint.png. Run from the repo root.
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
W=np.array([[float(v) for v in l.split()[1:4]] for l in open('cad/workbench/mesh/freyja-body-v3-workbench.obj') if l.startswith('v ')]);F=[]
for l in open('cad/workbench/mesh/freyja-body-v3-workbench.obj'):
    if l.startswith('f '):
        i=[int(x.split('/')[0])-1 for x in l.split()[1:]]
        for k in range(1,len(i)-1):F.append((i[0],i[k],i[k+1]))
T=W[np.array(F)]
def cut(ax_i,v,keep):
    S=[]
    for t in T:
        d=t[:,ax_i]-v
        p=[t[a]+(t[b]-t[a])*d[a]/(d[a]-d[b]) for a,b in((0,1),(1,2),(2,0)) if d[a]*d[b]<0]
        if len(p)==2:S.append([[q[k] for k in keep] for q in p])
    return S
from matplotlib.collections import LineCollection as LC
fig,(a,b)=plt.subplots(1,2,figsize=(12,6.6),facecolor='white')
red,blue,gr='#c2410c','#1d4ed8','#6b7280'
a.add_collection(LC(cut(2,192.47,(0,1)),colors='#9ca3af',lw=1.2)); a.add_collection(LC(cut(2,0.01,(0,1)),colors='#374151',lw=1.8))
a.plot([27.3,49.2],[1105.8,1434.1],'-o',color=red,lw=2,ms=6); a.plot([27.1,33.0],[1102.4,1424.5],'--o',color=gr,lw=1.6,ms=5)
a.plot(57.9,1355.7,'o',color=red,ms=12);a.plot(15.5,1349.3,'o',color=blue,ms=12)
a.annotate('model shoulder',(57.9,1355.7),(150,1385),color=red,fontsize=11,arrowprops=dict(arrowstyle='-',color=red),va='center')
a.annotate('mesh shoulder',(15.5,1349.3),(-175,1330),color=blue,fontsize=11,arrowprops=dict(arrowstyle='-',color=blue),va='center')
a.annotate('model neck joint',(49.2,1434.1),(150,1455),color=red,fontsize=11,arrowprops=dict(arrowstyle='-',color=red),va='center')
a.annotate('where record 0040\nplaced the neck joint',(33,1424.5),(-190,1455),color=gr,fontsize=11,arrowprops=dict(arrowstyle='-',color=gr),va='center')
a.set_xlim(-200,260);a.set_ylim(1080,1530);a.set_aspect('equal');a.set_title('From the side, she faces right\n(dark: outline at the midline; light: outline through the shoulder)',fontsize=11)
S=cut(1,1352.,(2,0));b.add_collection(LC(S,colors='#374151',lw=1.8))
b.plot(192.5,57.9,'o',color=red,ms=12);b.plot(192.5,15.5,'o',color=blue,ms=12)
b.add_patch(plt.Circle((192.5,57.9),22,fill=False,color=red,ls='--'));b.add_patch(plt.Circle((192.5,15.5),22,fill=False,color=blue,ls='--'))
b.text(152,92,'model: 1.6 mm under\nthe front skin',color=red,fontsize=11,ha='left');b.text(100,8,'mesh: 34 mm deep,\nmid-shoulder',color=blue,fontsize=11,ha='center')
b.set_xlim(0,265);b.set_ylim(-100,150);b.set_aspect('equal');b.set_title('From above, right half at shoulder height, front is up\n(dashed: a 44 mm ball, about a humeral head)',fontsize=11)
for x in(a,b):
    x.set_xlabel('mm',fontsize=9);x.tick_params(labelsize=8)
    for s in('top','right'):x.spines[s].set_visible(False)
fig.suptitle('The model puts her shoulder joint at the front skin; the mesh has it mid-shoulder',fontsize=14,y=.99);fig.tight_layout();fig.savefig('docs/memos/memo154-assets/shoulder-joint.png',dpi=130)
