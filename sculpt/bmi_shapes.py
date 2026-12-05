"""Build six corresponding shapes, using the approved lean sculpt as a fixed endpoint."""
import json
from pathlib import Path
import numpy as np
import model as m
from render import load

ROOT=Path(__file__).parent
NAMES=['BMI 16 defined','BMI 25 smooth','BMI 25 defined','BMI 40 smooth','BMI 40 defined']
def generate():
    lean=load()
    local_detail=m.out-m.adult-m.wt1
    def macro(muscle,weight):return m.target(f'universal-male-young-{muscle}-{weight}weight')
    smooth25=m.adult+macro('averagemuscle','average')
    smooth40=m.adult+macro('averagemuscle','max')
    muscular25=m.adult+macro('maxmuscle','average')+local_detail*.83
    muscular40=m.adult+macro('maxmuscle','max')+local_detail*.52
    raw=[m.base,m.out,smooth25,muscular25,smooth40,muscular40]
    weights=np.zeros(len(m.raw))
    for name,values in json.loads((m.S/'weights.json').read_text())['weights'].items():
        if name.startswith(('upperarm','lowerarm','wrist','finger','metacarpal','shoulder01')):
            indices,contributions=np.array(values).T
            weights[indices.astype(int)]+=contributions*(.48 if name.startswith('shoulder01') else 1)
    surfaces=[m.world(shape[m.ids]) for shape in raw]
    arm_weights=np.broadcast_to(weights[m.ids,None],surfaces[0].shape)
    smooth,quads=m.subdivide([*surfaces,arm_weights],m.bodyq)
    detail,faces=m.refine(smooth,m.triang(quads),surface_count=6)
    arms=np.clip(detail.pop()[:,0],0,1)
    assert np.array_equal(faces,lean[0][3])
    relief=m.sculpt(detail[1],faces)-detail[1]
    # Keep the sculpted landmarks registered to the same surface at all three masses.
    for i,strength in [(1,1),(3,.72),(5,.34)]: detail[i]=detail[i]+strength*relief
    # Add tissue over the abdomen and flanks without moving the shoulder or hip joints.
    # Work in the original pose so arm vertices cannot inherit torso displacement.
    reference=detail[0]
    x,y,z=reference.T
    def bell(v,center,width):return np.exp(-((v-center)/width)**2)
    trunk=(1-arms)**2*m.smoothstep(.83,.97,y)*(1-m.smoothstep(1.42,1.54,y))
    abdomen=bell(y,1.075,.143)
    flank=bell(y,1.107,.196)
    chest=bell(y,1.295,.132)
    pelvis=bell(y,.932,.104)
    theta=np.arctan2(x/.145,(z+.107)/.115)
    fore=np.maximum(0,np.cos(theta))**1.15
    aft=np.maximum(0,-np.cos(theta))**1.15
    for i,amount in [(2,.37),(3,.37),(4,1.0),(5,1.0)]:
        v=detail[i]; dx=np.sin(theta)
        v[:,0]+=amount*dx*(trunk*(.046*flank+.012*chest)+.022*pelvis*(1-arms))
        v[:,2]+=amount*(trunk*(fore*(.088*abdomen+.020*chest)-aft*.032*flank)-aft*.028*pelvis*(1-arms))
    bodies=[m.posed(v,arms,[.205,1.418] if i%2 else [.202,1.417]) for i,v in enumerate(detail)]
    _,eye_groups=m.obj('low-poly.obj')
    eye_indices=np.fromstring((m.S/'low-poly.mhclo').read_text().split('verts 0')[1],sep=' ',dtype=int)
    eyes,eye_quads=m.subdivide([m.world(v[eye_indices]) for v in raw],eye_groups['mesh'])
    for i in (0,1):
        assert np.max(np.abs(bodies[i]-lean[0][i+1]))<1e-10
        assert np.max(np.abs(eyes[i]-lean[1][i+1]))<1e-10
    # Hold stature and floor contact at the approved endpoint for each definition.
    for i in range(2,6):
        ref=bodies[i%2][:,1]; y=bodies[i][:,1]; lo=y.min(); ratio=np.ptp(ref)/np.ptp(y)
        for surface in [bodies[i],eyes[i]]: surface[:,1]=ref.min()+(surface[:,1]-lo)*ratio
    return [(bodies,faces),(eyes,m.triang(eye_quads))]

def export():
    from struct import pack
    meshes=generate(); stream=bytearray();views=[];access=[];prims=[]
    def add(v,typ,kind,target,bounds=False):
        stream.extend(b'\0'*(-len(stream)%4))
        start=len(stream);stream.extend(np.ascontiguousarray(v).tobytes())
        entry=dict(bufferView=len(views),componentType=kind,count=len(v),type=typ)
        if bounds:entry.update(min=v.min(0).tolist(),max=v.max(0).tolist())
        views.append(dict(buffer=0,byteOffset=start,byteLength=len(stream)-start,target=target))
        access.append(entry);return len(access)-1
    def xyz(v,bounds=False):return add(v.astype('<f4'),'VEC3',5126,34962,bounds)
    for part,(states,faces) in enumerate(meshes):
        base=states[0];n0=m.normals(base,faces)
        attrs={'POSITION':xyz(base,True),'NORMAL':xyz(n0)}
        ix=add(faces.astype('<u4' if len(base)>65535 else '<u2').ravel(),'SCALAR',5125 if len(base)>65535 else 5123,34963)
        morphs=[{'POSITION':xyz(v-base,True),'NORMAL':xyz(m.normals(v,faces)-n0)} for v in states[1:]]
        prims.append(dict(attributes=attrs,indices=ix,material=part,targets=morphs))
    old=(ROOT.parent/'assets/GymLab-BMI16-Sculpt.glb').read_bytes()
    oldjson=json.loads(old[20:20+int.from_bytes(old[12:16],'little')])
    initial={'BMI':16,'muscleDefinition':1.0}
    extra={**initial,'bmiAnchors':[16,25,40],'referenceHeightMetres':1.78,'note':'Illustrative body shapes at fixed stature. The rest shape is BMI 16 smooth. Linearly interpolate the two adjacent BMI anchors, then blend smooth and defined at each anchor.','sources':oldjson['extras']['sources']}
    mesh={'name':'BodySurface','primitives':prims,'weights':[1,0,0,0,0],'extras':{'targetNames':NAMES}}
    model=dict(asset={'version':'2.0','generator':'GymLab body sculpt'},scene=0,scenes=[{'nodes':[0]}],nodes=[{'name':'GymLab body','mesh':0,'extras':initial}],meshes=[mesh],materials=oldjson['materials'],extras=extra,bufferViews=views,accessors=access)
    model['buffers']=[{'byteLength':len(stream)}];stream.extend(b'\0'*(-len(stream)%4))
    js=json.dumps(model,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
    chunks=pack('<II',len(js),0x4e4f534a)+js+pack('<II',len(stream),0x004e4942)+stream
    dest=ROOT.parent/'assets/GymLab-Adjustable-Body.glb'
    dest.write_bytes(pack('<4sII',b'glTF',2,12+len(chunks))+chunks)
    print('Exported',dest.name,dest.stat().st_size)
if __name__=='__main__':export()
