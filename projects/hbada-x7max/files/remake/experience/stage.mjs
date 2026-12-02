import * as T from 'three';
import {createPaperStorm} from './paperstorm.mjs';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {buildChair} from '../../model.mjs';
import {buildRig} from '../../rig.mjs';

export function makeStage(){
 const view=document.querySelector('#viewport'),canvas=view.querySelector('canvas'),tag=document.querySelector('#tag');
 const renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.65));
 renderer.outputColorSpace=T.SRGBColorSpace;renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.02;
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
 const scene=new T.Scene();scene.fog=new T.FogExp2(0x181619,.00015);
 const camera=new T.PerspectiveCamera(34,1,5,13000);
 const env=new RoomEnvironment(),gen=new T.PMREMGenerator(renderer),texture=gen.fromScene(env,.04);
 scene.environment=texture.texture;scene.environmentIntensity=.51;env.dispose();gen.dispose();
 const chair=buildChair(),rig=buildRig(chair);scene.add(chair);
 let chairMeshCount=0;
 chair.traverse(o=>{if(o.isMesh){chairMeshCount++;o.castShadow=o.receiveShadow=true;}});
 const light=(c,v,p)=>{const l=new T.DirectionalLight(c,v);l.position.set(...p);l.target.position.set(0,550,0);scene.add(l,l.target);return l;};
 const key=light(0xfff2df,2.45,[-1250,2000,1480]),rim=light(0xff705e,1.8,[900,1450,-880]);
 const fill=light(0xcddff2,.64,[1200,850,1100]);
 key.castShadow=true;key.shadow.mapSize.set(1024,1024);Object.assign(key.shadow.camera,{left:-1000,right:1050,top:1230,bottom:-830,near:15,far:4900});key.shadow.normalBias=1.05;key.shadow.bias=-.00018;
 scene.add(new T.HemisphereLight(0xc3d8e6,0x665c54,.4));
 const mesh=(g,m,x,y,z,group=scene)=>{const o=new T.Mesh(g,m);o.position.set(x,y,z);group.add(o);return o;};
 const standard=(col,rough=.6,metal=.1)=>new T.MeshStandardMaterial({color:col,roughness:rough,metalness:metal});
 const accent=new T.MeshBasicMaterial({color:0xe7654f,toneMapped:false});
 const pale=new T.MeshBasicMaterial({color:0x989287,toneMapped:false});
 const graphite=standard(0x292829,.64,.27), charcoal=standard(0x17191a,.69,.18);
 const floor=mesh(new T.PlaneGeometry(21000,21000),standard(0x282a2b,.58,.24),0,-38,0);floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;
 const plinth=mesh(new T.CylinderGeometry(790,803,36,144),standard(0x353b3b,.43,.39),0,-20,0);plinth.receiveShadow=true;
 const disc=mesh(new T.CircleGeometry(787,144),standard(0x383c3d,.49,.25),0,-1.55,0);disc.rotation.x=-Math.PI/2;disc.receiveShadow=true;
 function ring(radius,thick,start,len,mat,y){
  const r=mesh(new T.RingGeometry(radius-thick,radius,150,1,start,len),mat,0,y,0);r.rotation.x=-Math.PI/2;return r;
 }
 ring(770,1.8,0,Math.PI*2,pale,-1.25);
 for(let k=0;k<3;k++)ring(780,4,k*2*Math.PI/3,1.45,accent,-1.15);
 const marks=new T.InstancedMesh(new T.BoxGeometry(1.8,.45,14),pale,72),dummy=new T.Object3D();
 for(let i=0;i<72;i++){const a=i*Math.PI/36;dummy.position.set(757*Math.sin(a),-1.15,757*Math.cos(a));dummy.rotation.y=a;dummy.scale.z=i%6===0?1:.42;dummy.updateMatrix();marks.setMatrixAt(i,dummy.matrix);}scene.add(marks);
 const swatch=document.createElement('canvas');swatch.width=swatch.height=128;const c=swatch.getContext('2d'),g=c.createRadialGradient(64,64,0,64,64,63);g.addColorStop(0,'rgba(0,0,0,.8)');g.addColorStop(.6,'rgba(0,0,0,.46)');g.addColorStop(1,'rgba(0,0,0,0)');c.fillStyle=g;c.fillRect(0,0,128,128);
 const shadowMat=new T.MeshBasicMaterial({map:new T.CanvasTexture(swatch),transparent:true,depthWrite:false,opacity:.63});
 function shadow(w,h,x,z){const o=mesh(new T.PlaneGeometry(w,h),shadowMat,x,-.9,z);o.rotation.x=-Math.PI/2;}
 shadow(790,800,0,0);for(let i=0;i<5;i++){let a=i*Math.PI*.4;shadow(96,110,306*Math.sin(a),306*Math.cos(a));}
 const wallM=standard(0x363235,.62,.22);
 for(let i=0;i<27;i++){
  const a=i*2*Math.PI/27;
  const wall=mesh(new T.BoxGeometry(655,4100,95),i%4===0?graphite:wallM,2800*Math.sin(a),1225,2800*Math.cos(a));wall.rotation.y=a;
  if(i%3!==0)continue;
  const grp=new T.Group();grp.position.set(2730*Math.sin(a),850,2730*Math.cos(a));grp.rotation.y=a;scene.add(grp);
  const outer=mesh(new T.BoxGeometry(34,2590,34),charcoal,0,0,0,grp);
  const line=mesh(new T.BoxGeometry(9,2440,42),accent,0,0,0,grp);
  outer.rotation.z=line.rotation.z=-.12;
 }
 const backplate=mesh(new T.CylinderGeometry(2270,2270,25,120,1,true),graphite,0,1700,0);backplate.material.side=T.DoubleSide;
 const paperstorm=createPaperStorm(scene);
 const btn=chair.getObjectByName('arm-command-key-2'),lumbar=chair.getObjectByName('lumbar-center-fabric')||rig.joints.lumbarReach;
 const shell=chair.getObjectByName('footrest-folded-shell'); const hotspots=new Map(); for(const o of [btn,lumbar,shell]){o.geometry.computeBoundingBox();const loc=o.geometry.boundingBox.getCenter(new T.Vector3());if(o===shell)loc.x=125;hotspots.set(o,loc);} const homeButton=btn.position.clone();
 const reduced=matchMedia('(prefers-reduced-motion:reduce)').matches;
 const v=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
 const focus=v(),camTarget=v(),look=v(),offset=v(),point=v(),tmp=v(),project=v(),warm=new T.Color(0xeb7359),cool=new T.Color(0xa4dbbf);
 let lastPos=-1,lastFold=-1,previous=-1,started=performance.now(),last=started,first=true,blend=0,phase='intro',pos=0,fold=0,hold=0,sceneNo=0,ratio=1;
 let oldH=0,oldW=0,ashift=0,tilt=0,zoom=2800;
 const clamp=T.MathUtils.clamp;
 function updateScene(data){phase=data.phase;sceneNo=data.scene;pos=data.lumbar;fold=data.foot;hold=data.hold;}
 function render(now){
  const dim=view.getBoundingClientRect();if(!dim.width||!dim.height)return;
  if(oldW!==dim.width||oldH!==dim.height){oldW=dim.width;oldH=dim.height;renderer.setSize(dim.width,dim.height,false);camera.aspect=dim.width/dim.height;camera.updateProjectionMatrix();}
  const dt=Math.min(.12,(now-last)/1000);last=now;
  const mobile=innerWidth<=780;
  if(previous!==sceneNo){started=now;previous=sceneNo;}
  const age=(now-started)/1000;
  const ease=first||reduced?1:1-Math.exp(-dt*5.5);
  ratio+=((sceneNo>=2?1:0)-ratio)*ease;
  accent.color.copy(warm).lerp(cool,ratio);rim.color.copy(accent.color);
  scene.fog.color.set(0x201b1c).lerp(new T.Color(0x1c2927),ratio);scene.background=scene.fog.color;
  if(phase==='button'){btn.position.copy(homeButton);btn.position.x-=.65*hold;}else btn.position.copy(homeButton);
  if(pos!==lastPos||fold!==lastFold){rig.setPose({lumbarReach:pos,footrest:fold});lastPos=pos;lastFold=fold;}
  let yaw=36,pitch=6,dist=mobile?2450:2460,label='',marker=null;
  const slide=mobile?0:-65;
  camTarget.set(0,mobile?530:525,25);
  const drift=reduced?0:Math.sin(now*.0003);
  if(phase==='intro'){yaw=36+drift*4;pitch=9;dist=mobile?2490:2460;}
  if(phase==='button'){
   btn.getWorldPosition(camTarget);yaw=-33;pitch=18;dist=mobile?980:880;marker=btn;label='按住 3 秒';
  }
  if(phase==='lumbar'){camTarget.set(0,590,-55);yaw=mobile?-22:-28;pitch=8;dist=mobile?1480:1390;marker=lumbar;label='向右拖动 →';}
  if(phase==='slide'||phase==='fold'){camTarget.set(0,365,145);yaw=68+fold*9;pitch=7;dist=mobile?1710:1730;marker=shell;label=phase==='slide'?'← 向左拉出':'↑ 向上翻起';}
  if(phase==='send'||phase==='done'){yaw=(phase==='done'?44:38)+drift*2.6;pitch=9;dist=mobile?2570:2590;camTarget.set(0,520,75);}
  camTarget.x+=slide;
  if(first){ashift=yaw;tilt=pitch;zoom=dist;look.copy(camTarget);}
  ashift+=(yaw-ashift)*ease;tilt+=(pitch-tilt)*ease;zoom+=(dist-zoom)*ease;look.lerp(camTarget,ease);
  const a=ashift*Math.PI/180,b=tilt*Math.PI/180;
  offset.set(Math.sin(a)*Math.cos(b),Math.sin(b),Math.cos(a)*Math.cos(b)).multiplyScalar(zoom);
  camera.position.copy(look).add(offset);camera.lookAt(look);camera.updateMatrixWorld();
  const paperFrame=phase==='done'?360+Math.min(96,age*24):(age*13)%(mobile?48:72); const paperShot=phase==='intro'?'alarm':(phase==='done'&&age<4?'clear':'none');
  paperstorm(camera,reduced?'none':paperShot,paperFrame,mobile?'tall':'wide');renderer.render(scene,camera);
  if(marker){marker.localToWorld(project.copy(hotspots.get(marker)));project.project(camera);const px=(project.x*.5+.5)*dim.width,py=(-project.y*.5+.5)*dim.height;
   const inside=project.z>-1&&project.z<1&&px>4&&px<dim.width-(mobile?90:120)&&py>19&&py<dim.height-16;
   tag.style.left=(px-19)+'px';tag.style.top=(py-21)+'px';const show=inside&&(reduced||age>.34);tag.style.opacity=show?'1':'0';tag.style.pointerEvents=show?'auto':'none';tag.lastElementChild.textContent=label;
  }else{tag.style.opacity='0';tag.style.pointerEvents='none';}
  first=false;
 }
 function readPose(){return {foldAngle:rig.joints.footFold.rotation.x,rail:rig.joints.footSlide.position.toArray(),lumbar:rig.joints.lumbarReach.position.toArray(),meshes:chairMeshCount,renderedTriangles:renderer.info.render.triangles};}
 return {updateScene,render,readPose};
}
