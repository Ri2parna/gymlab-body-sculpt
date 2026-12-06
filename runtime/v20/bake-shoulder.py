"""V20: recover shoulder influence from V18's paired poses, without modifying assets.
Run from anywhere: python runtime/v20/bake-shoulder.py
Original build-sculpt.py applied a signed 15-degree lowering about the source shoulder.
XY pivot recovered from upper-arm rigid correspondences, Z estimated from deltoid
cross-section (not needed by a Z-axis abduction); influence is regularized on the
welded mesh. The authored shoulder-girdle glide is illustrative, not a measured joint.
"""
from pathlib import Path
import numpy as np, json, hashlib, struct
from scipy.sparse import coo_matrix
D=Path(__file__).resolve().parents[1]/'v18'
m=json.loads((D/'manifest.json').read_text()); raw=(D/'body-rear-v14.bin').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='594a1c72aa2c1979c68b91c7bc9ae6bfe13b1d60c036e39fb7107012a377edee'
P=[];Q=[];W=[];F=[];at=0
for p in m['parts']:
 n=p['vertices'];P.append(np.frombuffer(raw,'<i2',n*3,p['p']).reshape(-1,3));Q.append(np.frombuffer(raw,'<i2',n*3,p['cp']).reshape(-1,3));W.append(np.frombuffer(raw,'u1',n,p['w']) if 'w' in p else np.zeros(n));F.append(np.frombuffer(raw,'<u2',p['triangles']*3,p['i']).reshape(-1,3).astype(int)+at);at+=n
P,Q,W,F=np.vstack(P),np.vstack(Q),np.concatenate(W),np.vstack(F)
_,first,inv=np.unique(P,axis=0,return_index=True,return_inverse=True)
p=P[first]/m['scale'];q=Q[first]/m['scale'];ew=W[first];f=inv[F];assert np.array_equal(Q,Q[first][inv])
x,y,z=q.T;ax=np.abs(x);n=len(q)
side=np.where(x<0,-1,1);p[:,0]=abs(p[:,0])
r=np.deg2rad(-15);R=np.array([[np.cos(r),-np.sin(r)],[np.sin(r),np.cos(r)]])
samples=(p[:,0]>.24)&(y>1.2)&(y<1.3)&(ew<1)
xy=np.median((np.c_[ax,y][samples]-p[samples,:2]@R.T)@np.linalg.inv(np.eye(2)-R).T,axis=0)
# Shoulder depth is the midpoint of the outer deltoid cross-section.
ss=(ax>.218)&(abs(y-xy[1])<.012)
depth=float(np.mean(np.percentile(z[ss],[5,95])))
print('recovered XY',xy,'estimated Z',depth,'samples',samples.sum())
d=(p[:,:2]-xy)@(R-np.eye(2)).T
fit=np.sum((np.c_[ax,y]-p[:,:2])*d,axis=1)/np.maximum(1e-12,np.sum(d*d,axis=1))
def smooth(lo,hi,v):
 t=np.clip((v-lo)/(hi-lo),0,1);return t*t*(3-2*t)
# Original deformation is exactly zero on most of the torso and exactly
# rigid on distal arms. Weld first to prevent material-part seam cracks.
weight=np.clip(fit,0,1)
edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0);edges=edges[edges[:,0]!=edges[:,1]];a,b=edges.T
A=coo_matrix((np.ones(len(a)*2),(np.r_[a,b],np.r_[b,a])),shape=(n,n)).tocsr()
deg=np.maximum(1,np.asarray(A.sum(1)).ravel())
# Forearm and hand do not follow the 15° inversion alone due to supination.
# Existing elbow weights and known distal silhouette pin the entire arm.
rigid=(ew>80)|((ew>0)&(y<1.235))|((p[:,0]>.26)&(y<1.235)&(y>.70))
gate=smooth(.065,.13,ax)*smooth(1.17,1.27,y)*(1-smooth(1.49,1.56,y))
fixed=(~rigid)&((ax<.075)|(y>1.55)|(y<1.19))
# Mesh-geodesic distance to anchor sets incorporates the whole armpit fold,
# which cannot be reliably described with a world-space x threshold.
from scipy.sparse.csgraph import dijkstra
length=np.linalg.norm(q[a]-q[b],axis=1)
G=coo_matrix((np.r_[length,length],(np.r_[a,b],np.r_[b,a])),shape=(n,n)).tocsr()
da=dijkstra(G,indices=np.flatnonzero(rigid),min_only=True)
dt=dijkstra(G,indices=np.flatnonzero(fixed),min_only=True)
mix=np.divide(dt,da+dt,out=np.zeros(n),where=np.isfinite(da+dt)&((da+dt)>0))
weight=.22*mix+.78*np.clip(fit,0,1)*gate
weight[rigid]=1;weight[fixed]=0
# Relax the transition broadly, preserving hard anchors away from the fold.
for _ in range(36):
 weight=.15*weight+.85*(A@weight)/deg
 weight[rigid]=1;weight[fixed]=0
# At the original compact axillary fold, geodesic neighbours alone do not
# prevent adjacent skin banks from shearing through each other. Regularize
# the field in spatial coordinates locally, while keeping distal bones rigid.
from scipy.spatial import cKDTree
region=np.flatnonzero((y>1.21)&(y<1.56)&(ax>.065)&(~rigid)&(~fixed))
dist,knn=cKDTree(q).query(q[region],k=64)
k=np.exp(-.5*(dist/.019)**2);k/=k.sum(1,keepdims=True)
blend=np.maximum(smooth(1.25,1.36,y[region]),smooth(.19,.23,p[region,0]))
for _ in range(3):
 weight[region]=(1-blend)*weight[region]+blend*(weight[knn]*k).sum(1)
# Avoid sharpening the transition at the original narrow fold.
weight=smooth(0,1,weight)
weight[rigid]=1;weight[fixed]=0
# Girdle translation is a separate continuously distributed field.
# The local shrug/glide follows the shoulder; a small upper-back blend carries it
# medially, staying zero at the spine and neck.
girdle=np.maximum(weight, .42*smooth(.065,.205,ax)*smooth(1.30,1.40,y)*(1-smooth(1.46,1.54,y)))
girdle=np.maximum(weight,girdle)
girdle[fixed & (gate==0)]=0
girdle[rigid]=1
w=np.rint(weight*65535).astype(np.uint16);g=np.rint(girdle*65535).astype(np.uint16)
# Offline area / distortion audit for the rest pose (elbow composition in JS tests).
def move(degrees):
 theta=side*np.deg2rad(degrees)*w/65535;c=np.cos(theta);s=np.sin(theta)
 dx=x-side*xy[0];dy=y-xy[1]
 t=q.copy();t[:,0]=side*xy[0]+c*dx-s*dy+side*.005*(degrees/60)**2*g/65535;t[:,1]=xy[1]+s*dx+c*dy+.012*(degrees/60)**2*g/65535
 return t
def vec(t):
 a,b,c=t[f].transpose(1,0,2);return np.cross(b-a,c-a)
ref=np.linalg.norm(vec(q),axis=1);mask=(ref>1e-8)&np.any(w[f]>0,axis=1)
# Compare face orientation relative to its weighted rigid transform. This
# local quality screen cannot establish global collision freedom.
v0=vec(q)
for angle in range(1,61):
 vn=vec(move(angle));length=np.linalg.norm(vn,axis=1)
 ratio=length[mask]/ref[mask]
 a0=np.deg2rad(angle)*np.mean(w[f]/65535,axis=1)*np.sign(np.mean(x[f],axis=1))
 c=np.cos(a0);s=np.sin(a0);v=v0.copy()
 v[:,0]=c*v0[:,0]-s*v0[:,1];v[:,1]=s*v0[:,0]+c*v0[:,1]
 dot=np.sum(v*vn,axis=1)/np.maximum(1e-15,ref*length)
 assert ratio.min()>.5, (angle,'new near-collapse',ratio.min())
 assert np.all(dot[mask]>0), (angle,'face orientation reversal',dot[mask].min())
 if angle%15==0: print(angle,'area ratio min/p01/p99/max',np.percentile(ratio,[0,1,99,100]).round(3))
# Bake only local normal corrections, in a common welded vertex frame. Rigid
# portions rotate their existing V19 normals without a correction. Store
# additive differences to the rotated geometric normals, preserving the
# approved V19 shading at rest and avoiding runtime normal reconstruction.
def norm(t):
 a,b,c=t[f].transpose(1,0,2);cross=np.cross(b-a,c-a)
 v=np.zeros((n,3))
 for i in range(3):np.add.at(v,f[:,i],cross)
 return v/np.maximum(1e-15,np.linalg.norm(v,axis=1,keepdims=True))
base=norm(q)
keys=[]
for deg in (15,30,45,60):
 theta=side*np.deg2rad(deg)*w/65535;c=np.cos(theta);s=np.sin(theta)
 rot=base.copy();rot[:,0]=c*base[:,0]-s*base[:,1];rot[:,1]=s*base[:,0]+c*base[:,1]
 keys.append(norm(move(deg))-rot)
keys=np.stack(keys,axis=1)
# Corrections only where one-ring weights differ; baked on the compact base
# elbow pose, not used on the distal rigid elbow/forearm.
local=np.zeros(n,dtype=bool);vary=(w[a]!=w[b])|(g[a]!=g[b]);local[a[vary]]=True;local[b[vary]]=True
# Include nodes immediately next to transition even if their own weight is zero.
keys[~local]=0
# Neighbouring skinny triangles can exaggerate normals; cap the correction and
# smooth just its high-frequency component, while maintaining the fixed seam.
for i in range(4):
 k=keys[:,i,:]
 k=.78*k+.22*(A@k)/np.maximum(1,np.asarray(A.sum(1))).reshape(-1,1)
 k[~local]=0
 keys[:,i,:]=k
kn=np.rint(np.clip(keys,-1.98,1.98)*63).astype(np.int8)
out=bytearray(b'GLS2')+struct.pack('<H',len(m['parts']))+struct.pack('<3f',float(xy[0]),float(xy[1]),depth)
at=0
for part in m['parts']:
 count=part['vertices'];ids=inv[at:at+count]
 index=np.flatnonzero((w[ids]>0)|(g[ids]>0)|local[ids]);out+=struct.pack('<H',len(index))
 for i in index:
  u=ids[i];out+=struct.pack('<HHH',i,w[u],g[u])
 index=np.flatnonzero(np.any(kn[ids],axis=(1,2)));out+=struct.pack('<H',len(index))
 for i in index:out+=struct.pack('<H',i)+kn[ids[i]].tobytes()
 at+=count
Path(__file__).with_name('shoulder-weights-v20.bin').write_bytes(out)
print('weighted',np.sum(w>0),'partial',np.sum((w>0)&(w<65535)),'normal corrected',np.sum(local),'bytes',len(out))
