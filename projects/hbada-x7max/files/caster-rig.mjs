import * as THREE from 'three';

const point=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z);
const right=point(1,0,0), up=point(0,1,0), tau=Math.PI*2;
const relative=(parent,child)=>parent.matrixWorld.clone().invert().multiply(child.matrixWorld);
const localCentre=(parent,mesh)=>{
  if(!mesh.geometry.boundingBox)mesh.geometry.computeBoundingBox();
  return mesh.geometry.boundingBox.getCenter(point()).applyMatrix4(relative(parent,mesh));
};
function group(parent,name,position=point()){
  const g=new THREE.Group();g.name=name;g.position.copy(position);parent.add(g);return g;
}
// Angle increases about the wheel's positive axle. The current tread vertex
// stays fixed on the floor until the adjacent facet lands. This matches the
// actual polygonal tyre, including its small axle-height excursion.
export function polygonRoll(radius,facets,angle){
  const sector=tau/facets, index=Math.floor(angle/sector+.5), local=angle-index*sector;
  return {advance:2*index*radius*Math.sin(sector/2)+radius*Math.sin(local),heave:radius*(Math.cos(local)-1)};
}
function easeTime(fraction){
  let lo=0,hi=1;
  for(let i=0;i<40;i++){const m=(lo+hi)/2;if(m*m*(3-2*m)<fraction)lo=m;else hi=m;}
  return (lo+hi)/2;
}
function measureWheel(caster,tyre,axle,axis){
  const matrix=relative(caster,tyre),p=tyre.geometry.attributes.position;
  const samples=[],v=point(),d=point(),radial=point();
  let radius=0,minX=Infinity,maxX=-Infinity;
  for(let i=0;i<p.count;i++){
    v.fromBufferAttribute(p,i).applyMatrix4(matrix);d.copy(v).sub(axle);
    const x=d.dot(axis);radial.copy(d).addScaledVector(axis,-x);
    radius=Math.max(radius,radial.length());minX=Math.min(minX,x);maxX=Math.max(maxX,x);
    samples.push({index:i,r:radial.length(),angle:Math.atan2(radial.z,radial.y)});
  }
  const rim=new Map();
  for(const sample of samples)if(sample.r>=radius-.00002){
    const azimuth=((sample.angle%tau)+tau)%tau,key=Math.round(azimuth*1e5);
    if(!rim.has(key))rim.set(key,sample.index);
  }
  const neutralLow=Math.min(...[...rim.values()].map(i=>v.fromBufferAttribute(p,i).applyMatrix4(matrix).y));
  return {radius:axle.y-neutralLow,measuredMaxRadius:radius,facets:rim.size,rimVertices:[...rim.values()],hub:axle.clone().addScaledVector(axis,(minX+maxX)/2)};
}

export function attachCasters(chair){
  chair.updateWorldMatrix(true,true);
  const original=chair.children.slice(),travel=group(chair,'X7_groundTravel');
  original.forEach(part=>travel.add(part));
  const joints={groundTravel:travel},casters=[];
  for(let i=1;i<=5;i++){
    const caster=chair.getObjectByName('swivel-caster-'+i),collar=chair.getObjectByName('swivel-collar-'+i),axle=chair.getObjectByName('caster-axle-'+i);
    chair.updateWorldMatrix(true,true);
    const pivot=localCentre(caster,collar),axleCentre=localCentre(caster,axle);
    const axis=point(0,1,0).transformDirection(relative(caster,axle));
    if(axis.dot(right)<0)axis.negate();
    if(axis.distanceTo(right)>1e-5)throw new Error('Unexpected wheel axle '+i);
    const worldForward=axis.clone().cross(up).transformDirection(relative(chair,caster));
    const alignedYaw=-Math.atan2(worldForward.x,worldForward.z);
    const steer=group(caster,'X7_casterSteer'+i,pivot);
    const mount=group(steer,'X7_casterMount'+i,pivot.clone().negate());
    mount.add(chair.getObjectByName('caster-fork-'+i),axle);
    joints['casterSteer'+i]=steer;
    const wheels=[];
    for(const side of ['inner','outer']){
      const suffix=i+'-'+side, tyre=chair.getObjectByName('silent-tyre-'+suffix);
      const specs=measureWheel(caster,tyre,axleCentre,axis);
      const id='casterWheel'+i+(side==='inner'?'L':'R'),spin=group(mount,'X7_'+id,specs.hub);
      const wheelFrame=group(spin,'X7_wheelMount'+i+side,specs.hub.clone().negate());
      wheelFrame.add(tyre,chair.getObjectByName('caster-hubcap-'+suffix),chair.getObjectByName('caster-hub-inner-face-'+suffix));
      wheels.push({...specs,tyre,spin});joints[id]=spin;
    }
    casters.push({steer,alignedYaw,wheels,axle,collar,axis,trail:Math.hypot(axleCentre.x-pivot.x,axleCentre.z-pivot.z)});
  }
  const allWheels=casters.flatMap(c=>c.wheels),{radius,facets}=allWheels[0];
  if(allWheels.some(w=>w.facets!==facets||Math.abs(w.radius-radius)>.00001||Math.abs(w.measuredMaxRadius-radius)>.00001))
    throw new Error('The twin tyres do not share a common polygonal rolling profile');
  const revolutions=2,duration=3.5,subdivisions=24,count=revolutions*facets*subdivisions;
  const times=[],positions=[],rotations=[],q=new THREE.Quaternion();
  for(let i=0;i<=count;i++){
    const fraction=i/count,phi=revolutions*tau*fraction,{advance,heave}=polygonRoll(radius,facets,phi);
    times.push(i===0?0:i===count?duration:duration*easeTime(fraction));
    positions.push(0,heave,advance);rotations.push(...q.setFromAxisAngle(right,phi).toArray());
  }
  const tracks=[new THREE.VectorKeyframeTrack(travel.name+'.position',times,positions)];
  for(const c of casters){
    // Start in a straight-running preset. The authored neutral fork headings
    // are retained outside this clip; no lateral scrub from a standstill turn.
    const aligned=q.setFromAxisAngle(up,c.alignedYaw).toArray();
    tracks.push(new THREE.QuaternionKeyframeTrack(c.steer.name+'.quaternion',[0,duration],[...aligned,...aligned]));
    for(const w of c.wheels)tracks.push(new THREE.QuaternionKeyframeTrack(w.spin.name+'.quaternion',times,rotations));
  }
  const clip=new THREE.AnimationClip('X7_Ground_Roll',duration,tracks);
  const reset=()=>{
    travel.position.set(0,0,0);
    for(const c of casters){c.steer.quaternion.identity();for(const w of c.wheels)w.spin.quaternion.identity();}
    chair.updateWorldMatrix(true,true);
  };
  reset();
  return {joints,casters,clip,reset,radius,facets,revolutions,subdivisions};
}
