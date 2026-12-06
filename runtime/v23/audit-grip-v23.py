"""Compare the V22 and seam-aware V23 grip using identical hand faces."""
import numpy as np,json,struct
from scipy.spatial import cKDTree
from pathlib import Path
d=Path(__file__).resolve().parents[1]/'v18'
m=json.loads((d/'manifest.json').read_text());raw=(d/'body-rear-v14.bin').read_bytes();scale=m['scale']
parts=[(i,p) for i,p in enumerate(m['parts']) if p['name'] in ('skin','forearm','brachioradialis-right','brachioradialis-left')]
vs=[];us=[];ns=[];faces=[];offset={};off=0
for pi,p in parts:
 n=p['vertices'];offset[pi]=off
 vs.append(np.frombuffer(raw,'<i2',n*3,p['cp']).reshape(-1,3))
 us.append(np.frombuffer(raw,'<i2',n*3,p['p']).reshape(-1,3))
 ns.append(np.frombuffer(raw,'i1',n*3,p['cn']).reshape(-1,3))
 faces.append(np.frombuffer(raw,'<u2',p['triangles']*3,p['i']).reshape(-1,3).astype(int)+off)
 off+=n
v=np.concatenate(vs);u=np.concatenate(us);normal=np.concatenate(ns)
f=np.concatenate(faces);keys,first,weld,counts=np.unique(np.c_[v,u],axis=0,return_index=True,return_inverse=True,return_counts=True)
a=v.copy();prior=v.copy();newNormal=normal.copy();priorNormal=normal.copy();skin=next(i for i,p in parts if p['name']=='skin')
data=(Path(__file__).resolve().parents[1]/'v22'/'power-grip-v22.bin').read_bytes()
for at in range(16,len(data),11):
 i,*k=struct.unpack_from('<H3h3b',data,at);prior[offset[skin]+i]=k[:3];priorNormal[offset[skin]+i]=k[3:]
data=(Path(__file__).resolve().parent/'power-grip-v23.bin').read_bytes();dy,dz=struct.unpack_from('<ff',data,8)
for at in range(16,len(data),12):
 pi,i,*k=struct.unpack_from('<BH3h3b',data,at);a[offset[pi]+i]=k[:3];newNormal[offset[pi]+i]=k[3:]
changed=np.any(a!=v,axis=1);affected=np.any((a!=v)|(prior!=v),axis=1)
print('changed vertices',changed.sum())
shared=(counts[weld]>1)&affected
print('shared affected records',shared.sum(),'V22 open seam records',np.any(prior[shared]!=prior[first[weld[shared]]],axis=1).sum())
assert np.all(a[shared]==a[first[weld[shared]]])
# Normals are also identical on modified seams.
assert np.all(newNormal[shared]==newNormal[first[weld[shared]]])
v=v/scale;u=u/scale;a=a/scale;prior=prior/scale
f=f[np.any(affected[f],axis=1)]
def area(p,f):
 t=p[f];return np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
print('minimum affected triangle area magnitude',area(a,f).min())
assert not np.any(area(a,f)<1e-10)
for side in range(2):
 g=np.array(m['grips'][side])+[0,dy,dz];pts=a-g
 k=changed&(np.abs(pts[:,0])<.1)
 assert np.max(np.abs(pts[k,0]))<.062
 T=pts[f[(np.abs(pts[f,0])<.062).all(1)]][:,:,1:]
 P=T;Q=np.roll(T,-1,axis=1);E=Q-P
 t=np.clip(-(P*E).sum(2)/np.maximum(1e-20,(E*E).sum(2)),0,1)
 dist=np.linalg.norm(P+t[:,:,None]*E,axis=2).min(1)
 cross=E[:,:,0]*(-P[:,:,1])-E[:,:,1]*(-P[:,:,0])
 inside=(cross>0).all(1)|(cross<0).all(1);dist[inside]=0
 print('side',side,'minimum shaft triangle radius mm',dist.min()*1000)
 assert dist.min()>.012
def intersections(points,faces,keys):
 t=points[faces];c=t.mean(1);rad=np.linalg.norm(t-c[:,None,:],axis=2).max(1)
 p=cKDTree(c).query_pairs(rad.max()*2,output_type='ndarray')
 p=p[np.linalg.norm(c[p[:,0]]-c[p[:,1]],axis=1)<rad[p[:,0]]+rad[p[:,1]]]
 p=p[~(keys[faces[p[:,0],:,None]]==keys[faces[p[:,1],None,:]]).any((1,2))]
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

for side in [-1,1]:
 ff=f[(v[f,0]*side>0).all(1)]
 counts=[]
 for name,q in [('V21',v),('V22',prior),('V23',a)]:
  z=intersections(q,ff,weld);counts.append(len(z))
  print('side',side,name,'intersections',len(z),'faces',len(ff))
 assert counts[2]<counts[1], 'V23 must improve V22 self-contact'
