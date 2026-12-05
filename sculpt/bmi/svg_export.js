function assetName(index,strength){
 return 'GymLab-BMI-'+Number(index.toFixed(1))+'-Definition-'+Math.round(strength*100);
}
function downloadAsset(content,type,name){
 const url=URL.createObjectURL(new Blob([content],{type}));
 const anchor=document.createElement('a');
 anchor.href=url;anchor.download=name;document.body.appendChild(anchor);anchor.click();anchor.remove();
 setTimeout(()=>URL.revokeObjectURL(url),10000);
}
// Trace closed isolines from a padded light map. Shared edge IDs keep holes and islands intact.
const cellEdges=[[],[[3,0]],[[0,1]],[[3,1]],[[1,2]],[[3,0],[1,2]],[[0,2]],[[3,2]],
 [[2,3]],[[0,2]],[[0,1],[2,3]],[[1,2]],[[3,1]],[[0,1]],[[3,0]],[]];
function simplifyLine(points,tolerance){
 const keep=new Uint8Array(points.length);keep[0]=keep[points.length-1]=1;
 const stack=[[0,points.length-1]];
 while(stack.length){
  const [first,last]=stack.pop(),[ax,ay]=points[first],[bx,by]=points[last];
  const dx=bx-ax,dy=by-ay,length=dx*dx+dy*dy;let furthest=-1,max=tolerance*tolerance;
  for(let j=first+1;j<last;j++){
   const [x,y]=points[j],t=length?Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/length)):0;
   const distance=(x-ax-t*dx)**2+(y-ay-t*dy)**2;
   if(distance>max){max=distance;furthest=j;}
  }
  if(furthest!==-1){keep[furthest]=1;stack.push([first,furthest],[furthest,last]);}
 }
 return points.filter((p,i)=>keep[i]);
}
function isolines(values,width,height,threshold){
 const edges=new Map();
 function connect(a,b){if(edges.has(a))edges.get(a).push(b);else edges.set(a,[b]);}
 for(let y=0;y<height-1;y++){
  for(let x=0,i=y*width;x<width-1;x++,i++){
   const code=(values[i]>=threshold?1:0)|(values[i+1]>=threshold?2:0)|
    (values[i+width+1]>=threshold?4:0)|(values[i+width]>=threshold?8:0);
   if(code===0||code===15)continue;
   const sides=[2*i,2*(i+1)+1,2*(i+width),2*i+1];
   for(const [a,b] of cellEdges[code]){connect(sides[a],sides[b]);connect(sides[b],sides[a]);}
  }
 }
 function coords(id){
  const i=Math.floor(id/2),vertical=id%2,delta=vertical?width:1;
  const t=(threshold-values[i])/(values[i+delta]-values[i]);
  return [i%width-.5+(vertical?0:t),Math.floor(i/width)-.5+(vertical?t:0)];
 }
 const visited=new Set(),paths=[];
 for(const start of edges.keys()){
  if(visited.has(start))continue;
  let cursor=start,previous=-1;const points=[];
  do{
   visited.add(cursor);points.push(coords(cursor));
   const neighbors=edges.get(cursor),next=neighbors[0]===previous?neighbors[1]:neighbors[0];
   previous=cursor;cursor=next;
  }while(cursor!==start&&!visited.has(cursor));
  if(points.length<5)continue;
  points.push(points[0]);const simple=simplifyLine(points,.57);simple.pop();
  if(simple.length>=3)paths.push('M'+simple.map(([x,y])=>x.toFixed(1)+','+y.toFixed(1)).join('L')+'Z');
 }
 return paths.join('');
}
function vectorFrame(index,strength,basis,w,h){
 const pixels={width:w,height:h,data:new Uint8ClampedArray(w*h*4)},depth=new Float32Array(w*h).fill(-Infinity);
 cpuPane(0,w,h,index,strength,basis,pixels,depth);
 const sw=w+2,sh=h+2,light=new Uint8Array(sw*sh);
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  const i=4*(y*w+x);if(pixels.data[i+3])light[(y+1)*sw+x+1]=pixels.data[i];
 }
 const paths=[];
 for(const threshold of [1,68,78,88,98,108,118,128,138,148,158,168,178,188,198,208,218,228,238]){
  const d=isolines(light,sw,sh,threshold);if(!d)continue;
  const r=threshold===1?60:Math.min(246,threshold+5);
  paths.push('<path fill="rgb('+r+','+Math.round(r*180/228)+','+Math.round(r*153/228)+')" d="'+d+'"/>');
 }
 return paths.join('');
}
function svgControls(){
 const root=document.documentElement,frames=Array.from(root.querySelectorAll('.frame'));
 let frame=0,drag=null;
 function rotate(index){frame=(index%frames.length+frames.length)%frames.length;frames.forEach((g,i)=>g.style.display=i===frame?'inline':'none');}
 root.addEventListener('pointerdown',e=>{if(e.button===0){drag=[e.clientX,frame];root.setPointerCapture(e.pointerId);}});
 root.addEventListener('pointermove',e=>{if(drag)rotate(drag[1]+Math.round((e.clientX-drag[0])/Math.max(12,root.clientWidth/18)));});
 root.addEventListener('pointerup',()=>drag=null);root.addEventListener('pointercancel',()=>drag=null);
 document.addEventListener('keydown',e=>{if(e.key==='ArrowRight')rotate(frame+1);else if(e.key==='ArrowLeft')rotate(frame-1);else if(e.key==='Home')rotate(0);else return;e.preventDefault();});
}
async function buildTurntable(index,strength,angle,tilt,frame,progress){
 const width=360,height=600,frames=[];
 for(let i=0;i<16;i++){
  progress(i+1);
  await new Promise(resolve=>setTimeout(resolve,0));
  const basis=vectors(angle+i*22.5,tilt,frame);
  const path=vectorFrame(index,strength,basis,width,height);
  frames.push('<g class="frame" style="display:'+(i===0?'inline':'none')+'">'+path+'</g>');
 }
 const title='GymLab body at BMI '+index.toFixed(1)+' and '+Math.round(strength*100)+'% muscle definition';
 return '<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+height+'" viewBox="0 0 '+width+' '+height+'" tabindex="0" role="img" aria-labelledby="title desc" style="touch-action:pan-y;cursor:grab" fill-rule="evenodd"><title id="title">'+title+'</title><desc id="desc">Drag or use the left and right arrow keys to rotate through 16 views. Home returns to the first view.</desc><metadata>Illustrative GymLab sculpt. Based on the MakeHuman CC0 body mesh and targets.</metadata>'+frames.join('')+'<script><![CDATA[('+svgControls.toString()+')();]]><'+'/script></svg>';
}
$('#exportSvg').onclick=async()=>{
 const button=$('#exportSvg'),status=$('#status');
 const index=bmi,strength=definition,angle=camAngle,tilt=pitch,frame=framing;
 button.disabled=true;
 try{
  const svg=await buildTurntable(index,strength,angle,tilt,frame,i=>status.textContent='Drawing view '+i+' of 16…');
  downloadAsset(svg,'image/svg+xml',assetName(index,strength)+'-Turntable.svg');
  status.textContent='SVG turntable exported.';
 }catch(error){status.textContent='Could not create the SVG. Try exporting again.';console.error(error);}
 finally{button.disabled=false;}
};
