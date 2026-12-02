import * as THREE from 'three';
import {addMesh, material, rod} from './surfaces.mjs';

function assembly(parent, name) {
  const result = new THREE.Group();
  result.name = name;
  parent.add(result);
  return result;
}

const signedPower = (x, exponent) => Math.sign(x) * Math.abs(x) ** exponent;

// Swept sections use common samples, welded end fans, and no coplanar cap seams.
// Each array of stations describes one casting, grip, seal or tyre.
function solid(parent, name, stations, map, mat, sides = 32, capAxes = null) {
  const points = [], indices = [];
  for (const station of stations) {
    for (let j = 0; j < sides; j++) {
      const a = 2 * Math.PI * j / sides;
      points.push(...map(station, Math.cos(a), Math.sin(a)));
    }
  }
  for (let row = 0; row < stations.length - 1; row++) {
    for (let j = 0; j < sides; j++) {
      const p = row * sides + j, q = row * sides + (j + 1) % sides;
      indices.push(p,q,q+sides, p,q+sides,p+sides);
    }
  }
  for (const [row, reverse] of [[0,true],[stations.length-1,false]]) {
    const start = row * sides;
    if (capAxes) {
      const outline=Array.from({length:sides},(_,i)=>{
        const vertex=(start+i)*3;
        return new THREE.Vector2(points[vertex+capAxes[0]],points[vertex+capAxes[1]]);
      });
      const positive=!THREE.ShapeUtils.isClockWise(outline);
      for(const [i,j,h] of THREE.ShapeUtils.triangulateShape(outline,[])){
        const turn=(outline[j].x-outline[i].x)*(outline[h].y-outline[i].y)
          -(outline[j].y-outline[i].y)*(outline[h].x-outline[i].x);
        const swap=(turn>0)!==positive ? !reverse : reverse;
        indices.push(start+i,start+(swap?h:j),start+(swap?j:h));
      }
      continue;
    }
    const centerIndex = points.length / 3, sum = [0,0,0];
    for (let j=0; j<sides; j++) for (let k=0; k<3; k++) sum[k] += points[3*(start+j)+k];
    points.push(...sum.map(x => x/sides));
    for (let j=0; j<sides; j++) {
      const p = start+j, q = start+(j+1)%sides;
      indices.push(centerIndex, reverse ? q:p, reverse ? p:q);
    }
  }
  // Reflected stations or switched sweep axes can change the winding.
  // Positive signed volume chooses the outward side consistently for both mirrors.
  let volume = 0;
  for (let i=0; i<indices.length; i+=3) {
    const a=indices[i]*3, b=indices[i+1]*3, c=indices[i+2]*3;
    volume += points[a]*(points[b+1]*points[c+2]-points[b+2]*points[c+1])
      +points[a+1]*(points[b+2]*points[c]-points[b]*points[c+2])
      +points[a+2]*(points[b]*points[c+1]-points[b+1]*points[c]);
  }
  if (volume<0) for (let i=0; i<indices.length; i+=3) [indices[i+1],indices[i+2]]=[indices[i+2],indices[i+1]];
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(points,3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return addMesh(parent,name,geometry,mat);
}

function vertical(parent,name,stations,mat,exponent=.66) {
  return solid(parent,name,stations,([height,x,z,rx,rz],c,s)=>
    [x+rx*signedPower(c,exponent),height,z+rz*signedPower(s,exponent)],mat);
}

// A continuous outer wall, two annular ends and an open bore. The through-
// holes allow the shaft and guides to telescope without solid-on-solid overlap.
function boredGuide(parent,name,stations,profile,axis,mat) {
  const n=40, vertices=[], faces=[];
  const rings=[...stations.map(s=>[s,false]),...[...stations].reverse().map(s=>[s,true])];
  for(const [s,inside] of rings) for(let j=0;j<n;j++) {
    const a=j*2*Math.PI/n, c=Math.cos(a), d=Math.sin(a);
    const [ax,cy,cz,rx,rz,bx,bz,p,innerU=cy,innerV=cz]=profile(s);
    const u=inside?innerU+bx*c:cy+rx*signedPower(c,p), v=inside?innerV+bz*d:cz+rz*signedPower(d,p);
    vertices.push(...(axis==='y'?[u,ax,v]:[u,v,ax]));
  }
  for(let i=0;i<rings.length;i++)for(let j=0;j<n;j++){
    const next=(i+1)%rings.length, a=i*n+j, b=i*n+(j+1)%n, c=next*n+(j+1)%n,d=next*n+j;
    if(axis==='y') faces.push(a,d,c,a,c,b); else faces.push(a,b,c,a,c,d);
  }
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));g.setIndex(faces);g.computeVertexNormals();
  return addMesh(parent,name,g,mat);
}

// When seen from the front the spokes present a broad vertical facet, with a small upper radius.
function starAndLift(root, k) {
  const base=assembly(root,'五星椅脚和脚轮 / Five-star base');
  vertical(base,'tilt-column-polished-hub',[
    [90,0,0,29,29],[92,0,0,32,32],[135,0,0,36,36],
    [146,0,0,32,32],[151,0,0,26.4,26.4]
  ],k.chrome,1);
  for (let i=0; i<5; i++) {
    const label=String(i+1);
    const leg=assembly(base,'leg-and-caster-'+label);
    const yaw=i*2*Math.PI/5;
    leg.rotation.y=yaw;
    solid(leg,'tapered-alloy-spoke-'+label,[
      [14,117,24,18],[38,124,27,19],[64,122,25,19],[105,116,21.7,16.3],
      [191,101.4,15.5,13.5],[268,87.7,11.2,12.6],[304,82.3,10.3,12.8],
      [312,81.6,10.1,12.7],[315,80.3,8.4,11]
    ],([z,y,w,h],c,s)=>[w*signedPower(c,.30),y+h*signedPower(s,.30),z],k.chrome,24);
    const caster=assembly(leg,'swivel-caster-'+label);
    caster.position.z=307;
    caster.rotation.y=[1.09,.24,1.14,1.00,.74][i]-yaw;
    vertical(caster,'swivel-collar-'+label,[[57,0,0,9,9],[60,0,0,11.6,11.6],[73,0,0,11.6,11.6],[76,0,0,9,9]],k.satin,1);
    vertical(caster,'caster-fork-'+label,[[24,0,-7,8,9],[33,0,-6,9,15],[52,0,-3,8.8,17],[64,0,0,8,12]],k.satin);
    rod(caster,'caster-axle-'+label,[-18,28,-9],[18,28,-9],5.6,5.6,k.chrome,16);
    for (const side of [-1,1]) {
      const tag=label+(side<0?'-inner':'-outer');
      const wheelX=15.4*side;
      const ring=(pair,c,s)=>[wheelX+pair[0]*side,28+pair[1]*c,-9+pair[1]*s];
      solid(caster,'silent-tyre-'+tag,[[-6.3,23],[-6,26.1],[-4.1,27.7],[-2,28],[2.5,28],[4.8,27.45],[6.1,25.7],[6.1,23.3]],ring,k.tyre,40);
      solid(caster,'caster-hubcap-'+tag,[[5.7,21],[6.1,23.8],[6.5,23.8],[7,23.1],[7.35,22.1],[8.0,16],[8.25,8],[8.3,2]],ring,k.porcelain,40);
      solid(caster,'caster-hub-inner-face-'+tag,[[-6.65,20.5],[-6.3,22.0],[-5.9,22.3]],ring,k.porcelain,32);
    }
  }
  const lift=assembly(root,'气压升降柱 / Gas lift');
  const liftProfile=([y,r,b])=>[y,0,0,r,r,b,b,1];
  boredGuide(lift,'gas-lift-barrel',[[58,21,14.5],[60,22.8,14.5],[150,22.8,14.5],[214,23.8,14.5],[218,23.4,14.5]],liftProfile,'y',k.chrome);
  boredGuide(lift,'gas-lift-wiper',[[218,23.4,14.1],[221,24.1,14.1],[227,22.5,14.1]],liftProfile,'y',k.charcoal);
  vertical(lift,'gas-lift-ram',[[99,0,0,13.6,13.6],[251,0,0,13.6,13.6]],k.chrome,1);
  vertical(lift,'gas-lift-top-socket',[[235,0,0,17,17],[240,0,0,21,21],[249,0,0,26,26],[269,0,0,29,29]],k.charcoal,1);
}

function undercarriage(root,k) {
  const group=assembly(root,'座下机构 / Seat mechanism');
  const belly=material('座下防护罩 · 深灰','#757572',.59,.16);
  // Side reference: short flat underside around the gas socket and an inclined
  // front edge that rises towards the runner under the front half of the pan.
  vertical(group,'tilt-cradle-core',[
    [245,0,34,52,66],[247,0,34,65,77],[251,0,38,78,95],[261,0,46,93,120],
    [269,0,49,101,132]
  ],belly,.48);
  const pan=root.getObjectByName('seat-lower-shell');
  const down=new THREE.Raycaster(),upward=new THREE.Vector3(0,1,0);
  const cover=solid(group,'equipment-cover',[
    [269,0,49,101,132],[275,0,50,109,143],[295,0,54,120,151],
    [326,0,54,139,156],[350,0,54,139,156],[384,0,54,139,156],[424,0,54,139,156],
    ...[.96,.92,.84,.76,.68,.60,.52,.44,.36,.28,.20,.12,.05].map(r=>[424.5,0,54,139*r,156*r])
  ],([y,cx,cz,rx,rz],c,s)=>{
    const x=cx+rx*signedPower(c,.50), z=cz+rz*signedPower(s,.50);
    down.set(new THREE.Vector3(x,200,z),upward);
    const hit=down.intersectObject(pan,false)[0];
    const shellHeight=hit?Math.min(424.5,hit.point.y-8):424.5;
    const lane=THREE.MathUtils.smoothstep(Math.abs(x),67,79)*(1-THREE.MathUtils.smoothstep(Math.abs(x),113,131));
    const ceiling=THREE.MathUtils.lerp(shellHeight,306-.045*z,lane);
    return [x,y-Math.max(0,y-285)*(424.5-ceiling)/(424.5-285),z];
  },k.porcelain,144);
  vertical(group,'service-panel',[[244.5,0,38,48,57],[246.2,0,38,54,64],[249.7,0,38,61,72]],k.edge,.55);
  for(const s of [-1,1]) {
    const tag=s<0?'L':'R';
    for(const z of [8,65]) {
      rod(group,'underside-fastener-'+tag+'-'+z,[s*39,244.5,z],[s*39,248,z],3.4,3.8,k.charcoal,18);
    }
    const shell=root.getObjectByName('seat-lower-shell');
    for(const z of [-29,164]){
      const x=s*67, floor=new THREE.Raycaster(new THREE.Vector3(x,320,z),new THREE.Vector3(0,1,0)).intersectObject(shell,false)[0];
      if(!floor) throw new Error('Seat mechanism mount misses shell');
      const top=new THREE.Raycaster(new THREE.Vector3(x,500,z),new THREE.Vector3(0,-1,0)).intersectObject(cover,false)[0];
      if(!top) throw new Error('Seat mechanism mount misses cover');
      rod(group,'pan-isolation-mount-'+tag+'-'+z,[x,top.point.y-1,z],[x,floor.point.y+1,z],10.5,9,k.edge,24);
    }
  }
  rod(group,'recline-dial-spindle',[-68,320,12],[-124,311,14],7,7,k.satin);
  rod(group,'recline-force-dial',[-112,314,13],[-151,307,16],15,17.6,k.porcelain);
  rod(group,'recline-dial-rounded-face',[-150,307.2,16],[-153,306.6,16.3],17.3,16,k.skin);
  seatSideControls(root,group,k);
}

function seatSideControls(root,group,k) {
  // Use the actual shell at the control location to avoid unsupported floating paddles.
  const shell=root.getObjectByName('seat-lower-shell');
  shell.updateWorldMatrix(true,false);
  const seatBounds=new THREE.Box3().setFromObject(shell);
  const seatShiftY=seatBounds.max.y-494.4611;
  const seatShiftZ=(seatBounds.min.z+seatBounds.max.z)/2-24.8008;
  const ray=new THREE.Raycaster();
  const surface=new Map();
  function distance(y,z,side) {
    const key=side+':'+y.toFixed(3)+':'+z.toFixed(3);
    if (surface.has(key)) return surface.get(key);
    ray.set(new THREE.Vector3(350*side,y,z),new THREE.Vector3(-side,0,0));
    const hit=ray.intersectObject(shell,false)[0];
    if (!hit) throw new Error('Seat control outside the seat shell at '+key);
    const x=side*hit.point.x;
    surface.set(key,x);
    return x;
  }
  function switchPlate(name,side,z0,y0,halfLength,halfHeight,profile,mat) {
    y0+=seatShiftY;
    z0+=seatShiftZ;
    const centerX=distance(y0,z0,side);
    return solid(group,name,profile,([scale,offset],c,s)=>{
      const z=z0+halfLength*signedPower(c,.68)*scale;
      const y=y0+halfHeight*signedPower(s,.63)*scale;
      // Saddle follows the compound-curved shell. The top surface sits more upright.
      const native=distance(y,z,side);
      const face=Math.max(native,centerX+.30*(y-y0));
      const x=offset<=0?native+offset:face+offset;
      return [side*x,y,z];
    },mat,36);
  }
  switchPlate('seat-large-rocker-gasket',1,88,462,58,15.6,[[.92,-3],[1,-.2],[.99,2.0]],k.edge);
  switchPlate('seat-large-rocker-body',1,88,462,57.4,15.1,[[.98,-1],[1,2],[.95,7.5],[.88,10.4]],k.porcelain);
  switchPlate('seat-rocker-lower-finger-recess',1,90,453.5,35.5,2.5,[[.88,6],[1,8.7],[.89,10.2]],k.edge);
  switchPlate('seat-opposite-switch-surround',-1,53,459,44,8.4,[[.95,-3],[1,.3],[.98,1.6]],k.edge);
  switchPlate('seat-height-lever',-1,70,459,25,5.6,[[.91,-1],[1,2],[.96,6.8],[.91,8.4]],k.satin);
  switchPlate('seat-tilt-lock-lever',-1,28,459.3,12.6,4.4,[[.92,-1],[1,2],[.95,5.2]],k.chrome);
}

function arms(root,k) {
  for(const side of [-1,1]) {
    const tag=side<0?'L':'R', group=assembly(root,'扶手 '+tag+' / Armrest');
    // Fixed upright pose, registered to the front and three-quarter photographs.
    group.position.set(15*side,20.8,113);
    group.scale.y=.904;
    // The arm folds backwards and inward to the lower spine casting. It is visible
    // from the side as a horizontal alloy blade below the rear of the seat pan.
    solid(group,'curved-arm-crossmember-'+tag,[
      [48,328,-190,12,20],[79,326,-192,15,27],[119,324,-182,15,30],
      [157,324,-159,14.5,31],[188,327,-129,14,31],[215,334,-98,13.9,29],
      [235,345,-72,13.5,27],[246,358,-50,14.0,25],[252,376,-35,15,23.5],
      [255,398,-29,15,23],[256,418,-28,14,22],[257,428,-28,13,21]
    ],([x,y,z,h,d],c,s)=>{
      const reach=THREE.MathUtils.smoothstep(x,90,253);
      return [side*x,y-60*reach+h*signedPower(c,.55),z-48*(1-reach)+d*signedPower(s,.55)];
    },k.satin);
    rod(group,'arm-carrier-cradle-stay-'+tag,[side*80,334,-218],[side*73,386,-181],8.5,10,k.satin);
    const pillar=assembly(group,'arm-upright-assembly-'+tag);
    pillar.position.y=-60;
    vertical(pillar,'arm-base-socket-'+tag,[
      [395,side*253,-28,13.2,16],[401,side*255,-28,16,21],[422,side*256,-28,17.2,22.2],[429,side*256,-28,17,22],[432,side*256,-28,16,21]
    ],k.satin);
    vertical(pillar,'arm-height-ram-'+tag,[[425,side*258,-25,11.8,15.5],[536,side*258,-25,11.8,15.5]],k.chrome,1);
    const armBore=([y,x,z,w,d])=>[y,x,z,w,d,12.7,16.3,.66];
    boredGuide(pillar,'arm-height-wiper-'+tag,[[431,side*258,-25,15.7,20.3],[434,side*258,-25,15.8,20.7]],armBore,'y',k.edge);
    boredGuide(pillar,'arm-height-sleeve-'+tag,[
      [434,side*258,-25,14.6,20],[439,side*258,-25,16.4,21.4],[514,side*258,-21,17.5,22],
      [547,side*258,-19,18.3,24.5],
      [591,side*260,-12,20,24.4],[617,side*261,-10,23.8,26.3],[629,side*261,-9,23.6,26.2],
      [635,side*261,-9,20.2,24],[637,side*261,-9,14,20]
    ],([y,x,z,w,d])=>{
      const rise=THREE.MathUtils.smoothstep(y,547,617);
      return [y,x,z,w,d,12.8,16.6,.66,THREE.MathUtils.lerp(side*258,x,rise),THREE.MathUtils.lerp(-25,z,rise)];
    },'y',k.porcelain);
    vertical(pillar,'arm-upper-hinge-collar-'+tag,[[634,side*261,-9,16,19],[636,side*261,-9,18,21],[643,side*261,-8,17,20]],k.satin);
    solid(group,'arm-polished-tilt-knuckle-'+tag,[
      [637,-9,14,15],[644,-8,18,18],[653,-4,17,20],[663,5,15.3,23],
      [675,22,15.3,23.5],[681,31,17,22],[685,34,18,19]
    ],([y,z,w,d],c,s)=>[side*261+w*signedPower(c,.74),y-60+.98*(y-637),z+.70*(y-637)+d*signedPower(s,.65)],k.satin);
    const padZ=z=>1.20*z+40;
    const pad=(stations,mat,name)=>solid(group,name+'-'+tag,stations,([z,y,w,h],c,s)=>{
      const ring=signedPower(s,.49), aftDrop=Math.max(0,25-z)*.085;
      const under=name==='arm-pad-underplate'?-9:h*(ring-1)*.60;
      return [side*(261+.018*z)+w*signedPower(c,.79),y-aftDrop+h*ring+under,padZ(z)];
    },mat,32);
    pad([[-93,684,8,3],[-89,684,21,5],[-79,684,31,6.1],[-58,684,38,6],[-23,685,40,6],[37,686,39,6],[73,686,35,6],[105,685,31,5.6],[124,683,22,5],[134,681,8,2.2]],k.edge,'arm-pad-underplate');
    pad([[-98,695,7,3],[-95,695,17,7],[-89,695.8,27,9.2],[-76,696.8,36.8,10.3],[-52,698.4,42.4,10.6],[-16,699.3,43.5,10.3],[34,699.6,43,10.1],[74,699,40,10.5],[104,697.8,37.6,10.7],[122,695.9,32,10.1],[135,692.9,22,8.8],[140,689.3,6,4.5]],k.skin,'arm-soft-touch-pad');
    // The official usage guide shows the illuminated control row on the inboard
    // rim of the seated user's left arm. The opposite upper pad is visually plain.
    if (side===1) {
      for(const [index,z] of [-1,12,25,38,51].entries()) {
        const x=261+.018*z-(z<25?43.4:43.0-(z-34)*.065);
        const y=692.8-Math.max(0,25-z)*.085;
        rod(group,'arm-command-key-'+index,[x+.7,y,padZ(z)],[x-.45,y,padZ(z)],2.5,2.5,k.edge,16);
        rod(group,'arm-command-indicator-'+index,[x-.1,y,padZ(z)],[x-.60,y,padZ(z)],1.9,1.9,k.porcelain,16);
      }
    }
    rod(group,'arm-tilt-pivot-'+tag,[side*244,620.5,17.4],[side*278,620.5,17.4],4.7,4.7,k.chrome,20);
    rod(pillar,'arm-height-release-'+tag,[side*279,620,-11],[side*283,620,-11],6.1,6.1,k.satin,20);
  }
}

function footrest(root,k) {
  const group=assembly(root,'折叠脚托 / Folded leg rest');
  group.position.z=57;
  const shell=root.getObjectByName('seat-lower-shell');
  shell.updateWorldMatrix(true,false);
  const probe=new THREE.Raycaster();
  function underside(z){
    probe.set(new THREE.Vector3(96,140,z+group.position.z),new THREE.Vector3(0,1,0));
    const hit=probe.intersectObject(shell,false)[0];
    if (!hit) throw new Error('Footrest rail falls outside seat underside at '+z);
    return hit.point.y;
  }
  // The rail and its moulded guides hug the underside of the pan. The axis is
  // straight along the travel, while each mounting rib meets the curved shell.
  const rearZ=-48, frontZ=257, rearY=underside(rearZ)-25, frontY=underside(205)-31;
  const railY=z=>THREE.MathUtils.lerp(rearY,frontY,(z-rearZ)/(frontZ-rearZ));
  solid(group,'footrest-transverse-front-bridge',[
    [-110,6.5,6],[-107,10.5,10],[-100,12.1,11.5],[100,12.1,11.5],[107,10.5,10],[110,6.5,6]
  ],([x,h,d],c,s)=>[x,frontY+h*signedPower(c,.60),frontZ+d*signedPower(s,.59)],k.porcelain);
  for(const side of [-1,1]) {
    const tag=side<0?'L':'R';
    const rearMount=underside(rearZ);
    boredGuide(group,'footrest-guide-rear-bracket-'+tag,[
      [rearZ-28,14.4,10.5],[rearZ-24,15.2,11.8],[rearZ+25,15.2,11.8],[rearZ+28,14.4,10.5]
    ],([z,w,h])=>[z,side*96,railY(z),w,h,8.2,8.3,.6],'z',k.porcelain);
    vertical(group,'footrest-rear-mount-'+tag,[
      [rearY+10,side*96,rearZ,13.8,22],[rearY+13,side*96,rearZ,15,26],
      [rearMount+2,side*96,rearZ,16.3,26]
    ],k.porcelain,.55);
    rod(group,'footrest-rail-'+tag,[side*96,railY(-80),-80],[side*96,frontY,frontZ],7.4,7.4,k.chrome);
    boredGuide(group,'footrest-slide-housing-'+tag,[
      [82,12,10],[92,14.5,12.8],[183,15.5,13.5],[230,15.5,13.5],[258,13,11.5]
    ],([z,w,h])=>[z,side*96,railY(z),w,h,8.2,8.3,.60],'z',k.porcelain);
    const frontMount=underside(194);
    vertical(group,'footrest-front-mount-'+tag,[
      [railY(194)+11,side*96,194,13.7,21],[railY(194)+14,side*96,194,15.3,25],
      [frontMount+6,side*96,194,15.4,25]
    ],k.porcelain,.55);
    // The hinge descends and swings forward to the rolled upper edge of the rest.
    solid(group,'footrest-fold-hinge-'+tag,[
      [283,278,11,10],[293,279,13,12],[302,277,13,14],
      [(302+frontY)/2,271,13.4,14],[frontY-3,265,13.8,14.5],[frontY+4,259,13,14.2],
      [frontY+9,257,9.5,10.5]
    ],([y,z,w,d],c,s)=>[side*96+w*signedPower(c,.65),y,z+d*signedPower(s,.65)],k.porcelain);
    rod(group,'footrest-hinge-pin-'+tag,[side*82,frontY+1,263],[side*110,frontY+1,263],4.8,4.8,k.satin,20);
  }
  // Unobstructed black side picture supplies this rolled lip, changing slope,
  // and rounded lower return. Coordinates below are in its 800 px native image.
  const boundary=[
    [186,561],[193,558],[201,560],[205,566],[207,577],[214,587],[229,596],
    [251,607],[275,618],[290,623],[299,625],[305,629],[306,632],[303,640],
    [297,646],[291,649],[284,650],[276,648],[256,641],[234,631],[213,621],
    [196,611],[187,603],[182,593],[181,581],[182,570]
  ];
  const contour=new THREE.SplineCurve(boundary.concat([boundary[0]]).map(([u,v])=>new THREE.Vector2(u,v)));
  const middle=[[193,562],[194,577],[202,592],[221,605],[244,616],[270,628],[299,636]]
    .map(([u,v])=>new THREE.Vector2(u,v));
  function midPoint(q){
    let nearest=middle[0], best=Infinity;
    for(let i=1;i<middle.length;i++){
      const a=middle[i-1], b=middle[i], delta=b.clone().sub(a);
      const t=THREE.MathUtils.clamp(q.clone().sub(a).dot(delta)/delta.lengthSq(),0,1);
      const candidate=a.clone().addScaledVector(delta,t), d=candidate.distanceToSquared(q);
      if(d<best){nearest=candidate;best=d;}
    }
    return nearest;
  }
  // Even at the outside edge of the cushion, the lateral cap follows its full
  // bent profile. Only the small corner radii and the local thickness taper.
  const widths=[
    [-184,.80,.30],[-182.5,.85,.60],[-178,.91,.86],[-166,.97,.98],[-146,.996,1],
    [-105,1,1],[0,1,1],[105,1,1],[146,.996,1],[166,.97,.98],[178,.91,.86],
    [182.5,.85,.60],[184,.80,.30]
  ];
  solid(group,'footrest-folded-shell',widths,([x,length,thickness],c,s)=>{
    const t=(Math.atan2(s,c)/(2*Math.PI)+1)%1;
    const profile=contour.getPoint(t),mid=midPoint(profile);
    const q=mid.clone().lerp(profile,thickness);
    // Height/axis registration of the 800 px side view, before the local rail offset.
    const pixelsPerMm=.61062;
    const y=(742-604+length*(604-q.y))/pixelsPerMm;
    const z=(400-241+length*(241-q.x))/pixelsPerMm-group.position.z-4*(x/184)**2;
    return [x,y,z];
  },k.porcelain,64,[1,2]);
}

export function buildHardware(root,kit) {
  const materials={...kit,tyre:material('浅灰聚氨酯轮面','#a8a69f',.73)};
  starAndLift(root,materials);
  undercarriage(root,materials);
  arms(root,materials);
  footrest(root,materials);
}
