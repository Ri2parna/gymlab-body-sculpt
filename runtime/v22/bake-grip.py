"""Bake a local power-grip corrective on the immutable V18 curl mesh.
The neutral atlas and all arm/tissue/shoulder geometry stay unchanged.
Requires numpy + scipy. Length units in the authoring frame are millimetres.
"""
from pathlib import Path
import hashlib,json,struct
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
D=Path(__file__).resolve().parents[1]/'v18'
m=json.loads((D/'manifest.json').read_text());raw=(D/'body-rear-v14.bin').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='594a1c72aa2c1979c68b91c7bc9ae6bfe13b1d60c036e39fb7107012a377edee'
part=next(p for p in m['parts'] if p['name']=='skin')
n=part['vertices'];scale=m['scale']
v=np.frombuffer(raw,'<i2',n*3,part['cp']).reshape(-1,3)/scale
u=np.frombuffer(raw,'<i2',n*3,part['p']).reshape(-1,3)/scale
w=np.frombuffer(raw,'u1',n,part['w'])
f=np.frombuffer(raw,'<u2',part['triangles']*3,part['i']).reshape(-1,3).astype(int)
oldNormals=np.frombuffer(raw,'i1',n*3,part['cn']).reshape(-1,3)
# Rigid hand and shaft co-transform at all elbow and shoulder settings.
CY,CZ=30.,-4.
def smooth(l,h,t):
 t=np.clip((t-l)/(h-l),0,1);return t*t*(3-2*t)
def components(mask,a):
 ids=np.flatnonzero(mask);k=np.full(n,-1);k[ids]=np.arange(len(ids))
 e=k[f[:,[0,1,1,2,2,0]].reshape(-1,2)];e=e[(e>=0).all(1)]
 _,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(ids),len(ids))),directed=False)
 return sorted([ids[lab==j] for j in np.unique(lab) if (lab==j).sum()>50],key=lambda q:a[q,0].mean())
def retarget(sign,i):
 # Fit the rigid wrist transform to paired neutral/curl coordinates, not
 # the bent fingers. Reflections let the same authoring field work on both hands.
 mirror=np.array([sign,1.,1.]);rest=u*mirror;closed=v*mirror;g=np.array(m['grips'][i])*mirror
 sel=(closed[:,0]>.18)&(closed[:,1]>.855)&(closed[:,1]<.98)&(w==255)
 aa=rest[sel];bb=closed[sel]
 U,S,V=np.linalg.svd((aa-aa.mean(0)).T@(bb-bb.mean(0)));R=U@V
 T=bb.mean(0)-aa.mean(0)@R;opened=rest@R+T
 a=(opened-g)*1000;b=(closed-g)*1000
 hand=(closed[:,0]>.18)&(w==255)&(a[:,1]<100)&(a[:,1]>-85)
 # Identify disconnected four fingertips and thumb from the original open surface.
 clusters=components(hand&(a[:,1]<5),a);thumb=components(hand&(a[:,1]<48),a)[-1]
 assert len(clusters)==4;clusters.append(thumb)
 distance=np.stack([cKDTree(a[q]).query(a)[0] for q in clusters],1)
 d=distance-distance.min(1,keepdims=True);weights=np.exp(-.5*(d/4)**2);weights/=weights.sum(1,keepdims=True)
 for j,q in enumerate(clusters): weights[q]=0;weights[q,j]=1
 # Continuous cylindrical bend across the entire four-digit sheet.
 axis=np.array([0.,-.85,np.sqrt(1-.85**2)]);inner=np.array([0.,axis[2],-axis[1]])
 root=np.array([0.,24.,-23.]);t=(a-root)@axis;rr=(a-root)@inner
 radius=25.5-2.*smooth(20,64,-a[:,0])-1.*smooth(18,48,a[:,0])
 rr=rr-9*np.exp(-((t+5)/32)**2)-10*smooth(35,65,-a[:,0])-3*smooth(16,42,a[:,0])
 ceiling=radius-13.5;rr=ceiling-np.logaddexp(0.,(ceiling-rr)/3)*3
 tt=t+2+20*smooth(38,65,-a[:,0])*smooth(-22,25,t)
 th=np.maximum(tt,0)/radius+.72*smooth(63,105,t)*smooth(5,25,rr+20)
 cx=a[:,0]*(1-.25*smooth(-24,40,t))-3.0*smooth(8,37,a[:,0])*smooth(10,40,t)
 p=np.stack([cx,CY-(radius-rr)*np.sin(th)-np.minimum(tt,0),CZ-(radius-rr)*np.cos(th)],1)
 blend=smooth(-52,-12,t)*(1-smooth(12,39,a[:,1]))
 # Thumb opposition follows a smooth curve, preserving the original open
 # thumb's cross-section and nail surface. The web itself is not replaced.
 tw=weights[:,4];rootT=np.array([40.,72.,-7.]);axisT=np.array([.5,-.55,.65]);axisT/=np.linalg.norm(axisT)
 l=(a-rootT)@axisT;across=np.array([1.,0.,0.]);across-=axisT*np.dot(axisT,across);across/=np.linalg.norm(across);innerT=np.cross(axisT,across)
 xx=(a-rootT)@across;rrT=(a-rootT)@innerT
 k=np.clip(l/70,0,1);P=np.array([[30.,58.,-13.],[52.,62.,-1.],[42.,59.,54.],[8.,47.,39.]])
 center=(1-k[:,None])**3*P[0]+3*(1-k[:,None])**2*k[:,None]*P[1]+3*(1-k[:,None])*k[:,None]**2*P[2]+k[:,None]**3*P[3]
 tangent=3*((1-k[:,None])**2*(P[1]-P[0])+2*k[:,None]*(1-k[:,None])*(P[2]-P[1])+k[:,None]**2*(P[3]-P[2]))
 tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);center+=np.maximum(0,l-70)[:,None]*tangent
 # Preserve handedness of the transverse frame (positive X at the root).
 edge=np.cross(np.array([0.,0.,1.]),tangent);edge/=np.linalg.norm(edge,axis=1,keepdims=True);norm=np.cross(tangent,edge)
 thumbP=center+xx[:,None]*edge+rrT[:,None]*norm
 thumbBlend=smooth(7,32,l)*(1-smooth(67,90,a[:,1]))*smooth(26,45,a[:,0])
 delta=(p-b)*blend[:,None]*(1-tw[:,None])+(thumbP-b)*thumbBlend[:,None]*tw[:,None]
 out=b.copy();out[hand]+=delta[hand]
 # Push palm-facing surfaces smoothly back from the bar. This avoids a
 # radial projection through the centre of the cylinder at the thumb web.
 palm=(1-smooth(24,48,l))*smooth(15,35,a[:,1])*(1-smooth(60,90,a[:,1]))*hand
 y=out[:,1]-CY;z=out[:,2]-CZ
 bound=-np.sqrt(np.maximum(0,14.1**2-y*y))
 push=np.maximum(0,z-bound)*palm*(1-smooth(13,23,np.abs(y)))
 out[:,2]-=push
 # Contact refinement: keep the inner skin outside the 12 mm shaft and
 # away from its plates. Smooth only the affected thumb/palm transition.
 # Graph relaxation is offline, so runtime pose work is identical to V21.
 e=np.unique(np.sort(f[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
 e=e[e[:,0]!=e[:,1]];a0,b0=e.T
 A=coo_matrix((np.ones(len(a0)*2),(np.r_[a0,b0],np.r_[b0,a0])),shape=(n,n)).tocsr()
 deg=np.maximum(1,np.asarray(A.sum(1)).ravel())
 def clearance(q):
  yz=q[:,1:]-np.array([CY,CZ]);r=np.linalg.norm(yz,axis=1)
  active=hand&(r<13.1)
  q[active,1:]+=yz[active]/np.maximum(.01,r[active,None])*(13.1-r[active,None])
  return active
 active=clearance(out)
 # Locally smooth the contact adjustment; use a wider mask at the thumb web.
 near=np.maximum(smooth(18,40,a[:,0])*smooth(0,1,tw)*smooth(16,40,a[:,1])*(1-smooth(55,75,a[:,1])),active.astype(float))
 for _ in range(10):near=np.maximum(near,(A@near)/deg*.87)
 strength=.50*near*hand
 for _ in range(10):
  out=out+(A@out/deg[:,None]-out)*strength[:,None]
  clearance(out)
 # Preserve the original proximal palm and thumb web exactly, excluding
 # contact-band points. The thumb's narrow web is sensitive to tiny shifts.
 freeze=smooth(40,56,a[:,1])*smooth(42,57,b[:,1])
 out=out+(b-out)*freeze[:,None]
 clearance(out)
 # Unchanged wrist/forearm; exact zero outside the selected skin.
 out[~hand]=b[~hand]
 result=(out/1000+g)*mirror
 changed=hand&(np.linalg.norm(result-v,axis=1)>.00002)
 print('side',sign,'moved',changed.sum(),'max shift mm',np.linalg.norm(result[changed]-v[changed],axis=1).max()*1000)
 return result,changed
new=v.copy();changed=np.zeros(n,bool)
for sign,i in [(-1,0),(1,1)]:
 result,mask=retarget(sign,i);new[mask]=result[mask];changed|=mask
# Keep original topology and normal data outside the changed hand/one-ring.
new=np.rint(new*scale).astype('<i2');old=np.rint(v*scale).astype('<i2')
changed=np.any(new!=old,axis=1)
assert np.all(w[changed]==255)
def normals(points):
 p=points.astype(float)/scale;t=p[f];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);ns=np.zeros((n,3))
 for i in range(3):np.add.at(ns,f[:,i],cross)
 return ns/np.maximum(1e-15,np.linalg.norm(ns,axis=1,keepdims=True))
adj=np.unique(f[np.any(changed[f],axis=1)])
norm=oldNormals.copy();norm[adj]=np.rint(np.clip(normals(new)[adj],-1,1)*127).astype('i1')
idx=np.flatnonzero(changed|np.any(norm!=oldNormals,axis=1))
# GLG1 header: skin vertex count, sparse count and relative shaft y/z float32.
out=bytearray(b'GLG1')+struct.pack('<HHff',n,len(idx),CY/1000,CZ/1000)
for j in idx:out+=struct.pack('<H3h3b',j,*new[j],*norm[j])
(Path(__file__).resolve().parent/'power-grip-v22.bin').write_bytes(out)
print('records',len(idx),'bytes',len(out),'SHA256',hashlib.sha256(out).hexdigest())
# Print mesh-quality and cylinder clearance samples per side.
for sign,i in [(-1,0),(1,1)]:
 g=np.array(m['grips'][i])+np.array([0,CY/1000,CZ/1000]);pos=new.astype(float)/scale-g
 k=changed&(pos[:,0]>-.062)&(pos[:,0]<.062)
 print('side',sign,'minimum changed vertex shaft radius mm',1000*np.linalg.norm(pos[k,1:],axis=1).min())
