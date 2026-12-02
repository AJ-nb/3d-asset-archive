import * as T from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {buildChair} from '../../model.mjs';
import {buildRig} from '../../rig.mjs';
import {makeDeck} from './deck.mjs';
import {createGlove} from './glove.mjs';
import {makeOperator} from './operator.mjs';
import {createPaperStorm} from '../experience/paperstorm.mjs';

const canvas=document.querySelector('canvas'), renderer=new T.WebGLRenderer({canvas,alpha:window.X7_RENDER_PASSES===true,antialias:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});
renderer.setPixelRatio(1);renderer.outputColorSpace=T.SRGBColorSpace;renderer.toneMapping=T.ACESFilmicToneMapping;
renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
const scene=new T.Scene(),cam=new T.PerspectiveCamera(35,16/9,3,18000);
scene.background=new T.Color('#08111a');scene.fog=new T.FogExp2('#101b22',.00022);
const env=new RoomEnvironment(),pm=new T.PMREMGenerator(renderer);scene.environment=pm.fromScene(env,.035).texture;env.dispose();pm.dispose();
const chair=buildChair(),rig=buildRig(chair),glove=createGlove();scene.add(chair,glove);
const deck=makeDeck(scene);
const updatePaper=createPaperStorm(scene),footGlove=createGlove(true);scene.add(footGlove);
const dressOperator=makeOperator(scene,footGlove);
const point=(color,intense,d,xyz)=>{const l=new T.PointLight(color,intense,d,2);l.position.fromArray(xyz);scene.add(l);return l;};
function ray(col,i,p){const l=new T.DirectionalLight(col,i);l.position.fromArray(p);l.target.position.set(0,490,30);scene.add(l,l.target);return l;}
const key=ray('#e8fbff',2.3,[-830,1620,1090]),rim=ray('#66f5e1',2.9,[850,1240,-1160]),fill=ray('#ffe8c6',.38,[930,650,1000]);
key.castShadow=true;key.shadow.mapSize.set(2048,2048);
Object.assign(key.shadow.camera,{left:-1320,right:1340,top:1460,bottom:-1170,near:150,far:5000});key.shadow.bias=-.00016;key.shadow.normalBias=.70;
const hemi=new T.HemisphereLight('#b7cfda','#63736c',.31);scene.add(hemi);
const practical=point('#ff3d29',390000,3600,[-765,980,30]);
const wash=point('#5cffcd',0,1530,[430,825,60]);
const status=point('#71f7d5',0,135,[210,660,115]);
const beamGroup=new T.Group();scene.add(beamGroup);
function beam(pos,aim,radius,alpha){
 const start=new T.Vector3(...pos),end=new T.Vector3(...aim),dir=start.clone().sub(end),height=dir.length();
 const mat=new T.ShaderMaterial({uniforms:{power:{value:alpha}},vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:'varying vec2 v;uniform float power;void main(){float k=pow(max(.0,1.-abs(v.x-.5)*2.),2.)*sin(3.14159*v.y)*power;gl_FragColor=vec4(.23,.83,.73,k);}',transparent:true,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending});
 const o=new T.Mesh(new T.CylinderGeometry(4,radius,height,40,1,true),mat);o.position.copy(start).add(end).multiplyScalar(.5);
 o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),dir.normalize());beamGroup.add(o);
}
beam([-1250,2030,-1660],[-400,-120,-740],320,.057);
beam([1450,2080,-1610],[350,-210,-640],372,.07);
const skies={cold:new T.Color('#081822'),hot:new T.Color('#240f1c')};
const skyMix={value:0};
const atmosphere=new T.Mesh(new T.SphereGeometry(10100,36,24),new T.ShaderMaterial({
 side:T.BackSide,depthWrite:false,uniforms:{sync:skyMix},
 vertexShader:'varying vec3 rayW;void main(){rayW=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:'varying vec3 rayW;uniform float sync;void main(){vec3 d=normalize(rayW);float h=exp(-pow((d.y-.055)*4.0,2.));float cone=pow(max(0.,dot(d,normalize(vec3(-.60,.22,-.89)))),8.);float band=exp(-pow((d.y+d.x*.11-.12)*9.,2.))*(.55+.45*sin(d.x*7.));vec3 cold=vec3(.0018,.008,.015)+vec3(.006,.031,.039)*h+vec3(.011,.092,.079)*cone+vec3(.004,.022,.019)*band;vec3 hot=vec3(.013,.003,.010)+vec3(.082,.007,.012)*h+vec3(.1,.01,.004)*cone;gl_FragColor=vec4(mix(hot,cold,sync),1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}'
}));atmosphere.renderOrder=-4;scene.add(atmosphere);
const spot=new T.SpotLight(0xd5ffeb,5600000,5500,.51,.69,2);spot.position.set(-660,2190,425);spot.target.position.set(5,0,0);scene.add(spot,spot.target);
const uScan={value:1100},uPower={value:0};
for(const part of ['lumbar-center-fabric','lumbar-wing-L-front','lumbar-wing-R-front']){
 const object=chair.getObjectByName(part),src=object.material,mat=src.clone();object.material=mat;
 mat.onBeforeCompile=s=>{
  s.uniforms.scanY=uScan;s.uniforms.scanPower=uPower;
  s.vertexShader='varying vec3 scanWorld;\n'+s.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\nscanWorld=(modelMatrix*vec4(transformed,1.)).xyz;');
  s.fragmentShader='uniform float scanY,scanPower;varying vec3 scanWorld;\n'+s.fragmentShader.replace('#include <opaque_fragment>','float yd=(scanWorld.y+sin(scanWorld.x*.009)*4.-scanY);float stripe=exp(-yd*yd/680.);float fringe=exp(-yd*yd/40.);outgoingLight+=vec3(.015,.46,.31)*(stripe*.64+fringe*.8)*scanPower;\n#include <opaque_fragment>');
 };
}
const labels={key:'arm-command-indicator-2',lumbarL:'lumbar-wing-L-front',lumbarCenter:'lumbar-center-fabric',lumbarR:'lumbar-wing-R-front',foot:'footrest-folded-shell'};
const anchors=Object.fromEntries(Object.entries(labels).map(([id,label])=>{const o=chair.getObjectByName(label);o.geometry.computeBoundingBox();return [id,{o,p:o.geometry.boundingBox.getCenter(new T.Vector3())}];}));
const shell=anchors.foot.o;
rig.setPose({footrest:1});chair.updateMatrixWorld(true);
let best=Infinity,gripLocal;
for(let i=0;i<shell.geometry.attributes.position.count;i++){
 const p=new T.Vector3().fromBufferAttribute(shell.geometry.attributes.position,i),q=shell.localToWorld(p.clone());
 const score=q.distanceToSquared(new T.Vector3(185,361,640));if(score<best){best=score;gripLocal=p;}
}
anchors.grip={o:shell,p:gripLocal};rig.reset();
const indicator=[];for(let k=0;k<5;k++){const o=chair.getObjectByName('arm-command-indicator-'+k);o.material=o.material.clone();o.material.emissive.set('#48f9c9');indicator.push(o);}
const keyAt=()=>anchors.key.o.localToWorld(anchors.key.p.clone());
const cap=T.MathUtils.clamp,lerp=T.MathUtils.lerp,rad=T.MathUtils.degToRad;
const smooth=x=>{x=cap(x,0,1);return x*x*(3-2*x);};
const step=(s,e,x)=>smooth((x-s)/(e-s));
const tracks={wide:[['alarm',0,72],['key',72,144],['lumbar',144,240],['foot',240,360],['clear',360,456],['hero',456,576]],
 tall:[['alarm',0,48],['key',48,120],['lumbar',120,180],['foot',180,240],['hero',240,288]]};
const neutral={lift:0,headHeight:0,armHeight:0,footrest:0,swivel:0,headTilt:0,lumbarReach:0};
function setCamera(yaw,pitch,d,look,shiftX,shiftY,fov,roll,w,h){
 const a=rad(yaw),b=rad(pitch),target=new T.Vector3(...look);cam.position.copy(target).add(new T.Vector3(Math.sin(a)*Math.cos(b),Math.sin(b),Math.cos(a)*Math.cos(b)).multiplyScalar(d));
 cam.up.set(0,1,0);cam.lookAt(target);cam.rotateZ(rad(roll));cam.fov=fov;cam.aspect=w/h;
 cam.setViewOffset(w,h,-shiftX*w,-shiftY*h,w,h);cam.updateProjectionMatrix();cam.updateMatrixWorld();
}
let recentSize=[];
function frame(i,fmt,w,h,draw=true){
 const vertical=fmt==='tall',t=i/24,[id,a,b]=tracks[fmt].find(([_,a,b])=>a<=i&&i<b)||tracks[fmt].at(-1),u=step(a,b,i);
 const sync=vertical?120:144,railStart=vertical?184:248,railEnd=vertical?208:294,flipStart=vertical?218:312,flipEnd=vertical?231:339;
 const morph=i<railStart?0:i<railEnd?.48*(i-railStart)/(railEnd-railStart):i<flipStart?.48:i<flipEnd?.48+.52*(i-flipStart)/(flipEnd-flipStart):1;
 const lumbar=step(vertical?124:152,vertical?151:198,i);
 const phase=id==='key'?step(a,b,i):i>=sync?1:0,green=i>=sync;
 skyMix.value=green?1:0;
 const clear=id==='clear'?step(366,447,i):id==='hero'?1:0;
 rig.setPose({...neutral,lumbarReach:lumbar,footrest:morph});
 chair.updateMatrixWorld(true);
 const btn=keyAt();
 const grip=shell.localToWorld(gripLocal.clone());
 const arrival=1-step(railStart-8,railStart,i),withdraw=step(flipEnd+1,flipEnd+(vertical?7:15),i);
 footGlove.visible=id==='foot'&&withdraw<.985;
 footGlove.position.copy(grip).addScaledVector(new T.Vector3(165,91,460),arrival+withdraw);
 footGlove.quaternion.setFromUnitVectors(new T.Vector3(-.79,-.40,-.46).normalize(),new T.Vector3(.58,.29,.76).normalize());
 dressOperator(footGlove.visible);
 glove.visible=id==='key';glove.position.copy(btn).add(new T.Vector3(-.3,-.4,-.34));
 // The finger is already touching on the first key frame. A sub-millimetre
 // contact load and soft breathing imperceptibly change the grip on the hold.
 if(glove.visible){glove.position.x+=.42*step(a,a+5,i);glove.rotation.y=.007*Math.sin(u*Math.PI);glove.rotation.z=.009*Math.sin(u*Math.PI);}
 indicator.forEach((o,k)=>{o.material.emissiveIntensity=id==='key'?.10+step(k*.16,k*.16+.13,phase)*.83:green?.35:.03;});
 uScan.value=lerp(495,670,step(vertical?124:149,vertical?163:210,i));uPower.value=id==='lumbar'?1.1:0;
 const showHero=id==='hero'||id==='clear';deck.set(t,green,clear,showHero,id,vertical?12:24);
 beamGroup.visible=showHero;spot.intensity=showHero?3700000:0;
 scene.background.copy(green?skies.cold:skies.hot);scene.fog.color.copy(scene.background);
 scene.fog.density=showHero?.000175:.00022;
 scene.environmentIntensity=id==='alarm'?.25:id==='key'?.42:.48;
 practical.intensity=id==='alarm'?690000*(.83+.17*Math.cos(t*4)):id==='key'?205000*(1-phase):17000;
 key.color.set(green?'#ecfff7':id==='alarm'?'#c4dcfa':'#f0ddd0');
 rim.color.set(green?'#5ceacf':'#ff4836');fill.color.set(green?'#badbe7':'#fc866c');
 key.intensity=id==='alarm'?1.53:id==='hero'?2.63:2.04;rim.intensity=id==='alarm'?3.35:2.41;fill.intensity=.22;
 status.position.copy(btn).add(new T.Vector3(-28,6,5));status.intensity=id==='key'?200+phase*490:0;
 wash.intensity=id==='lumbar'?330000*(.5+.5*Math.sin(u*Math.PI)):showHero?195000:26000;
 renderer.toneMappingExposure=id==='alarm'?1.06:id==='key'?1.02:1.03;hemi.intensity=id==='alarm'?.24:.33;
 let yaw,pitch,d,target,sx=0,sy=0,fov=32,roll=0;
 if(id==='alarm'){
  yaw=vertical?lerp(-18,-4,u):lerp(-19,-4,u);pitch=lerp(2,5,u);
  d=vertical?lerp(2380,2570,u):lerp(2930,2570,u);fov=vertical?43:38;
  target=vertical?[-112,591,-80]:[-305,558,-24];sx=vertical?.01:.105;sy=vertical?.075:.025;roll=lerp(-2.2,.1,u);
 }else if(id==='key'){
  yaw=vertical?lerp(-54,-45,u):lerp(-51,-43,u);pitch=lerp(10,5,u);d=vertical?lerp(313,293,u):lerp(254,222,u);fov=vertical?31:29;
  target=btn.toArray();sx=vertical?.03:.165;sy=vertical?.043:.06;roll=lerp(1.6,-.4,u);
 }else if(id==='lumbar'){
  yaw=vertical?lerp(18,-9,u):lerp(23,-12,u);pitch=lerp(7,4,u);
  d=vertical?lerp(1745,1820,u):lerp(1000,1080,u);fov=vertical?36:31;
  target=[0,605,-39];sx=vertical?0:.14;sy=vertical?.058:-.022;
 }else if(id==='foot'){
  yaw=vertical?lerp(71,83,u):lerp(71,86,u);pitch=lerp(6.2,2.8,u);
  d=vertical?lerp(2170,2290,u):lerp(1230,1360,u);fov=vertical?34:32;
  target=[125,vertical?357:295,grip.z*.73-8];sx=vertical?.038:.18;sy=vertical?.055:.045;
 }else if(id==='clear'){
  yaw=lerp(-46,31,u);pitch=lerp(15,5.2,u);d=lerp(1780,2740,u);target=[0,lerp(503,545,u),6];sx=lerp(.07,.135,u);sy=.027;
  fov=lerp(43,33,u);roll=lerp(-3.4,0,u);
 }else{
  const s=vertical?step(240,261,i):step(456,528,i);
  yaw=vertical?lerp(41,33,s):lerp(48,33,s);pitch=lerp(4,7,s);d=vertical?lerp(3100,3150,s):lerp(2520,2610,s);
  target=[0,vertical?552:540,vertical?60:21];sx=vertical?.125:.177;sy=vertical?.012:.004;fov=vertical?34:30;
 }
 setCamera(yaw,pitch,d,target,sx,sy,fov,roll,w,h);
 atmosphere.position.copy(cam.position);
 if(draw)updatePaper(cam,id,i,fmt);
 if(draw){if(recentSize[0]!==w||recentSize[1]!==h){renderer.setSize(w,h,false);recentSize=[w,h];}renderer.render(scene,cam);}
 const info={frame:i,t,shot:id};
 for(const [label,{o,p}] of Object.entries(anchors)){
  const q=o.localToWorld(p.clone()).project(cam);info[label]={x:+((q.x+1)/2).toFixed(5),y:+((1-q.y)/2).toFixed(5),visible:q.z>=-1&&q.z<=1&&Math.abs(q.x)<=1&&Math.abs(q.y)<=1};
 }
 info.footrest=+morph.toFixed(4);info.lumbarReach=+lumbar.toFixed(4);info.hold=+(id==='key'?phase:0).toFixed(4);
 return info;
}
const gl=renderer.getContext(),debug=gl.getExtension('WEBGL_debug_renderer_info');
function chairBounds(){
 const projected=new T.Vector3(),matrix=new T.Matrix4();
 let x0=1,y0=1,x1=0,y1=0;
 chair.traverse(o=>{if(!o.isMesh)return;matrix.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse).multiply(o.matrixWorld);
 const pos=o.geometry.getAttribute('position');for(let i=0;i<pos.count;i++){
  projected.fromBufferAttribute(pos,i).applyMatrix4(matrix);
  const x=(projected.x+1)/2,y=(1-projected.y)/2;
  x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);
 }});
 return {left:x0,top:y0,right:1-x1,bottom:1-y1};
}
window.stageTake={canvas,frame,chairBounds,device:debug?gl.getParameter(debug.UNMASKED_RENDERER_WEBGL):'WebGL2',tracks};
if(window.X7_VERIFY_MOTION){
 const rest=rig.joints.footSlide.position.clone(),tip=new T.Vector3();
 function tipAt(hand){
  const skin=hand.children[0];tip.fromBufferAttribute(skin.geometry.getAttribute('position'),0);
  return skin.localToWorld(tip);
 }
 window.stageTake.mechanism=function(){
  return {slide:rig.joints.footSlide.position.distanceTo(rest),fold:T.MathUtils.radToDeg(rig.joints.footFold.rotation.x),
   footContact:tipAt(footGlove).distanceTo(shell.localToWorld(gripLocal.clone())),
   keyCenter:tipAt(glove).distanceTo(keyAt())};
 };
}
if(window.X7_RENDER_PASSES){
 const receiver=new T.Mesh(new T.PlaneGeometry(14000,14000),new T.ShadowMaterial({color:'#172122',opacity:.39}));
 receiver.rotation.x=-Math.PI/2;receiver.position.y=-.7;receiver.receiveShadow=true;receiver.visible=false;scene.add(receiver);
 const invisible=new T.MeshBasicMaterial({colorWrite:false,depthWrite:false});
 window.stageTake.pass=function(kind,width,height){
  frame(270,'tall',width,height,false);
  const visibility=scene.children.map(o=>o.visible),bg=scene.background;
  for(const o of scene.children){if(o!==chair&&!o.isLight)o.visible=false;}
  scene.background=null;renderer.setClearColor(0x000000,0);receiver.visible=kind==='shadow';
  const restore=[];
  if(receiver.visible)chair.traverse(o=>{if(o.isMesh){restore.push([o,o.material]);o.material=invisible;}});
  renderer.setSize(width,height,false);
  let result=canvas;
  if(receiver.visible){
   const center=key.position.clone(),samples=192,groupSize=24;
   result=document.createElement('canvas');result.width=width;result.height=height;
   const tile=document.createElement('canvas');tile.width=width;tile.height=height;
   const layer=tile.getContext('2d');layer.globalCompositeOperation='lighter';layer.globalAlpha=1/groupSize;
   const ctx=result.getContext('2d');ctx.globalCompositeOperation='lighter';ctx.globalAlpha=groupSize/samples;
   for(let j=0;j<samples;j++){
    const radius=Math.sqrt((j+.5)/samples),angle=j*2.39996323;
    key.position.copy(center);key.position.x+=radius*Math.cos(angle)*650;key.position.z+=radius*Math.sin(angle)*520;
    renderer.render(scene,cam);layer.drawImage(canvas,0,0);
    if((j+1)%groupSize===0){ctx.drawImage(tile,0,0);layer.clearRect(0,0,width,height);}
   }
   key.position.copy(center);
  }else renderer.render(scene,cam);
  for(const [o,mat] of restore)o.material=mat;
  scene.children.forEach((o,i)=>{o.visible=visibility[i];});scene.background=bg;
  return result.toDataURL('image/png').split(',')[1];
 };
}

