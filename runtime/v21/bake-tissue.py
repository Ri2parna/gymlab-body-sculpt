"""Bake V21's compact longitudinal/radial tissue basis on the approved V18 mesh.
No changes to the input sculpture, AO, original contraction or contact data.
Illustrative surface response, not a segmented anatomical volume/force model.
"""
from pathlib import Path
import hashlib,json,struct
import numpy as np
D=Path(__file__).resolve().parents[1]/'v18'
m=json.loads((D/'manifest.json').read_text());raw=(D/'body-rear-v14.bin').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='594a1c72aa2c1979c68b91c7bc9ae6bfe13b1d60c036e39fb7107012a377edee'
P=[];F=[];W=[];at=0
for p in m['parts']:
 n=p['vertices'];v=np.frombuffer(raw,'<i2',n*3,p['cp']).reshape(-1,3).astype(int)
 if 'd' in p:v+=np.frombuffer(raw,'<i2',n*3,p['d']).reshape(-1,3)
 P.append(v);F.append(np.frombuffer(raw,'<u2',p['triangles']*3,p['i']).reshape(-1,3).astype(int)+at)
 W.append(np.frombuffer(raw,'u1',n,p['w']) if 'w' in p else np.zeros(n));at+=n
P,F,W=np.vstack(P),np.vstack(F),np.concatenate(W)
u,first,inv=np.unique(P,axis=0,return_index=True,return_inverse=True)
q=u/m['scale'];f=inv[F];x,y,z=q.T;ax=np.abs(x);side=np.where(x<0,-1,1);qabs=q.copy();qabs[:,0]=ax
# Mild, bounded strain targets; both terms are encoded independently so the
# runtime can satisfy lambda*r^2=1 in the unwindowed local strain transform.
# centers are artist/geometry-derived interior landmarks, not measured muscle origins.
lengths=[.86,1.14,.88]
specs=[
 # center x,y,z; front biceps belly (leave distal tendon and medial elbow unchanged)
 [.238,1.282,.016],
 [.235,1.296,-.030],
 [.221,1.421,-.014]
]
def smooth(lo,hi,v):
 t=np.clip((v-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def band(v,a,b,c,d):return smooth(a,b,v)*(1-smooth(c,d,v))
# Both upper-arm fields fade away from the proven contact region and all
# torso/hand geometry. No rule switches at material boundaries.
masks=[
 band(y,1.234,1.265,1.309,1.347)*smooth(.195,.229,ax)*smooth(.005,.031,z),
 band(y,1.242,1.270,1.319,1.354)*smooth(.194,.226,ax)*(1-smooth(-.036,-.007,z)),
 band(y,1.358,1.390,1.460,1.498)*smooth(.202,.246,ax)
]
# Humerus direction (positive-side shoulder toward elbow) from V20 recovered pivot.
axis=np.asarray(m['elbows'][1])-np.array([.20532739162445068,1.4182674884796143,-.013162500225007534])
axis/=np.linalg.norm(axis)
def normals(v):
 t=v[f];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n=np.zeros_like(v)
 for k in range(3):np.add.at(n,f[:,k],cross)
 return n/np.maximum(1e-15,np.linalg.norm(n,axis=1,keepdims=True))
base=normals(q);basis=[];stats=[]
# Quantize each actual max basis, bake local normal difference, not whole body
# normals. Include one-ring neighbours with no positional displacement.
for muscle,center,mask,lam in zip(range(3),specs,masks,lengths):
 d=qabs-np.array(center);long=(d@axis)[:,None]*axis;rad=d-long
 fields=[]
 for delta in [mask[:,None]*long*(lam-1),mask[:,None]*rad*(lam**(-.5)-1)]:
  delta[:,0]*=side
  # Using 1/100000m units supports smooth, sub-V18-quantization movements.
  dp=np.rint(delta*100000).astype(np.int16);actual=dp/100000
  dn=normals(q+actual)-base
  # Bake area-weighted geometric normal differences. Rest normals remain exact.
  normal=np.rint(np.clip(dn,-1.9,1.9)*16384).astype(np.int16)
  fields.append(np.c_[dp,normal])
 complete=np.hstack(fields);basis.append(complete)
 active=np.flatnonzero(np.any(complete!=0,axis=1));stats.append((muscle,len(active),float(np.linalg.norm((fields[0][:,:3]+fields[1][:,:3])/100000,axis=1).max()*1000)))
# Header GLT1; three muscle records per part, each index + axial/radial
# six-vector. Position units 10um, normal units 1/16384.
out=bytearray(b'GLT1')+struct.pack('<H',len(m['parts']))
at=0;entries=0
for p in m['parts']:
 ids=inv[at:at+p['vertices']]
 for field in basis:
  b=field[ids];idx=np.flatnonzero(np.any(b!=0,axis=1));out+=struct.pack('<H',len(idx))
  for j in idx:out+=struct.pack('<H12h',j,*b[j])
  entries+=len(idx)
 at+=p['vertices']
(Path(__file__).resolve().parent/'tissue-response-v21.bin').write_bytes(out)
print('Sparse field entries:',entries,'bytes:',len(out),'muscles (id,welded entries,max combined mm):',stats)
print('sha256',hashlib.sha256(out).hexdigest())
