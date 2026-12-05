from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
D=Path(__file__).parent
S=D/'source'
BMI=16
# A fixed art preset. Definition is an independent blend shape.
PRESETS={16:dict(weight_min=.87, weight_average=.13)}
p=PRESETS[BMI]
def obj(fn):
 v=[]; f={}; name='mesh'
 for line in (S/fn).read_text().splitlines():
  a=line.split()
  if a[:1]==['v']:v.append([float(t) for t in a[1:4]])
  if a[:1]==['g']:name=a[1]
  if a[:1]==['f']:f.setdefault(name,[]).append([int(t.split('/')[0])-1 for t in a[1:]])
 return np.array(v,dtype=float),{k:np.array(t,dtype=int) for k,t in f.items()}
def target(name):
 arr=np.zeros_like(raw)
 data=[v for v in (S/(name+'.target')).read_text().splitlines() if v.strip() and v.lstrip()[0].isdigit()]
 if data:
  t=np.array([row.split() for row in data],dtype=float);arr[t[:,0].astype(int)]=t[:,1:4]
 return arr
raw,groups=obj('base.obj')
adult=raw+sum(target(i+'-male-young')/3 for i in ['african','asian','caucasian'])
wt0=target('universal-male-young-averagemuscle-minweight')*p['weight_min'];wt1=target('universal-male-young-maxmuscle-minweight')*p['weight_min']+target('universal-male-young-maxmuscle-averageweight')*p['weight_average']
base=adult+wt0*.91
out=adult+wt1
for name, strength in [('torso-muscle-pectoral-incr',.82),('torso-vshape-incr',.50),('torso-muscle-dorsi-incr',.62),('stomach-tone-incr',.95),('buttocks-volume-incr',.21)]:
 out+=target(name)*strength
for side in ['l','r']:
 for area,v in [('upperarm',.62),('upperarm-shoulder',.69),('lowerarm',.42),('upperleg',.63),('lowerleg',.49)]:out+=v*target(side+'-'+area+'-muscle-incr')
def compact(v,q):index,remap=np.unique(q,return_inverse=True);return v[index],remap.reshape(q.shape),index
def triang(q):return np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]])
def normals(v,f):
 t=v[f];fn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n=np.zeros_like(v)
 for k in range(3):np.add.at(n,f[:,k],fn)
 return n/np.maximum(1e-15,np.linalg.norm(n,axis=1,keepdims=True))
def subdivide(states,q):
 V=len(states[0]);F=len(q);ordered=np.stack((q,np.roll(q,-1,axis=1)),axis=2).reshape(-1,2);edges,inverse,count=np.unique(np.sort(ordered,axis=1),axis=0,return_inverse=True,return_counts=True)
 E=len(edges);ee=inverse.reshape(-1,4); boundary=edges[count==1];nv=np.bincount(q.ravel(),minlength=V);deg=np.bincount(edges.ravel(),minlength=V)
 adj=coo_matrix((np.ones(F*4),(q.ravel(),np.repeat(np.arange(F),4))),shape=(V,F)).tocsr()
 e2f=coo_matrix((np.ones(F*4),(inverse,np.repeat(np.arange(F),4))),shape=(E,F)).tocsr()
 v2e=coo_matrix((np.ones(E*2),(edges.ravel(),np.repeat(np.arange(E),2))),shape=(V,E)).tocsr()
 bdeg=np.bincount(boundary.ravel(),minlength=V);border=bdeg>0;new=[]
 for v in states:
  fc=v[q].mean(axis=1);mid=v[edges].mean(axis=1);ec=(2*mid+e2f@fc)/4;ec[count==1]=mid[count==1]
  vp=(adj@fc/np.maximum(1,nv[:,None])+2*(v2e@mid)/np.maximum(1,deg[:,None])+(nv[:,None]-3)*v)/np.maximum(1,nv[:,None])
  neigh=np.zeros_like(v);np.add.at(neigh,boundary[:,0],v[boundary[:,1]]);np.add.at(neigh,boundary[:,1],v[boundary[:,0]])
  vp[border]=.75*v[border]+.25*neigh[border]/bdeg[border,None]
  new.append(np.vstack((vp,ec,fc)))
 newq=np.stack((q,V+ee,np.broadcast_to((V+E+np.arange(F))[:,None],q.shape),V+np.roll(ee,1,axis=1)),axis=2).reshape(-1,4)
 return new,newq
_,bodyq,ids=compact(base,groups['body']);v0=base[ids];v1=out[ids]
# Ground both states in the same coordinate frame; units in metres.
factor=1.78/np.ptp(v0[:,1]);center=np.array([0,v0[:,1].min(),(v0[:,2].max()+v0[:,2].min())*.5])
def world(v):return (v-center)*factor
vb,vd=world(v0),world(v1)
print('body',vb.min(0).round(3),vb.max(0).round(3))
for k in ['joint-pelvis','joint-spine-2','joint-spine-3','joint-l-upper-leg','joint-l-knee','joint-l-elbow','joint-l-shoulder','joint-l-eye']:
 if k in groups:print(k,world(out[np.unique(groups[k])]).mean(0).round(3))
def smoothstep(lo,hi,x):
 t=np.clip((x-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def sculpt(v,f):
 x,y,z=v.T; ax=np.abs(x); n=normals(v,f)
 def gauss(a,w):return np.exp(-np.minimum(100,(a/w)**2))
 def envelope(a,lo,hi,fade):return smoothstep(lo,lo+fade,a)*(1-smoothstep(hi-fade,hi,a))
 front=smoothstep(-.133,-.060,z)
 back=1-smoothstep(-.172,-.115,z)
 # The chest has a broad continuous plane above its inferior fold. Fibres converge towards the shoulder.
 outer=1-smoothstep(.156,.205,ax);internal=smoothstep(.002,.032,ax)
 fold=1.282+.042*(ax/.166)**1.75+.003*gauss(ax,.031)
 chest=.014*outer*internal*smoothstep(-.007,.029,y-fold)*(1-smoothstep(1.384,1.482,y))
 chest+=.007*gauss(ax-.086,.071)*gauss(y-1.346,.063)
 chest-=.0036*gauss(y-fold+.008,.013)*outer*internal
 chest-=.004*gauss(ax,.009)*envelope(y,1.292,1.455,.022)
 # The rectus is shaped as two tapered columns with oblique, slightly asymmetric tendinous intersections.
 h=np.clip((y-.946)/.347,0,1)
 width=.022+.050*np.sin(np.pi*.69*h)+.006*gauss(y-1.23,.047)
 ext=(1-smoothstep(width-.016,width+.012,ax))
 length=envelope(y,.961,1.296,.054)
 center=smoothstep(.0015,.019,ax)
 belly=(.009+.0065*gauss(y-1.174,.108))*ext*length*(.46+.54*center)
 belly-=.0036*gauss(ax,.009)*length*smoothstep(1.065,1.17,y)
 for j,(yy,amp,thickness) in enumerate([(1.235,.009,.012),(1.177,.0105,.011),(1.119,.0095,.013),(1.057,.0045,.016)]):
  shape=yy+.009*np.sin(np.pi*np.clip(ax/.095,0,1))+(j%2-.4)*.005*np.sign(x)-.11*ax
  belly-=amp*gauss(y-shape,thickness)*ext*center
 belly+=.0035*gauss(ax-.038,.025)*gauss(y-1.188,.089)
 belly-=.0027*gauss(ax-width-.001,.0095)*length
 # External oblique wraps the flank, with the iliac furrow turning down towards the pubis.
 diag=.064+.36*(y-1.021)
 oblique=.009*gauss(ax-diag,.026)*gauss(y-1.131,.108)
 oblique-=.0045*gauss((y-(.969+.58*ax)),.012)*envelope(ax,.034,.163,.025)
 serr=0
 for j in range(3):
  line=1.253-j*.031+.50*(ax-.119)
  serr+=.0055*gauss(y-line,.0115)*gauss(ax-(.144-.006*j),.026)
 torso=(chest+belly+oblique+serr)*front
 # Shoulder, upper arm and forearm relief use the longitudinal arm coordinates before lowering the pose.
 dx=ax-.205;dy=y-1.418
 along=.661*dx-.750*dy;across=.750*dx+.661*dy
 armgate=smoothstep(.155,.223,ax)
 anterior=smoothstep(-.146,-.102,z);posterior=1-smoothstep(-.152,-.105,z)
 deltoid=.0120*gauss(along-.039,.075)*gauss(across-.026,.065)
 deltoid-=.0035*gauss(along-.108+.34*across,.015)*gauss(across-.017,.045)*anterior
 biceps=.010*gauss(along-.157,.064)*gauss(across+.006,.042)*anterior
 triceps=.009*gauss(along-.129,.090)*gauss(across+.001,.043)*posterior
 forearm=.006*gauss(along-.312,.079)*gauss(across-.017,.028)*anterior
 # Spiral forearm extensor ridge, lateral deltoid insertion and bicipital groove.
 shoulderEdge=-.0047*gauss(along-(.09+.30*across),.021)*gauss(across-.015,.039)*anterior
 armSplit=-.006*gauss(across-(.012-.08*(along-.15)),.011)*gauss(along-.16,.070)*anterior
 longForearm=.007*gauss(across-(-.003+.19*(along-.335)),.012)*gauss(along-.34,.078)*anterior
 arms=armgate*(1.36*deltoid+1.44*biceps+1.38*triceps+1.26*forearm+shoulderEdge+armSplit+longForearm)
 # Rectus femoris, medialis and lateralis turn into distinct, tapered forms above the patella.
 legCenter=.15-.096*(y-.51)
 t=ax-legCenter
 legGate=envelope(y,.485,.903,.043)
 quad=.014*gauss(t-(.002+.055*(y-.69)),.037)*gauss(y-.713,.120)
 quad+=.015*gauss(t-(-.033+.098*(y-.60)),.024)*gauss(y-.608,.073)
 quad+=.011*gauss(t-(.048-.08*(y-.72)),.029)*gauss(y-.725,.134)
 quad-=.0040*gauss(t-(-.022+.084*(y-.65)),.0085)*gauss(y-.64,.100)
 quad-=.0040*gauss(t-(.037-.101*(y-.67)),.0095)*gauss(y-.70,.136)
 # A diagonal sartorius plane and two posterior hamstring masses.
 quad+=.0045*gauss(t-(-.030+.33*(y-.67)),.012)*gauss(y-.768,.107)
 ham=.012*gauss(t+.035-.06*(y-.69),.029)*gauss(y-.715,.135)+.013*gauss(t-.025+.08*(y-.69),.039)*gauss(y-.721,.133)
 theta=np.arctan2(t,z+.108)
 def spiral(center,spread):return gauss(np.arctan2(np.sin(theta-center),np.cos(theta-center)),spread)
 thighH=np.clip((y-.49)/.40,0,1)
 # Relative angular positions follow the femur as it inclines toward the knee.
 frontRidge=.0125*spiral(-.02+.32*thighH,.36)*gauss(y-.735,.144)
 outerRidge=.021*spiral(.79+.45*thighH,.52)*gauss(y-.738,.143)
 innerRidge=.021*spiral(-.72+.35*thighH,.39)*gauss(y-.594,.076)
 outerValley=-.011*spiral(.41+.54*thighH,.135)*gauss(y-.683,.120)
 innerValley=-.0080*spiral(-.42+.27*thighH,.13)*gauss(y-.602,.081)
 sart=.005*spiral(-.72+1.64*thighH,.105)*gauss(y-.756,.103)
 legs=(.95*quad*smoothstep(-.126,-.072,z)+1.50*ham*back+frontRidge+outerRidge+innerRidge+outerValley+innerValley+sart)*legGate
 calfCenter=.146-.098*(y-.49)
 calf=.010*gauss(ax-calfCenter+.021,.025)*gauss(y-.374,.071)+.008*gauss(ax-calfCenter-.017,.026)*gauss(y-.394,.059)
 legs+=1.45*calf*back+.004*gauss(ax-calfCenter-.014,.015)*gauss(y-.345,.116)*smoothstep(-.149,-.10,z)
 # Posterior taper, medial scapular edges and paired lumbar erectors.
 lat=.012*gauss(ax-(.087+.22*(y-1.21)),.049)*gauss(y-1.259,.123)
 lat-=.004*gauss(ax-(.047+.40*(y-1.20)),.011)*gauss(y-1.249,.096)
 traps=.009*gauss(ax-(.019+.33*(y-1.30)),.040)*gauss(y-1.391,.089)
 scap=.006*gauss(y-(1.376+.24*(ax-.099)),.016)*gauss(ax-.109,.051)
 erector=.0095*gauss(ax-(.025+.07*(y-1.07)),.020)*gauss(y-1.128,.131)
 cleft=-.0040*gauss(ax,.009)*gauss(y-1.250,.167)
 dorsum=(1.32*lat+1.28*traps+1.23*scap+1.14*erector+cleft)*back
 glute=.0055*gauss(ax-.094,.048)*gauss(y-.912,.060)*back
 height=torso+dorsum+arms+legs+glute
 edges=np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]));a,b=edges.T
 adjacency=coo_matrix((np.ones(len(edges)),(a,b)),shape=(len(v),len(v))).tocsr()
 adjacency=adjacency+adjacency.T;degree=np.asarray(adjacency.sum(1)).ravel()
 # Round the sculpt-tool transitions while retaining the underlying body silhouette.
 for _ in range(3):height=.72*height+.28*(adjacency@height)/np.maximum(1,degree)
 return v+height[:,None]*n

def posed(v,w,pivot):
 result=v.copy()
 for side in (-1,1):
  angle=np.radians(-14*side)*w*(v[:,0]*side>0);a=np.cos(angle);b=np.sin(angle)
  dx=v[:,0]-side*pivot[0];dy=v[:,1]-pivot[1]
  result[:,0]+=(a-1)*dx-b*dy;result[:,1]+=b*dx+(a-1)*dy
 return result

def refine(states,f,surface_count=2):
 # Add matching surface samples wherever a narrow muscle border would otherwise cross a long triangle.
 # PN midpoint positions stay on the smooth surface suggested by the endpoint tangent planes.
 for maxlen in [.021,.012]:
  edges,inv=np.unique(np.sort(np.stack((f,np.roll(f,-1,axis=1)),axis=-1).reshape(-1,2),axis=1),axis=0,return_inverse=True)
  a,b=edges.T;ref=states[1];mid=ref[edges].mean(1);sel=(np.linalg.norm(ref[a]-ref[b],axis=1)>maxlen)&(mid[:,1]>.12)&(mid[:,1]<1.56)
  emap=np.full(len(edges),-1,int);emap[sel]=np.arange(sel.sum())+len(ref);m=emap[inv].reshape(f.shape)
  new=[]
  for i,V in enumerate(states):
   extra=V[edges[sel]].mean(1)
   if i<surface_count:
    n=normals(V,f);aa,bb=edges[sel].T;delta=V[bb]-V[aa]
    extra+=.125*((n[bb]*delta).sum(1)[:,None]*n[bb]-(n[aa]*delta).sum(1)[:,None]*n[aa])
   new.append(np.vstack([V,extra]))
  a,b,c=f.T;u,v,w=m.T;bits=(u>=0).astype('i1')+2*(v>=0)+4*(w>=0)
  chunks=[]
  combos=[[(a,b,c)],[(a,u,c),(u,b,c)],[(b,v,a),(v,c,a)],[(b,v,u),(a,u,c),(u,v,c)],[(c,w,b),(w,a,b)],[(a,u,w),(b,c,u),(u,c,w)],[(c,w,v),(b,v,a),(v,w,a)],[(a,u,w),(u,b,v),(w,v,c),(u,v,w)]]
  for code,ts in enumerate(combos):
   for tt in ts:chunks.append(np.stack(tt,axis=1)[bits==code])
  states=new;f=np.ascontiguousarray(np.concatenate(chunks))
 return states,f

def build():
 import json
 aw=np.zeros(len(raw))
 for name,entries in json.loads((S/'weights.json').read_text())['weights'].items():
  if name.startswith(('upperarm','lowerarm','wrist','finger','metacarpal','shoulder01')):
   ii,ww=np.array(entries).T;aw[ii.astype(int)]+=ww*(.48 if name.startswith('shoulder01') else 1)
 (v,g,weights),q=subdivide([vb,vd,np.broadcast_to(aw[ids,None],(len(ids),3))],bodyq);f=triang(q);(v,g,weights),f=refine([v,g,weights],f);g=sculpt(g,f)
 w=np.clip(weights[:,0],0,1);v=posed(v,w,[.202,1.417]);g=posed(g,w,[.205,1.418])
 meshes=[('Body',v,g,f)]
 ep,eq=obj('low-poly.obj');eq=eq['mesh'];eyeids=np.fromstring((S/'low-poly.mhclo').read_text().split('verts 0')[1],sep=' ',dtype=int)
 (e0,e1),eq=subdivide([world(base[eyeids]),world(out[eyeids])],eq)
 meshes.append(('Eyes',e0,e1,triang(eq)))
 return meshes
if __name__=='__main__':
 m=build()
 for i,(n,v,g,f) in enumerate(m):np.savez(D/(n+'.npz'),v=v,g=g,f=f)
