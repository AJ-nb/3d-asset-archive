import * as T from 'three';

// Original paper props for the rejected delivery. The chair and its rig are separate.
function printJob(index){
 const canvas=document.createElement('canvas');canvas.width=512;canvas.height=670;
 const c=canvas.getContext('2d');
 c.fillStyle=['#dccbb7','#cec8b9','#dbccbd','#cfc4b5'][index%4];c.fillRect(0,0,512,670);
 c.fillStyle='#292e30';c.fillRect(21,19,472,7);
 c.font='bold 23px Consolas,monospace';c.fillText('POST / TRANSFER',26,58);c.textAlign='right';c.fillText('JOB 0'+(index+2),483,58);c.textAlign='left';
 c.font='bold 51px "Microsoft YaHei",sans-serif';c.fillText(index%2?'终稿回执':'交付清单',25,137);
 c.strokeStyle='#4c5350';c.lineWidth=2;c.beginPath();c.moveTo(25,158);c.lineTo(483,158);c.stroke();
 c.fillStyle='#575753';c.font='20px Consolas';c.fillText('MASTER_EP07__V0'+(index+2)+'.MOV',26,199);
 c.fillStyle='#424745';for(let n=0;n<4;n++)c.fillRect(27,230+24*n,125+((index+n)*83)%295,5);
 c.save();c.translate(265,390);c.rotate(-.155);c.strokeStyle='#a9382c';c.lineWidth=9;c.strokeRect(-178,-48,356,101);c.fillStyle='#a9382c';c.textAlign='center';c.font='bold 72px "Microsoft YaHei",sans-serif';c.fillText('退 回',0,25);c.restore();
 c.fillStyle='#484c45';for(let n=0;n<3;n++)c.fillRect(26,503+15*n,210+(index*26+n*39)%170,3);
 for(let x=26,b=0;x<252;b++){const width=2+(b*7+index)%6;c.fillRect(x,568,width,49);x+=width+3+(b%4);}
 c.font='16px Consolas';c.fillText('SHIFT / EDIT MASTER',26,646);c.textAlign='right';c.fillText('23:58',485,646);
 const tex=new T.CanvasTexture(canvas);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;return tex;
}
function sheetGeometry(seed){
 const cols=10,rows=12,v=[],uv=[],index=[];
 for(let y=0;y<=rows;y++)for(let x=0;x<=cols;x++){
  const a=x/cols-.5,b=y/rows-.5;
  v.push(a*1.12,b*1.47,.18*Math.sin(2.7*a+2*b+seed)*a+.16*b*b+.085*Math.cos(4*b+seed)*a);
  uv.push(x/cols,y/rows);
 }
 for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){let a=j*(cols+1)+i,b=a+1,c=a+cols+1,d=c+1;index.push(a,b,d,a,d,c);}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(v,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(index);g.computeVertexNormals();return g;
}
const TAU=Math.PI*2,clamp=t=>Math.max(0,Math.min(1,t)),smooth=t=>{const f=clamp(t);return f*f*(3-2*f);},lerp=(a,b,f)=>a+(b-a)*f;
export function createPaperStorm(scene){
 const system=new T.Group();system.name='Set / Rejected job sheets';scene.add(system);
 const back=new T.MeshStandardMaterial({color:0xb7ac98,roughness:.9,side:T.BackSide,metalness:0});
 const mats=Array.from({length:4},(_,i)=>new T.MeshStandardMaterial({map:printJob(i),roughness:.8,metalness:.02,side:T.FrontSide}));
 const sheets=[],backlines=new T.LineBasicMaterial({color:0xca6a4d,transparent:true,opacity:.24,depthWrite:false});
 for(let i=0;i<19;i++){
  const s=new T.Group(),g=sheetGeometry(i*.57);s.add(new T.Mesh(g,mats[i%4]),new T.Mesh(g,back));system.add(s);
  const line=new T.BufferGeometry(),pos=new Float32Array(11*3);
  const attr=new T.BufferAttribute(pos,3);line.setAttribute('position',attr);const trace=new T.Line(line,backlines);trace.frustumCulled=false;system.add(trace);
  sheets.push({s,line:trace,attr});
 }
 const v=new T.Vector3();
 function path(i,q,clear,tall){
  const rnd=(i*47%101)/101,side=i%2===0?-1:1,lane=i%5;
  if(!clear&&i<3){
   // Three foreground rejected sheets pass within the lens field. Their stamps are legible at phone size.
   const offset=[-.12,.21,.56][i],span=[.63,.60,.51][i],u=clamp((q-offset)/span);
   const visible=q>=offset&&q<=offset+span;
   let x,y;
   if(i===0){x=lerp(tall?-.68:-.78,tall?1.30:1.20,u);y=lerp(.73,.89,u)+.055*Math.sin(u*TAU);}
   else if(i===1){x=lerp(tall?-1.21:-1.03,tall?-.57:-.29,u);y=lerp(-.42,-1.16,u)+.12*Math.sin(u*Math.PI);}
   else{x=lerp(1.28,.69,u);y=lerp(.41,.99,u);}
   const size=visible?(.78+.12*i)*Math.pow(Math.sin(Math.PI*u),.52):0;
   return {x,y,d:506+125*i,size,rot:(.18+u*.74)*(i%2===0?-1:1),tip:.23*Math.sin(4*u),spin:(u-.46)*1.03};
  }
  if(!clear){
   const flight=clamp((q*1.55-.021*(i%10))%1.18);
   const scaleUp=Math.sin(Math.PI*flight);
   const edge=lane<2?.93:lane===2?.76:1.01;
   const x=side*(edge+(1-flight)*(.7+.86*rnd))+.13*Math.sin(flight*4.8+i);
   const height=-.90+1.84*((i*37%97)/97);
   const y=height+.27*Math.sin(flight*5.4+i*.73)+(lane===1?.15:0);
   const size=(tall?.21:.26)*(.76+.89*rnd)*(.28+.72*Math.max(0,scaleUp));
   return {x,y,d:745+660*rnd+flight*210,size,rot:side*(.31+flight*1.42)+i*.19,tip:(flight-.25)*.96+.35*Math.sin(i),spin:flight*2.05+Math.cos(i)*.88};
  }
  const p=clamp((q-.014*(i%9))/(.80+.012*(i%8))),laneAngle=i*2.39996;
  const a=laneAngle+p*(2.35+rnd*.7),rad=lerp(1.46+.68*rnd,.028,smooth(p));
  // Most sheets stay above or beyond the silhouette before converging into the left-back terminal.
  const destX=tall?-.63:-.70,destY=.25;
  const x=destX*smooth(p)+Math.cos(a)*rad*(tall?1.4:1.06);
  const y=destY*smooth(p)+Math.sin(a)*rad*.91;
  return {x,y,d:lerp(740+600*rnd,2240,smooth(p)),size:(i<4?.69:.18+.29*rnd)*(1-smooth(p))*(tall?.75:1),rot:a+.4,tip:.33+1.47*p+.4*Math.sin(i),spin:.3+a*1.2};
 }
 return function draw(camera,shot,frame,format){
  const clear=shot==='clear',tall=format==='tall';system.visible=shot==='alarm'||clear;if(!system.visible)return;
  const q=clear?(frame-360)/96:frame/(tall?48:72);
  backlines.color.set(clear?0x7db4a6:0xbf6c58);backlines.opacity=clear?.24:.16;
  const tan=Math.tan(T.MathUtils.degToRad(camera.fov)/2);
  function place(p){return v.set(p.x*p.d*tan*camera.aspect,p.y*p.d*tan,-p.d).applyQuaternion(camera.quaternion).add(camera.position);}
  for(let i=0;i<sheets.length;i++){
   const {s,line,attr}=sheets[i],p=path(i,q,clear,tall);s.visible=p.size>.009;line.visible=s.visible&&i%3===0;if(!s.visible)continue;
   s.position.copy(place(p));s.quaternion.copy(camera.quaternion);s.rotateZ(p.rot);s.rotateX(p.tip);s.rotateY(p.spin);
   const scale=p.size*p.d*tan;s.scale.setScalar(scale);
   if(line.visible){for(let j=0;j<11;j++){const prev=path(i,Math.max(0,q-(10-j)*.005),clear,tall);const a=place(prev);attr.setXYZ(j,a.x,a.y,a.z);}attr.needsUpdate=true;}
  }
 };
}
