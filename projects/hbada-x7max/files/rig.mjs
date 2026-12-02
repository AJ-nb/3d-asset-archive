import * as THREE from 'three';
import {attachCasters} from './caster-rig.mjs';

const specs=[
  ['lift','座高',80,'mm','沿气杆轴线上升 80 mm。经销商标注座高 470–550 mm，注明手测误差约 10–20 mm。'],
  ['swivel','座椅旋转',360,'°','围绕竖直气杆旋转一周，五星底座固定。'],
  ['headHeight','头枕高度',32,'mm','沿头枕导杆升高 32 mm。该演示行程来自模型可用空间，实物限位未知。'],
  ['headTilt','头枕仰角',7,'°','绕外露横轴向后转动 7°。该角度用于演示，实物限位未知。'],
  ['armHeight','扶手高度',44,'mm','左右扶手同步升高 44 mm。使用指南展示了调节动作，演示行程取自模型。'],
  ['lumbarReach','腰托前伸',14,'mm','沿两根外露承托导杆前伸 14 mm。实物传动、行程、响应时间和承载表现未经实测。'],
  ['footrest','抽拉脚托',1,'sequence','两根导轨先滑出 139 mm，然后绕横轴翻转 145° 至接近水平。实物限位未知。']
];
export const rigControls=Object.freeze(specs.map(([id,label,range,unit,description])=>
  Object.freeze({id,label,min:0,max:1,range,unit,description})));
const memo=new WeakMap();
const zero=Object.fromEntries(rigControls.map(({id})=>[id,0]));
const V=(x,y,z)=>new THREE.Vector3(x,y,z);
const rad=THREE.MathUtils.degToRad;
const smooth=t=>t*t*(3-2*t);
export const motionSequences=[
  {name:'X7_Lift_And_Reach',keys:[[0,{}],[1.6,{lift:1}],[3.2,{lift:1,armHeight:1,headHeight:1,headTilt:1,lumbarReach:1}],[4.5,{lift:1,armHeight:1,headHeight:1,headTilt:1,lumbarReach:1}],[6,{}]]},
  {name:'X7_Footrest_Deploy_Return',keys:[[0,{}],[2.8,{footrest:1}],[4,{footrest:1}],[6.8,{}]]},
  {name:'X7_Seat_Swivel',keys:[[0,{}],[1,{lift:.35}],[6,{lift:.35,swivel:1}],[7,{swivel:1}]]}
];

export function buildRig(chair){
  if(memo.has(chair))return memo.get(chair);
  chair.updateWorldMatrix(true,true);
  const requirePart=name=>{
    const part=chair.getObjectByName(name);
    if(!part)throw new Error('Missing chair component '+name);
    return part;
  };
  const direct=chair.children.slice();
  const bySuffix=end=>{
    const obj=direct.find(o=>o.name.endsWith(end));
    if(!obj)throw new Error('Missing assembly '+end);
    return obj;
  };
  const toChair=new THREE.Matrix4().copy(chair.matrixWorld).invert();
  function centre(mesh){
    return new THREE.Box3().setFromObject(mesh,true).getCenter(V(0,0,0)).applyMatrix4(toChair);
  }
  const pin=requirePart('footrest-hinge-pin-R');
  const foldCentre=pin.getWorldPosition(V(0,0,0)).applyMatrix4(toChair);foldCentre.x=0;
  const headCentre=requirePart('head-tilt-pivot').getWorldPosition(V(0,0,0)).applyMatrix4(toChair);
  const rail=requirePart('footrest-rail-R');
  const railMatrix=toChair.clone().multiply(rail.matrixWorld);
  const railDirection=V(0,1,0).transformDirection(railMatrix);
  const joints={};
  const anchorSets=new WeakMap();
  function joint(id,parent,p=V(0,0,0)){
    const node=new THREE.Group();
    node.name='X7_'+id;
    parent.add(node);parent.updateWorldMatrix(true,false);
    node.position.copy(parent.worldToLocal(p.clone().applyMatrix4(chair.matrixWorld)));
    node.updateWorldMatrix(true,false);joints[id]=node;
    return node;
  }
  // Keep the original authoring frame as a static adapter. This preserves a
  // mesh's complete affine transform even for a rotated shaft in a scaled
  // source assembly. The moving joint itself always has an orthonormal frame.
  function bind(node,part){
    const old=part.parent;
    let saved=anchorSets.get(node);
    if(!saved){saved=new Map();anchorSets.set(node,saved);}
    let frame=saved.get(old);
    if(!frame){
      old.updateWorldMatrix(true,false);node.updateWorldMatrix(true,false);
      frame=new THREE.Group();frame.name=node.name+'_adapter_'+saved.size;
      frame.matrix.copy(node.matrixWorld).invert().multiply(old.matrixWorld);
      frame.matrix.decompose(frame.position,frame.quaternion,frame.scale);
      const check=new THREE.Matrix4().compose(frame.position,frame.quaternion,frame.scale);
      if(check.elements.some((x,i)=>Math.abs(x-frame.matrix.elements[i])>1e-7))throw new Error('Non-TRS adapter '+frame.name);
      node.add(frame);saved.set(old,frame);
    }
    frame.add(part);part.updateWorldMatrix(true,true);
  }
  const lift=joint('lift',chair),swivel=joint('swivel',lift);
  const gas=bySuffix('/ Gas lift'), base=bySuffix('/ Five-star base');
  for(const part of direct)if(part!==gas&&part!==base)bind(swivel,part);
  for(const name of ['gas-lift-ram','gas-lift-top-socket'])bind(lift,requirePart(name));
  const head=bySuffix('/ Head restraint'), headHeight=joint('headHeight',swivel,headCentre);
  const headTilt=joint('headTilt',headHeight,headCentre);
  for(const obj of head.children.slice()){
    const tilts=/^head-(rear-molded-shell|fabric|edge-welt|rear-crossbar|bracket-stud)/.test(obj.name);
    bind(tilts?headTilt:headHeight,obj);
  }
  for(const side of ['L','R']){
    const upright=requirePart('arm-height-sleeve-'+side);
    const holder=requirePart('扶手 '+side+' / Armrest');
    const upper=joint('armHeight'+side,swivel,centre(upright));
    const parts=[];
    holder.traverse(obj=>{if(obj.isMesh&&!/^(curved-arm-crossmember|arm-carrier-cradle-stay|arm-base-socket|arm-height-ram)/.test(obj.name))parts.push(obj);});
    for(const part of parts) bind(upper,part);
  }
  const lumbar=joint('lumbarReach',swivel,V(0,477,-147));
  bind(lumbar,bySuffix('/ Lumbar'));
  for(const s of [-1,1])for(const prefix of ['lumbar-carrier-slider-','lumbar-carrier-end-'])bind(lumbar,requirePart(prefix+s));
  const lumbarAxis=V(0,21,100).normalize();
  const slide=joint('footSlide',swivel,foldCentre), fold=joint('footFold',slide,foldCentre);
  for(const part of bySuffix('/ Folded leg rest').children.slice()){
    if(/^footrest-(fold-hinge|folded-shell)/.test(part.name))bind(fold,part);
    else if(/^footrest-(transverse-front-bridge|rail-|hinge-pin)/.test(part.name))bind(slide,part);
  }
  const home=Object.fromEntries(Object.entries(joints).map(([id,n])=>[id,n.position.clone()]));
  const pose={...zero};
  function setPose(patch={}){
    for(const {id} of rigControls)if(Object.hasOwn(patch,id)&&!Number.isFinite(patch[id]))throw new TypeError('Pose value must be finite: '+id);
    for(const {id} of rigControls) if(Object.hasOwn(patch,id)){
      pose[id]=THREE.MathUtils.clamp(patch[id],0,1);
    }
    lift.position.copy(home.lift).y+=80*pose.lift;
    swivel.rotation.set(0,2*Math.PI*pose.swivel,0);
    headHeight.position.copy(home.headHeight).addScaledVector(V(0,1,-.06),32*pose.headHeight);
    headTilt.rotation.set(-rad(7)*pose.headTilt,0,0);
    for(const id of ['armHeightL','armHeightR']) joints[id].position.copy(home[id]).y+=44*pose.armHeight;
    lumbar.position.copy(home.lumbarReach).addScaledVector(lumbarAxis,14*pose.lumbarReach);
    const slideT=smooth(Math.min(1,pose.footrest/.48));
    const foldT=smooth(Math.max(0,(pose.footrest-.48)/.52));
    slide.position.copy(home.footSlide).addScaledVector(railDirection,139*slideT);
    fold.rotation.set(-rad(145)*foldT,0,0);
    chair.updateWorldMatrix(true,true);
    return {...pose};
  }
  const trackDefs=[
    ['lift','position'],['swivel','quaternion'],['headHeight','position'],['headTilt','quaternion'],
    ['armHeightL','position'],['armHeightR','position'],['lumbarReach','position'],['footSlide','position'],['footFold','quaternion']
  ];
  // Sample every animation against the same independent absolute pose solver
  // as the viewer. Dense rotation samples also retain the full 360° in glTF.
  function clip(name,keys){
    const duration=keys.at(-1)[0],count=Math.ceil(duration*48);
    const times=[],values=trackDefs.map(()=>[]);
    let segment=0;
    for(let i=0;i<=count;i++){
      const t=i*duration/count;times.push(t);
      while(segment<keys.length-2&&keys[segment+1][0]<t)segment++;
      const [ta,a]=keys[segment],[tb,b]=keys[segment+1];
      const u=smooth((t-ta)/(tb-ta)), p={};
      for(const {id} of rigControls)p[id]=THREE.MathUtils.lerp(a[id]??0,b[id]??0,u);
      setPose(p);
      trackDefs.forEach(([id,prop],index)=>values[index].push(...joints[id][prop].toArray()));
    }
    return new THREE.AnimationClip(name,duration,trackDefs.map(([id,prop],i)=>{
      const Type=prop==='quaternion'?THREE.QuaternionKeyframeTrack:THREE.VectorKeyframeTrack;
      return new Type(joints[id].name+'.'+prop,times,values[i]);
    })).optimize();
  }
  const clips=motionSequences.map(({name,keys})=>clip(name,keys));
  const casterRig=attachCasters(chair);
  clips.push(casterRig.clip);Object.assign(joints,casterRig.joints);
  const reset=()=>{casterRig.reset();return setPose(zero);};
  reset();
  const rig={controls:rigControls,setPose,getPose:()=>({...pose}),reset,joints,clips,casterRig};
  memo.set(chair,rig);return rig;
}
