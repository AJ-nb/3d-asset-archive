import * as THREE from 'three';
import {addMesh,rod,cord,cushion,plate,material,bearingSleeve} from './surfaces.mjs';

// Longitudinal casting. Stations follow the neutral side-packshot, with width
// and transverse crown estimated from the rear three-quarter photograph.
function sweptCasting(group,name,stations,mat){
  const path=new THREE.CatmullRomCurve3(stations.map(([y,z])=>new THREE.Vector3(0,y,z)),false,'catmullrom',.36);
  const shape=new THREE.CatmullRomCurve3(stations.map(([, ,width,halfDepth],i)=>new THREE.Vector3(width,halfDepth,i)),false,'catmullrom',.36);
  const pos=[],ix=[],n=48,m=80;
  const signPow=(x,p)=>Math.sign(x)*Math.abs(x)**p;
  for(let i=0;i<=m;i++){
    const p=path.getPoint(i/m),d=path.getTangent(i/m),cross=shape.getPoint(i/m);
    for(let j=0;j<n;j++){
      const a=j*2*Math.PI/n, u=signPow(Math.cos(a),.71), w=signPow(Math.sin(a),.73)*cross.y;
      pos.push(cross.x*u,p.y+d.z*w,p.z-d.y*w);
    }
  }
  for(let i=0;i<m;i++)for(let j=0;j<n;j++){
    const a=i*n+j,b=i*n+(j+1)%n;ix.push(a,b,b+n,a,b+n,a+n);
  }
  for(const ring of [0,m]){
    const p=path.getPoint(ring/m),base=ring*n,center=pos.length/3;pos.push(p.x,p.y,p.z);
    for(let j=0;j<n;j++){
      const a=base+j,b=base+(j+1)%n;
      ix.push(center,ring===0?b:a,ring===0?a:b);
    }
  }
  // At the rightmost ring vertex d(angle) × d(path) points toward +X.

  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(ix);g.computeVertexNormals();
  return addMesh(group,name,g,mat);
}

export function rearFrame(parent,k){
  const g=new THREE.Group();g.name='铝合金背杆及伸缩组件 / Back carrier';parent.add(g);
  const alloy=material('背杆 · 缎面铝合金','#a9a9a5',.26,.74);
  const casting=[
    [318,80,58,8],[314,60,83,11],[302,-5,96,14],[299,-75,106,16],[304,-130,114,20],
    [325,-178,117,22],[367,-224,118,26],[417,-248,107,27],[475,-266,95,24],
    [546,-274,84,20],[617,-277,74,16],[688,-279,65,13],[767,-279.5,56,11],
    [791,-279,50,9],[799,-277,46,5]
  ];
  sweptCasting(g,'spine-swept-alloy-casting',casting,alloy);
  const rearPanel=[[-22,-194],[-40,-187],[-47,-160],[-54,105],[-51,164],[-41,189],[-23,194],[24,194],[46,184],[53,160],[53,102],[47,-158],[38,-185],[20,-194]];
  const panelMap=(x,y,t)=>[x,744+y,-248-.015*y+.00072*x*x-t];
  cushion(g,'spine-telescoping-cover',rearPanel,panelMap,[[0,-6],[.74,-6],[.95,-3],[1,1],[.99,6],[.94,10],[.74,13],[0,14]],k.porcelain);
  for(const s of [-1,1]){
    const light=[[s*80,548,-276],[s*73,608,-281],[s*63,692,-285],[s*55,757,-286],[s*51,783,-286],[s*45,797,-283],[s*24,800,-285],[s*2,800,-286]];
    cord(g,'spine-light-guide-'+s,light,2.3,k.strip);
    // Short parallel links and dampers are visible through the side opening.
    rod(g,'upper-link-polished-stem-'+s,[s*37,634,-201],[s*37,757,-232],5.5,5.5,k.chrome);
    rod(g,'back-support-damper-'+s,[s*37,696,-217],[s*37,749,-230],11,10,k.charcoal);
    rod(g,'damper-lower-sleeve-'+s,[s*37,634,-201],[s*37,669,-209],11,10,k.charcoal);
    for(const [j,y,z] of [[0,634,-201],[1,756,-232],[2,511,-215]]){
      rod(g,'frame-link-pivot-'+s+'-'+j,[s*30,y,z],[s*44,y,z],8,8,k.satin,24);
    }
    cord(g,'lower-back-transfer-link-'+s,[[s*37,511,-215],[s*37,549,-232],[s*37,589,-236],[s*37,690,-232]],4.3,k.charcoal);
    rod(g,'upper-damper-mount-'+s,[s*37,756,-232],[s*35,763,-251],9,10,k.satin);
    rod(g,'transfer-link-upper-pivot-'+s,[s*37,687,-232],[s*37,696,-155.5],7,9,k.charcoal);
    rod(g,'lower-damper-eye-mount-'+s,[s*37,634,-201],[s*37,634,-167.7],9,11,k.satin);
    rod(g,'transfer-link-lower-pivot-'+s,[s*37,511,-215],[s*36,468,-208],8,12,k.charcoal);
    bearingSleeve(g,'lumbar-carrier-housing-'+s,[s*36,456,-247],[s*36,477,-147],23,24,14,k.porcelain);
    rod(g,'lumbar-carrier-slider-'+s,[s*36,470.49,-178],[s*36,484.77,-110],13,13,k.chrome);
    rod(g,'lumbar-carrier-end-'+s,[s*36,485,-123],[s*36,505,-134],17,17,k.porcelain);
    rod(g,'underseat-stay-'+s,[s*78,319,-130],[s*78,383,-62],16,17,k.satin);
    rod(g,'underseat-stay-bearing-'+s,[s*67,344,-107],[s*87,344,-107],11,11,k.charcoal);
    rod(g,'shoulder-frame-connection-'+s,[s*22,880,-251],[s*22,890,-192],12,14,k.porcelain);
  }
  rod(g,'cast-root-pivot',[-85,326,40],[85,326,40],19,19,k.satin);
}


