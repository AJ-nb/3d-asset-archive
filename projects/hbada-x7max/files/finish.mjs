import * as THREE from 'three';
import {yarnFinish} from './weave.mjs';

// One repeat represents 12 mm on the neutral part. Low-contrast roughness survives
// distant views through mip filtering. The textile keeps its own yarn UV layout.
const finishByName = [
  [/注塑外壳/, {roughness:.45, metalness:0, clearcoat:.10, clearcoatRoughness:.40, amplitude:.13}],
  [/防护罩/, {roughness:.57, metalness:0, amplitude:.10}],
  [/抛光铝/, {roughness:.19, metalness:.95, amplitude:.14, brushed:true}],
  [/珍珠银/, {roughness:.32, metalness:.77, amplitude:.20, brushed:true}],
  [/细纹软包|聚氨酯/, {roughness:.70, metalness:0, amplitude:.18}],
  [/色接缝|色包边/, {roughness:.66, metalness:0, amplitude:.11}]
];
function microtexture(amplitude,brushed){
  const size=128, data=new Uint8Array(size*size*4);
  let state=brushed?1997:9721;
  const random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
  for(let y=0;y<size;y++){
    const grain=random();
    for(let x=0;x<size;x++){
      const n=brushed?.73*grain+.27*random():.55*random()+.45*random();
      const green=Math.round(255*(1-amplitude+amplitude*n));
      data.set([255,green,255,255],4*(y*size+x));
    }
  }
  const texture=new THREE.DataTexture(data,size,size);
  texture.name=(brushed?'Satin linear grain':'Mould stipple')+' 12mm '+amplitude;
  texture.wrapS=texture.wrapT=THREE.RepeatWrapping;
  texture.generateMipmaps=true;texture.minFilter=THREE.LinearMipmapLinearFilter;
  texture.magFilter=THREE.LinearFilter;texture.anisotropy=8;texture.needsUpdate=true;
  return texture;
}
function metricUV(g){
  const p=g.getAttribute('position'), uv=new Float32Array(p.count*2);
  // Fixed oblique planar mapping has no discontinuity across separately authored
  // faces. Only fine roughness uses it, never displacement, lettering or embossing.
  for(let i=0;i<p.count;i++){
    const x=p.getX(i),y=p.getY(i),z=p.getZ(i);
    uv[i*2]=(x*.91+z*.415)/12;uv[i*2+1]=(y*.88+z*.43-x*.19)/12;
  }
  g.setAttribute('uv',new THREE.BufferAttribute(uv,2));
}
export function applyFinishes(root){
  const cache=new Map(), projected=new Set();
  function finish(source){
    if(cache.has(source))return cache.get(source);
    if(source.normalMap && source.map){const material=yarnFinish(source);cache.set(source,material);return material;}
    const recipe=finishByName.find(([name])=>name.test(source.name))?.[1];
    if(!recipe||source.map)return source;
    const {amplitude,brushed=false,...pbr}=recipe;
    const mat=new THREE.MeshPhysicalMaterial({name:source.name,color:source.color.clone(),...pbr});
    mat.roughnessMap=microtexture(amplitude,brushed);mat.metalnessMap=mat.roughnessMap;
    mat.userData={appearance:'Reference-based visual match; physical finish values estimated.',repeatMillimetres:12};
    cache.set(source,mat);return mat;
  }
  root.traverse(o=>{
    if(!o.isMesh)return;
    o.material=Array.isArray(o.material)?o.material.map(finish):finish(o.material);
    const mats=Array.isArray(o.material)?o.material:[o.material];
    if(mats.every(m=>m.roughnessMap&&!m.map)&&!projected.has(o.geometry)){
      metricUV(o.geometry);projected.add(o.geometry);
    }
    // Anisotropic filtering and a restrained normal amplitude preserve knit at oblique angles.

  });
  return root;
}



