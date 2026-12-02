import * as T from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

const vec=(x,y,z)=>new T.Vector3(x,y,z);
const material=(color,roughness=.56,metalness=.28)=>new T.MeshStandardMaterial({color,roughness,metalness});
const glow=(color,intensity=1)=>new T.MeshBasicMaterial({color:new T.Color(color).multiplyScalar(intensity)});
const black=material('#1d2730'), steel=material('#39434b',.30,.73), graphite=material('#222c34',.74), glass=material('#171d27',.22,.64);
const redLamp=glow('#ff3e24',1.9),gold=glow('#ffac72',2),blue=glow('#54dccf',1.9),milk=glow('#e8ffee',1.9);
const groups=new Map();
function mesh(parent,g,m,p,r=null,merge=true){
 const obj=new T.Mesh(g,m);obj.position.fromArray(p);if(r)obj.rotation.set(...r);
 obj.castShadow=m.isMeshStandardMaterial;obj.receiveShadow=obj.castShadow;parent.add(obj);
 if(merge){if(!groups.has(parent))groups.set(parent,new Map());const key=groups.get(parent);
 if(!key.has(m))key.set(m,[]);key.get(m).push(obj);}return obj;
}
function box(g,s,p,m,round=0,r=null){return mesh(g,round?new RoundedBoxGeometry(...s,2,round):new T.BoxGeometry(...s),m,p,r);}
function pipe(g,pts,rad,m,merge=true){
 const curve=new T.CatmullRomCurve3(pts.map(x=>vec(...x)));return mesh(g,new T.TubeGeometry(curve,Math.max(5,pts.length*2),rad,6,false),m,[0,0,0],null,merge);
}
function batch(){
 for(const [parent,sets] of groups)for(const [mat,objects] of sets){if(objects.length<2)continue;
  const geoms=objects.map(o=>{o.updateMatrix();const g=o.geometry.index?o.geometry.toNonIndexed():o.geometry.clone();g.applyMatrix4(o.matrix);o.removeFromParent();o.geometry.dispose();return g;});
  const merged=new T.Mesh(mergeGeometries(geoms,false),mat);for(const g of geoms)g.dispose();
  merged.castShadow=mat.isMeshStandardMaterial;merged.receiveShadow=merged.castShadow;parent.add(merged);
 }groups.clear();
}
function panelTexture(){
 const c=document.createElement('canvas');c.width=896;c.height=448;const ctx=c.getContext('2d');
 const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=8;
 function line(x,y,x1,y1,color,width=1){ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x1,y1);ctx.stroke();}
 function text(str,x,y,size,color,align='left'){ctx.font='600 '+size+'px "Consolas",monospace';ctx.fillStyle=color;ctx.textAlign=align;ctx.fillText(str,x,y);}
 function instrument(t,active,duration){
 const fg=active?'#c2fff1':'#ff7161',dim=active?'#458d87':'#8a4146';
 ctx.fillStyle=active?'#06181c':'#190c14';ctx.fillRect(0,0,896,448);
 for(let i=0;i<896;i+=28)line(i,0,i,448,active?'#13313a':'#30151e');
 for(let j=0;j<448;j+=28)line(0,j,896,j,active?'#13313a':'#30151e');
 text('NIGHT SHIFT',28,55,34,fg);text('CONTROL ROOM  /  07',865,48,18,dim,'right');
 line(26,75,867,75,dim,2);line(26,331,867,331,dim,2);
 const time=Math.max(0,Math.ceil(duration-t));text(active?'SYNC':'00:'+String(time).padStart(2,'0'),35,257,146,fg);
 text(active?'LINK ESTABLISHED':'COUNTDOWN ACTIVE',38,299,23,fg);
 const bx=725,by=208;
 for(let i=0;i<33;i++){const a=i*Math.PI*2/33,h=i%4===0?15:6;line(bx+Math.cos(a)*78,by+Math.sin(a)*78,bx+Math.cos(a)*(78-h),by+Math.sin(a)*(78-h),dim,i%4===0?3:1);}
 ctx.strokeStyle=fg;ctx.lineWidth=5;ctx.beginPath();ctx.arc(bx,by,58,-1.57,-1.57+(active?.93:.3+.35*(.5+.5*Math.sin(t*2)))*6.28);ctx.stroke();text(active?'OK':'!',bx,by+17,45,fg,'center');
 for(let j=0;j<3;j++){text(['CHANNEL A','SIGNAL','GATE 04'][j],30+j*281,367,16,dim);for(let i=0;i<45;i++){const k=Math.abs(Math.sin(i*1.33+j*.94+t*.8)*Math.cos(i*.1-j));ctx.fillStyle=i%7===0?fg:dim;ctx.fillRect(31+j*281+i*5,419-k*34,3,k*34);}}
 tex.needsUpdate=true;
 }
 return {tex,instrument};
}
function arc(g,r,a,b,yy,rad,m,depth=1,roll=0){
 const points=[];for(let i=0;i<=55;i++){const t=a+(b-a)*i/55;points.push([r*Math.cos(t),yy+r*Math.sin(t)*roll,r*Math.sin(t)*depth]);}
 pipe(g,points,rad,m);
}
function workstation(root,display,x,z,angle,minor){
 const g=new T.Group();root.add(g);g.position.set(x,0,z);g.rotation.y=angle;
 const width=minor?730:1080;
 box(g,[width,36,445],[0,714,0],steel,13);box(g,[width-22,11,425],[0,738,0],black,6);
 for(const sx of [-1,1]){box(g,[52,652,72],[sx*(width/2-65),346,-42],graphite,8);box(g,[105,25,375],[sx*(width/2-65),22,-5],steel,6);}
 box(g,[width*.72,78,24],[0,641,-105],black,5);box(g,[60,197,42],[0,833,-80],steel,8);
 const sw=minor?645:1020,sh=sw*.50;
 box(g,[sw+22,sh+30,35],[0,1017+75*(minor?0:1),-103],black,12);
 box(g,[sw,sh,7],[0,1017+75*(minor?0:1),-81],display,3);
 box(g,[sw*.23,4,4],[-sw*.32,1017+75*(minor?0:1)-sh*.50-7,-81],redLamp);
 box(g,[306,11,117],[0,752,124],graphite,8);
 for(let j=0;j<4;j++)for(let i=0;i<16;i++){if(j===3&&i>4&&i<11)continue;box(g,[13,4,14],[-132+i*17.3,760,87+j*22],steel,1.6);}
 box(g,[102,4,12],[6,760,154],steel,1.3);
 box(g,[55,27,78],[229,755,119],black,12);
 const base=g.position.clone();return {g,base};
}
function tower(root,x,z,angle,id){
 const g=new T.Group();root.add(g);g.position.set(x,0,z);g.rotation.y=angle;
 box(g,[408,1432,272],[0,729,0],black,14);
 for(const s of [-1,1])box(g,[15,1381,12],[s*188,738,144],steel);
 for(let j=0;j<22;j++){const y=91+j*59;
  box(g,[345,44,12],[0,y,143],graphite,3);
  for(let k=0;k<7;k++)box(g,[12,4,6],[-133+k*29,y+4,153],(j+k+id)%5===0?redLamp:steel);
  box(g,[43,2,4],[118,y+7,153],j%3===0?gold:blue);
 }
 return {g,base:g.position.clone()};
}
export function makeDeck(scene){
 const room=new T.Group(),hero=new T.Group();scene.add(room,hero);
 const face=panelTexture(),display=new T.MeshBasicMaterial({map:face.tex,color:0xffffff,toneMapped:false});
 const assets=[workstation(room,display,-1130,-660,.36,false),workstation(room,display,1155,-910,-.42,true)];
 assets.push(tower(room,-1880,-1320,.38,1),tower(room,1640,-1220,-.48,2),tower(room,-1360,-2090,.32,3),tower(room,1130,-2130,-.32,4));
 const floorMat=material('#182c31',.42,.59);
 const field={value:0};
 floorMat.onBeforeCompile=s=>{
  s.uniforms.fieldGreen=field;
  s.vertexShader='varying vec3 floorP;\n'+s.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\nfloorP=(modelMatrix*vec4(transformed,1.)).xyz;');
  s.fragmentShader='varying vec3 floorP;uniform float fieldGreen;\n'+s.fragmentShader.replace('#include <opaque_fragment>','vec2 q=floorP.xz; float ring=exp(-pow((length(q)-940.)/380.,2.)); float strips=pow(.5+.5*cos(q.x*.0041+q.y*.00075),8.)*exp(-dot(q-vec2(-420.,-500.),q-vec2(-420.,-500.))/3300000.); vec3 pool=mix(vec3(.32,.012,.005),vec3(.006,.19,.16),fieldGreen); outgoingLight+=pool*(.28*ring+.19*strips);\n#include <opaque_fragment>');
  s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>','vec3 d=normalize(floorP-cameraPosition);float h=exp(-pow((d.y-.055)*4.,2.));float co=pow(max(0.,dot(d,normalize(vec3(-.60,.22,-.89)))),8.);float b=exp(-pow((d.y+d.x*.11-.12)*9.,2.))*(.55+.45*sin(d.x*7.));vec3 c=vec3(.0018,.008,.015)+vec3(.006,.031,.039)*h+vec3(.011,.092,.079)*co+vec3(.004,.022,.019)*b;vec3 r=vec3(.013,.003,.010)+vec3(.082,.007,.012)*h+vec3(.1,.01,.004)*co;outgoingLight=mix(outgoingLight,mix(r,c,fieldGreen),smoothstep(1250.,4250.,length(q)));\n#include <opaque_fragment>');
 };
 floorMat.fog=false;
 box(scene,[11900,40,12500],[0,-26,0],floorMat);
 // Raised metallic floor panels and recessed guides. The stage itself stays still while bays withdraw.
 for(let j=0;j<9;j++)for(const side of [-1,1]){
  box(room,[4,2,1020],[side*(583+j*275),-3,10],steel);
  box(room,[125,2,5],[side*(578+j*265),-3,590],j%3===0?blue:steel);
 }
 const rear=new T.Group();room.add(rear);
 for(let i=-5;i<=5;i++){
  box(rear,[363,2670,42],[i*380,1320,-2340],i%2===0?graphite:black,8);
  for(let j=0;j<4;j++)box(rear,[8,195,9],[i*380-145,395+j*522,-2308],i%3===0?gold:steel);
 }
 for(const x of [-2250,2250]){box(rear,[55,116,2500],[x,1880,-960],steel,9);box(rear,[12,18,2450],[x,1813,-950],redLamp);}
 const ambientTiles=new T.Group();hero.add(ambientTiles);
 const plinth=mesh(hero,new T.CylinderGeometry(835,858,65,128),material('#243537',.36,.58),[0,-38,0],null,false);
 mesh(hero,new T.CylinderGeometry(823,828,9,128),material('#30403d',.64,.32),[0,-4,0],null,false);
 for(let j=0;j<4;j++)for(let i=0;i<5;i++){
  const rot=(j*.8+i*1.257);arc(ambientTiles,880+j*152,rot,rot+.86,-4.5, j===0?3.2:1.1,j===0?milk:blue);
 }
 const orbit=new T.Group();hero.add(orbit);orbit.position.set(-735,580,-1100);orbit.rotation.z=-.20;orbit.rotation.y=.49;
 // Curved crown of architectural light; discontinuities preserve scale and depth.
 for(let k=0;k<3;k++){const radius=1010+k*92;
  for(let j=0;j<4;j++){const start=j*1.57+.09*k;const points=[];
   for(let i=0;i<=43;i++){const a=start+(1.32-k*.035)*i/43;points.push([radius*Math.cos(a),radius*.81*Math.sin(a),k*-40+Math.sin(a)*85]);}
   pipe(orbit,points,k===0?8.4:3.1,k===0?milk:blue);
  }
 }
 const horizon=new T.Group();hero.add(horizon);
 for(let i=0;i<27;i++){
  const a=i*2.39996+1.6,dist=2600+((i*727)%1150);
  const x=Math.sin(a)*dist,z=Math.cos(a)*dist; if(z>1000)continue;
  const y=310+((i*233)%1060);box(horizon,[10+(i%3)*3,100+i%4*62,12],[x,y,z],i%3===0?blue:steel,2);
 }
 const stars=new T.BufferGeometry();let seed=7931;const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
 const pp=[];for(let i=0;i<430;i++){const a=random()*6.28,r=2700+random()*2900;pp.push(Math.sin(a)*r,100+random()*2700,Math.cos(a)*r);}
 stars.setAttribute('position',new T.Float32BufferAttribute(pp,3));
 hero.add(new T.Points(stars,new T.PointsMaterial({size:2.8,color:'#77a89c',transparent:true,opacity:.64,depthWrite:false})));
 const catchCanvas=document.createElement('canvas');catchCanvas.width=catchCanvas.height=128;
 const ctx=catchCanvas.getContext('2d'),grad=ctx.createRadialGradient(64,64,0,64,64,63);
 grad.addColorStop(0,'rgba(0,0,0,.94)');grad.addColorStop(.47,'rgba(0,0,0,.47)');grad.addColorStop(1,'rgba(0,0,0,0)');
 ctx.fillStyle=grad;ctx.fillRect(0,0,128,128);const tex=new T.CanvasTexture(catchCanvas);
 function contact(x,z,w,h,opacity){const o=mesh(scene,new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map:tex,transparent:true,depthWrite:false,opacity}),[x,1.1,z],[-Math.PI/2,0,0],false);o.renderOrder=4;}
 contact(0,-10,900,750,.73);for(let i=0;i<5;i++){const a=i*1.257;contact(Math.sin(a)*306,Math.cos(a)*306,97,99,.72);}
 batch();
 function set(t,green,release,showHero,stage,duration){
  field.value=green?1:0;face.instrument(t,green,duration);hero.visible=showHero;
  // A continuous lens-visible clearance of the consoles, racks and rear architectural wall.
  room.visible=stage!=='hero';
  for(let i=0;i<assets.length;i++){const {g,base}=assets[i];
   g.position.set(base.x*(1+release*2.8),base.y,base.z-release*(1100+110*i));
   g.rotation.z=(i%2?1:-1)*release*.045;
  }
  rear.position.z=-release*3600;
 }
 return {set};
}

