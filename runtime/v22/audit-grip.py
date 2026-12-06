"""Offline hand clearances and non-neighbour segment/triangle intersection audit."""
import numpy as np, json, struct
from scipy.spatial import cKDTree
from pathlib import Path
d=Path(__file__).resolve().parents[1]/'v18';m=json.loads((d/'manifest.json').read_text());p=next(p for p in m['parts'] if p['name']=='skin');b=(d/'body-rear-v14.bin').read_bytes();scale=m['scale'];n=p['vertices'];v=np.frombuffer(b,'<i2',n*3,p['cp']).reshape(-1,3)/scale;u=np.frombuffer(b,'<i2',n*3,p['p']).reshape(-1,3)/scale;f=np.frombuffer(b,'<u2',p['triangles']*3,p['i']).reshape(-1,3).astype(int);a=v.copy()
data=(Path(__file__).resolve().parent/'power-grip-v22.bin').read_bytes();dy,dz=struct.unpack_from('<ff',data,8)
for off in range(16,len(data),11):
 i,*k=struct.unpack_from('<H3h3b',data,off);a[i]=np.array(k[:3])/scale
changed=np.any(a!=v,axis=1);print('changed',changed.sum());f=f[np.any(changed[f],axis=1)]
def area(p,f):t=p[f];return np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
r=area(a,f)/np.maximum(area(u,f),1e-15);k=area(u,f)>1e-8
print('relative neutral area quantiles',np.quantile(r[k],[0,.001,.01,.05,.5,1]),'below .2',((r<.2)&k).sum(),'degenerate',sum(area(a,f)<1e-10))
assert not np.any(area(a,f)<1e-10)
for i in [0,1]:
 g=np.array(m['grips'][i])+[0,dy,dz];pts=a-g
 k=changed&(pts[:,0]>-.1)&(pts[:,0]<.1);print('side',i,'x bounds',pts[k,0].min(),pts[k,0].max())
 assert np.max(np.abs(pts[k,0]))<.062
 T=pts[f[(np.abs(pts[f,0])<.062).all(1)]][:,:,1:]
 # min distance of origin from 2D shaft triangle = min distance to each
 # edge, or zero if projected origin lies inside the triangle.
 P=T;Q=np.roll(T,-1,axis=1);E=Q-P
 t=np.clip(-(P*E).sum(2)/np.maximum(1e-20,(E*E).sum(2)),0,1)
 dist=np.linalg.norm(P+t[:,:,None]*E,axis=2).min(1)
 cross=E[:,:,0]*(-P[:,:,1])-E[:,:,1]*(-P[:,:,0])
 inside=(cross>0).all(1)|(cross<0).all(1);dist[inside]=0
 print('min triangle shaft clearance mm',dist.min()*1000,'under 12mm',sum(dist<.012))
 assert dist.min()>.012,'shaft intersects skin'
# Approximate non-neighbour triangle intersection, comparing old and corrected
# surface. Exclude shared vertices; more reliable than a vertex cloud check.
def intersections(points,faces):
 t=points[faces];c=t.mean(1);rad=np.linalg.norm(t-c[:,None,:],axis=2).max(1)
 p=cKDTree(c).query_pairs(rad.max()*2,output_type='ndarray')
 p=p[np.linalg.norm(c[p[:,0]]-c[p[:,1]],axis=1)<rad[p[:,0]]+rad[p[:,1]]]
 p=p[~(faces[p[:,0],:,None]==faces[p[:,1],None,:]).any((1,2))]
 a0=t[p[:,0]];b0=t[p[:,1]]
 # AABB overlap
 keep=((a0.max(1)>=b0.min(1))&(b0.max(1)>=a0.min(1))).all(1);p=p[keep];a0=a0[keep];b0=b0[keep]
 def ray(A,B):
  d=A[:,1]-A[:,0];e1=B[:,1]-B[:,0];e2=B[:,2]-B[:,0];h=np.cross(d,e2);det=(e1*h).sum(1);mask=np.abs(det)>1e-14
  inv=np.divide(1,det,out=np.zeros_like(det),where=mask);s=A[:,0]-B[:,0];u=(s*h).sum(1)*inv;q=np.cross(s,e1);v=(d*q).sum(1)*inv;t=(e2*q).sum(1)*inv
  return mask&(u>1e-5)&(v>1e-5)&(u+v<1-1e-5)&(t>1e-5)&(t<1-1e-5)
 hit=np.zeros(len(p),dtype=bool)
 for j in range(3):hit|=ray(np.roll(a0,j,1),b0)|ray(np.roll(b0,j,1),a0)
 return p[hit]
counts=[]
for name,q in [('old',v),('new',a)]:
 k=(q[f,0]>0).all(1);ff=f[k]
 z=intersections(q,ff);print(name,'intersections',len(z),'faces',len(ff))

 counts.append(len(z))
assert counts[1]<counts[0], 'new self-intersections must decrease'
