from pathlib import Path
from base64 import b64encode
D=Path(__file__).resolve().parent
assets=D.parent.parent/'assets'
html=(D.parent/'review.html').read_text()
def replace(a,b):
 global html
 if html.count(a)!=1:raise ValueError(a)
 html=html.replace(a,b)
replace('</style>','''aside{padding-block:24px}.brand{margin-bottom:20px}.control{margin-top:17px}.description{font-size:14px;margin-bottom:18px}.comparison{width:100%;font:inherit;font-size:14px;border:1px solid var(--line);color:var(--ink);background:transparent;border-radius:6px;padding:8px 9px;margin-top:7px}.exports{display:flex;gap:8px}.exports .export{flex:1;font-size:14px;margin-top:18px}.export.secondary{color:var(--ink);background:transparent;border:1px solid #aeb7ab}.export:disabled{cursor:progress;opacity:.6}.metric{margin:4px 0 0;color:var(--muted);font-size:12px}.status{font-size:12px;color:var(--muted);min-height:1.4em;margin:5px 0 0}.bmi{padding-top:15px;border-top:1px solid var(--line)}aside .control:first-of-type{margin-top:0}.bmi .value{font-size:20px;font-weight:600}.stage .hint{bottom:12px}@media(max-width:760px){.brand{margin-bottom:6px}.stage{min-height:300px;height:54svh}aside{padding:18px 20px}.control{margin-top:13px}}@media(max-height:790px) and (min-width:761px){.brand{margin-bottom:6px}aside{padding-block:16px}.control{margin-top:12px}.description{margin-bottom:12px}h1{font-size:40px}}</style>''')
replace('<span>Smooth base</span><span>Current sculpt</span></div><div class="hint">','<span id="refName">Original BMI 16</span><span>Current sculpt</span></div><div class="hint">')
replace('Inspect the silhouette and muscle contours in a relaxed A-pose.</p><div class="preset"><span>BMI preset</span><strong>16</strong></div>','''Explore one illustrative body shape at each BMI. Set muscle definition independently.</p>
<div class="control bmi"><div class="row"><label for="bmi">Body mass index</label><output id="bmiValue" for="bmi" class="value">16.0</output></div><input class="range" id="bmi" type="range" min="16" max="40" step="0.1" value="16"><div class="edge"><span>16</span><span>40</span></div><p class="metric" id="mass">50.7 kg at 178 cm</p></div>''')
replace('<label class="switch"><input type="checkbox" id="compare">Compare with smooth base</label>', '''<div class="control"><label for="compare">Comparison</label><select class="comparison" id="compare"><option value="off">Single sculpt</option><option value="original">Original BMI 16 · same definition</option><option value="smooth">Smooth base · same BMI</option></select></div>''')
replace('<button class="export" id="export">Download this shape as GLB</button><p class="detail">The file opens at the selected definition and retains the adjustable shape.</p>','''<div class="exports"><button class="export" id="export">Export 3D model</button><button class="export secondary" id="exportSvg">Export SVG turntable</button></div><p class="status" id="status" role="status"></p>''')
replace('definition=1, compare=false','definition=1, bmi=16, compare="off"')
replace("const meshes=meta.meshes[0].primitives.map(p=>({p:array(p.attributes.POSITION),n:array(p.attributes.NORMAL),d:array(p.targets[0].POSITION),dn:array(p.targets[0].NORMAL),idx:array(p.indices),eye:p.material===1}));",'''const meshes=meta.meshes[0].primitives.map(primitive=>({
 p:array(primitive.attributes.POSITION),n:array(primitive.attributes.NORMAL),
 targets:primitive.targets.map(t=>({p:array(t.POSITION),n:array(t.NORMAL)})),
 idx:array(primitive.indices),eye:primitive.material===1,cache:new Map()
}));
function shapeWeights(index,strength){
 const [low,mid,high]=meta.extras.bmiAnchors;
 const t=index<=mid?(index-low)/(mid-low):(index-mid)/(high-mid);
 const blends=index<=mid?[1-t,t,0]:[0,1-t,t];
 return [blends[0]*strength,blends[1]*(1-strength),blends[1]*strength,blends[2]*(1-strength),blends[2]*strength];
}
function cpuShape(mesh,index,strength){
 const key=index+'|'+strength;
 if(mesh.cache.has(key))return mesh.cache.get(key);
 const p=new Float32Array(mesh.p),n=new Float32Array(mesh.n);
 for(const [i,weight] of shapeWeights(index,strength).entries()){
  if(!weight)continue;
  const target=mesh.targets[i];
  for(let j=0;j<p.length;j++){p[j]+=weight*target.p[j];n[j]+=weight*target.n[j];}
 }
 if(mesh.cache.size>=3)mesh.cache.delete(mesh.cache.keys().next().value);
 const result={p,n};mesh.cache.set(key,result);return result;
}''')
replace('function vectors(){','function vectors(angle=camAngle,tilt=pitch,frame=framing){')
replace('const a=camAngle*Math.PI/180,b=pitch*Math.PI/180','const a=angle*Math.PI/180,b=tilt*Math.PI/180')
replace("center:[0,framing==='body'?.887:1.279,-.085]","center:[0,frame==='body'?.887:1.279,-.085],frame")
replace("function paneSpan(w,h){return framing==='body'?Math.max(1.87,1.00*h/w):Math.max(.75,.59*h/w);}","function paneSpan(w,h,frame){return frame==='body'?Math.max(1.89,1.13*h/w):Math.max(.79,.66*h/w);}")
replace('layout(location=2) in vec3 d;layout(location=3) in vec3 dn;', '''${Array.from({length:5},(_,i)=>'layout(location='+String(2+i*2)+') in vec3 pos'+i+';layout(location='+String(3+i*2)+') in vec3 norm'+i+';').join('\\n')}''')
replace('uniform float weight;','uniform float weights[5];')
replace('vec3 pos=p+d*weight-center;vec3 q=normalize(n+dn*weight);', '''vec3 pos=p-center;vec3 q=n;${Array.from({length:5},(_,i)=>'pos+=pos'+i+'*weights['+i+'];q+=norm'+i+'*weights['+i+'];').join('')}q=normalize(q);''')
replace("'scale','weight','baseColor'","'scale','weights[0]','baseColor'")
replace('[m.p,m.n,m.d,m.dn]','[m.p,m.n,...m.targets.flatMap(target=>[target.p,target.n])]')
replace('gpuDraw=(left,w,h,mix,basis)=>','gpuDraw=(left,w,h,index,strength,basis)=>')
replace('const span=paneSpan(w,h);','const span=paneSpan(w,h,basis.frame);')
replace('gl.uniform1f(uni.weight,mix);',"gl.uniform1fv(uni['weights[0]'],shapeWeights(index,strength));")
replace('function cpuPane(left,w,h,mix,basis,img,zbuf)','function cpuPane(left,w,h,index,strength,basis,img,zbuf)')
replace('const s=h/paneSpan(w,h),','const s=h/paneSpan(w,h,basis.frame),')
replace('const {p,n,d,dn,idx}=m;','const {p,n}=cpuShape(m,index,strength),idx=m.idx;')
replace('const x=p[i]+mix*d[i]-C[0],y=p[i+1]+mix*d[i+1]-C[1],z=p[i+2]+mix*d[i+2]-C[2];','const x=p[i]-C[0],y=p[i+1]-C[1],z=p[i+2]-C[2];')
replace('const a=n[i]+mix*dn[i],b=n[i+1]+mix*dn[i+1],c=n[i+2]+mix*dn[i+2],','const a=n[i],b=n[i+1],c=n[i+2],')
replace('panes=compare?[[0,cut,0],[cut,w-cut,definition]]:[[0,w,definition]];', '''panes=compare==='off'?[[0,w,bmi,definition]]:[[0,cut,compare==='original'?16:bmi,compare==='original'?definition:0],[cut,w-cut,bmi,definition]];''')
replace('for(const [left,width,m] of panes)gpuDraw(left,width,h,m,basis);','for(const [left,width,b,d] of panes)gpuDraw(left,width,h,b,d,basis);')
replace('for(const [left,width,m] of panes)cpuPane(left,width,h,m,basis,img,depth);','for(const [left,width,b,d] of panes)cpuPane(left,width,h,b,d,basis,img,depth);')
replace('stage.dataset.weight=String(definition);','stage.dataset.weight=String(definition);stage.dataset.bmi=String(bmi);')
replace("range.addEventListener('input'",'''$('#bmi').addEventListener('input',e=>{
 bmi=Number(e.target.value);$('#bmiValue').textContent=bmi.toFixed(1);
 $('#mass').textContent=(bmi*meta.extras.referenceHeightMetres**2).toFixed(1)+' kg at 178 cm';request();
});
''' + "range.addEventListener('input'")
replace("compare=e.target.checked;stage.classList.toggle('compare',compare);$('.labels').hidden=!compare;request();", '''compare=e.target.value;stage.classList.toggle('compare',compare!=='off');$('.labels').hidden=compare==='off';$('#refName').textContent=compare==='original'?'Original BMI 16':'Smooth base';request();''')
replace(" const g=JSON.parse(JSON.stringify(meta));g.meshes[0].weights=[definition];",''' const g=JSON.parse(JSON.stringify(meta));g.meshes[0].weights=shapeWeights(bmi,definition);
 for(const settings of [g.extras,g.nodes[0].extras]){settings.BMI=bmi;settings.muscleDefinition=definition;}''')
replace(" const link=document.createElement('a'),url=URL.createObjectURL(new Blob([raw],{type:'model/gltf-binary'}));link.href=url;link.download='GymLab-BMI16-Definition-'+String(Math.round(definition*100))+'.glb';link.click();setTimeout(()=>URL.revokeObjectURL(url),5000);"," downloadAsset(raw,'model/gltf-binary',assetName(bmi,definition)+'.glb');")
replace('new ResizeObserver(request).observe(stage);request();',(D/'svg_export.js').read_text()+'\nnew ResizeObserver(request).observe(stage);request();')
(D/'review.html').write_text(html)
model=(assets/'GymLab-Adjustable-Body.glb').read_bytes()
(assets/'GymLab-Sculpt-Review.html').write_text(html.replace('__GLB__',b64encode(model).decode('ascii')))
