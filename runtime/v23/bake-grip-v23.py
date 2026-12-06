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
# Weld the local skin, forearm and brachioradialis surface across their
# material boundaries. Exact matching rest AND curl coordinates are required.
parts=[(i,p) for i,p in enumerate(m['parts']) if p['name'] in ('skin','forearm','brachioradialis-right','brachioradialis-left')]
scale=m['scale'];vs=[];us=[];ws=[];ns=[];fs=[];starts=[];off=0
for pi,p in parts:
 count=p['vertices'];starts.append(off)
 vs.append(np.frombuffer(raw,'<i2',count*3,p['cp']).reshape(-1,3))
 us.append(np.frombuffer(raw,'<i2',count*3,p['p']).reshape(-1,3))
 ws.append(np.frombuffer(raw,'u1',count,p['w']))
 ns.append(np.frombuffer(raw,'i1',count*3,p['cn']).reshape(-1,3))
 fs.append(np.frombuffer(raw,'<u2',p['triangles']*3,p['i']).reshape(-1,3).astype(int)+off)
 off+=count
vv=np.concatenate(vs);uu=np.concatenate(us);ww=np.concatenate(ws);allNormals=np.concatenate(ns)
keys,first,weld=np.unique(np.c_[vv,uu],axis=0,return_index=True,return_inverse=True)
n=len(keys);v=keys[:,:3]/scale;u=keys[:,3:]/scale;w=ww[first]
f=weld[np.concatenate(fs)]
assert np.all(ww==w[weld])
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
 e=np.unique(np.sort(f[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
 e=e[e[:,0]!=e[:,1]];a0,b0=e.T
 A=coo_matrix((np.ones(len(a0)*2),(np.r_[a0,b0],np.r_[b0,a0])),shape=(n,n)).tocsr()
 deg=np.maximum(1,np.asarray(A.sum(1)).ravel())
 # Diffuse only the thumb opposition weight on the welded surface.
 # Keep fingertips fixed so the influence fades across the natural web.
 tw=weights[:,4].copy()
 anchors=np.concatenate(clusters[:4]+[clusters[4]])
 fixed=tw[anchors].copy()
 for _ in range(25):
  tw=.40*tw+.60*(A@tw)/deg
  tw[anchors]=fixed
 tw=np.clip(tw,0,1)
 # Continuous cylindrical bend across the entire four-digit sheet.
 axis=np.array([0.,-.85,np.sqrt(1-.85**2)]);inner=np.array([0.,axis[2],-axis[1]])
 root=np.array([0.,24.,-23.]);t=(a-root)@axis;rr=(a-root)@inner
 radius=25.5-2.*smooth(20,64,-a[:,0])-1.*smooth(18,48,a[:,0])
 rr=rr-9*np.exp(-((t+5)/32)**2)-10*smooth(35,65,-a[:,0])-3*smooth(16,42,a[:,0])
 ceiling=radius-13.5;rr=ceiling-np.logaddexp(0.,(ceiling-rr)/3)*3
 tt=t+2+20*smooth(38,65,-a[:,0])*smooth(-22,25,t)
 th=np.maximum(tt,0)/radius+.72*smooth(63,105,t)*smooth(5,25,rr+20)
 # Adduct each digit by its own centreline; preserve transverse width.
 # Avoid the uniform transverse squeeze of V22, which created thin separated fingers.
 target=np.array([-37.,-17.,6.,28.])
 cx=a[:,0]*(1-.06*smooth(-24,40,t))
 for j,q in enumerate(clusters[:4]):
  slope,intercept=np.polyfit(a[q,1],a[q,0],1)
  centre=intercept+slope*a[:,1]
  cx+=weights[:,j]*(target[j]-centre*.94)*smooth(-8,33,t)
 # Flex the short little finger farther than the longer fingers.
 th+=.67*weights[:,0]*smooth(18,72,t)+.10*weights[:,1]*smooth(45,90,t)+.10*weights[:,3]*smooth(45,90,t)

 p=np.stack([cx,CY-(radius-rr)*np.sin(th)-np.minimum(tt,0),CZ-(radius-rr)*np.cos(th)],1)
 blend=smooth(-52,-12,t)*(1-smooth(12,39,a[:,1]))
 # Thumb opposition follows a smooth curve, preserving the original open
 # thumb's cross-section and nail surface. The web itself is not replaced.
 rootT=np.array([40.,72.,-7.]);axisT=np.array([.5,-.55,.65]);axisT/=np.linalg.norm(axisT)
 l=(a-rootT)@axisT;across=np.array([1.,0.,0.]);across-=axisT*np.dot(axisT,across);across/=np.linalg.norm(across);innerT=np.cross(axisT,across)
 xx=(a-rootT)@across;rrT=(a-rootT)@innerT
 k=np.clip(l/70,0,1);P=np.array([[37.,68.,-6.],[49.,54.,8.],[41.,43.,36.],[14.,48.,28.]])
 center=(1-k[:,None])**3*P[0]+3*(1-k[:,None])**2*k[:,None]*P[1]+3*(1-k[:,None])*k[:,None]**2*P[2]+k[:,None]**3*P[3]
 tangent=3*((1-k[:,None])**2*(P[1]-P[0])+2*k[:,None]*(1-k[:,None])*(P[2]-P[1])+k[:,None]**2*(P[3]-P[2]))
 tangent/=np.linalg.norm(tangent,axis=1,keepdims=True);center+=np.maximum(0,l-70)[:,None]*tangent
 # Preserve handedness of the transverse frame (positive X at the root).
 edge=np.cross(np.array([0.,0.,1.]),tangent);edge/=np.linalg.norm(edge,axis=1,keepdims=True);norm=np.cross(tangent,edge)
 thumbP=center+xx[:,None]*edge+rrT[:,None]*norm
 thumbBlend=smooth(-10,27,l)*smooth(16,39,a[:,0])
 delta=(p-b)*blend[:,None]*(1-tw[:,None])+((a-b)+(thumbP-a)*thumbBlend[:,None])*tw[:,None]*(1-smooth(72,100,a[:,1]))[:,None]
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
 def clearance(q):
  yz=q[:,1:]-np.array([CY,CZ]);r=np.linalg.norm(yz,axis=1)
  active=hand&(r<13.1)
  q[active,1:]+=yz[active]/np.maximum(.01,r[active,None])*(13.1-r[active,None])
  return active
 active=clearance(out)
 # Locally smooth the contact adjustment; use a wider mask at the thumb web.
 near=np.maximum(smooth(8,30,a[:,0])*smooth(0,.8,tw)*smooth(16,36,a[:,1])*(1-smooth(67,92,a[:,1])),active.astype(float))
 for _ in range(10):near=np.maximum(near,(A@near)/deg*.87)
 strength=np.maximum(.52*near,.16*smooth(32,66,t)*(1-tw))*hand
 for _ in range(18):
  out=out+(A@out/deg[:,None]-out)*strength[:,None]
  clearance(out)
 # Preserve the original proximal palm and thumb web exactly, excluding
 # contact-band points. The thumb's narrow web is sensitive to tiny shifts.
 freeze=smooth(40,56,a[:,1])*smooth(42,57,b[:,1])*(1-tw)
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
# Scatter the welded corrective back to original mesh parts, maintaining
# shared positions and shared area-weighted normals at modified seams.
new=np.rint(new*scale).astype('<i2');old=np.rint(v*scale).astype('<i2')
changed=np.any(new!=old,axis=1)
assert np.all(w[changed]==255)
def normals(points):
 p=points.astype(float)/scale;t=p[f];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);ns=np.zeros((n,3))
 for i in range(3):np.add.at(ns,f[:,i],cross)
 return ns/np.maximum(1e-15,np.linalg.norm(ns,axis=1,keepdims=True))
adj=np.unique(f[np.any(changed[f],axis=1)])
repair=np.zeros(n,bool);repair[adj]=True
norm=np.rint(np.clip(normals(new),-1,1)*127).astype('i1')
records=[]
for (pi,p),off in zip(parts,starts):
 for j in range(p['vertices']):
  k=weld[off+j]
  if repair[k] and (changed[k] or np.any(norm[k]!=allNormals[off+j])):
   records.append((pi,j,*new[k],*norm[k]))
assert len(records)<65536
out=bytearray(b'GLG2')+struct.pack('<HHff',len(m['parts']),len(records),CY/1000,CZ/1000)
for row in records:out+=struct.pack('<BH3h3b',*row)
(Path(__file__).resolve().parent/'power-grip-v23.bin').write_bytes(out)
print('records',len(records),'bytes',len(out),'SHA256',hashlib.sha256(out).hexdigest())
for sign,i in [(-1,0),(1,1)]:
 g=np.array(m['grips'][i])+np.array([0,CY/1000,CZ/1000]);pos=new.astype(float)/scale-g
 k=changed&(pos[:,0]>-.062)&(pos[:,0]<.062)
 print('side',sign,'minimum changed vertex shaft radius mm',1000*np.linalg.norm(pos[k,1:],axis=1).min())
