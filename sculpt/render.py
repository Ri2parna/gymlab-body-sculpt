from pathlib import Path
import ctypes, math
from ctypes import c_int,c_void_p
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
from model import normals
D=Path(__file__).parent
dll=ctypes.CDLL(str((D.parent/'work/raster.so').resolve()));raster=dll.raster;raster.argtypes=[c_int,c_int,c_int,c_void_p,c_void_p,c_void_p,c_int,c_void_p,c_void_p,c_void_p]
def load():
 meshes=[]
 for name in ['Body','Eyes']:
  d=np.load(D/(name+'.npz'));meshes.append((name,d['v'],d['g'],d['f'].astype('i4')))
 return meshes
def render(meshes, blend, angle, w, h, pitch=0, focus=.886, span=1.86):
 depth=np.full((h,w),-100.,'f4'); ids=np.full((h,w),-1,'i4');ns=np.zeros((h,w,3),'f4')
 yaw,pitch=np.radians([angle,pitch]);side=np.array([np.cos(yaw),0,-np.sin(yaw)]);front=np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),np.cos(yaw)*np.cos(pitch)]);rot=np.stack([side,np.cross(front,side),front]);s=h/span
 for i,(_,a,b,f) in enumerate(meshes):
  verts=a*(1-blend)+b*blend;n=normals(verts,f);v=(verts-[0,focus,0])@rot.T;v[:,:2]*=[s,-s];v[:,:2]+=[w*.5,h*.5];v=np.ascontiguousarray(v);n=np.ascontiguousarray(n@rot.T);f=np.ascontiguousarray(f,dtype='i4')
  raster(w,h,len(f),v.ctypes.data,n.ctypes.data,f.ctypes.data,i,depth.ctypes.data,ids.ctypes.data,ns.ctypes.data)
 mask=ids>=0;ns/=np.maximum(1e-8,np.linalg.norm(ns,axis=2,keepdims=True))
 # Broad camera-left key, cool skylight and a small right-side rim on uninterrupted clay.
 def light(vec):return ns@(np.array(vec)/np.linalg.norm(vec))
 key=light([-.85,1.08,.78]); fill=light([.82,.12,.46]); rim=light([1.,.45,-.65]);bounce=light([0,-1,.5]);spec=np.clip(light([-.34,.64,.96]),0,1)**18
 illum=.29+.64*np.clip((key+.19)/1.19,0,1)+.12*np.maximum(0,fill)+.16*np.maximum(0,rim)**2+.035*np.maximum(0,bounce)
 occ=np.zeros_like(depth)
 for rad in [.004,.012,.03,.055]:
  rr=max(1,int(rad*s))
  for xx,yy in [(-1,-1),(0,-1),(1,-1),(-1,0),(1,0),(0,1)]:
   delta=np.roll(depth,(yy*rr,xx*rr),(0,1))-depth
   occ+=np.clip(delta/(rr/s)-.32,0,1)*np.clip(1-delta/.082,0,1)
 illum*=1-occ*.014
 tone=np.clip(illum+.055*spec,0,1.13)
 skin=np.array([228,180,153]);colors=(skin[None,None,:]*tone[:,:,None]+np.stack([spec*15,spec*18,spec*20],-1)+np.maximum(0,rim)[:,:,None]**3*[2,5,8])
 colors[ids==1]=colors[ids==1]*np.array([.96,1.02,1.07])
 return np.clip(colors,0,255).astype('uint8'),mask,tone,ids
if __name__=='__main__':
 meshes=load();im=Image.new('RGB',(1680,700),'#1e2527')
 for j,(t,angle) in enumerate([(0,0),(1,0),(1,31),(1,154)]):
  rgb,m,tone,_=render(meshes,t,angle,420,700);im.paste(Image.fromarray(rgb),(420*j,0),Image.fromarray(m.astype('uint8')*255))
 im.save(D/'test.jpg',quality=92)
