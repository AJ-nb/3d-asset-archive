import * as T from 'three';
const p=(x,y,z)=>new T.Vector3(x,y,z);
function woven(){
 const n=128,buf=new Uint8Array(n*n*4);
 for(let j=0;j<n;j++)for(let i=0;i<n;i++){
  const rib=Math.cos((i+j)*Math.PI/3)*Math.cos((i-j)*Math.PI/7);
  const k=Math.round(118+26*rib+7*Math.cos(j*3.14159/2));
  buf.set([k,k,k,255],4*(j*n+i));
 }
 const tex=new T.DataTexture(buf,n,n,T.RGBAFormat);tex.wrapS=tex.wrapT=T.RepeatWrapping;
 tex.repeat.set(2,3);tex.generateMipmaps=true;tex.minFilter=T.LinearMipmapLinearFilter;tex.needsUpdate=true;return tex;
}
const weave=woven(),shell=new T.MeshStandardMaterial({color:'#324247',roughness:.81,metalness:.02,bumpMap:weave,bumpScale:.25});
const rubber=new T.MeshStandardMaterial({color:'#252f36',roughness:.57});
const seam=new T.MeshStandardMaterial({color:'#697176',roughness:.72});
const cuff=new T.MeshStandardMaterial({color:'#263239',roughness:.85,bumpMap:weave,bumpScale:.32});
function append(g,geo,mat){const o=new T.Mesh(geo,mat);o.castShadow=true;o.receiveShadow=true;g.add(o);return o;}
function digit(g,profile,body){
 const pts=profile.map(([x,y,z])=>p(x,y,z)),path=new T.CatmullRomCurve3(pts);
 const N=32,K=20,axes=path.computeFrenetFrames(N,false),pos=[],uv=[],idx=[];
 for(let i=0;i<=N;i++){
  const f=i/N*(profile.length-1),s=Math.min(Math.floor(f),profile.length-2);
  const rad=T.MathUtils.lerp(profile[s][3],profile[s+1][3],f-s);
  // Parameter and transported frame use the same arc-length mapping.
  const pt=path.getPointAt(i/N);
  for(let j=0;j<=K;j++){const a=j*2*Math.PI/K;
   const q=pt.clone().addScaledVector(axes.normals[i],rad*Math.cos(a)).addScaledVector(axes.binormals[i],rad*.85*Math.sin(a));pos.push(...q.toArray());uv.push(j/K,i/N);
   if(i<N&&j<K){const n=i*(K+1)+j;idx.push(n,n+1,n+K+1,n+1,n+K+2,n+K+1);}
  }
 }
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(idx);geo.computeVertexNormals();
 body.side=T.DoubleSide;append(g,geo,body);
}
function oval(g,loc,scale,mat,angles=[0,0,0]){
 const o=append(g,new T.SphereGeometry(1,28,18),mat);
 o.position.fromArray(loc);o.scale.fromArray(scale);o.rotation.set(...angles);return o;
}
function thread(g,coords,mat,radius=.4){append(g,new T.TubeGeometry(new T.CatmullRomCurve3(coords.map(a=>p(...a))),26,radius,6,false),mat);}
export function createGlove(grip=false){
 const g=new T.Group();g.name='Night operator | textile glove';
 digit(g,[[0,0,0,0],[-2,-.4,-1,4.7],[-7,-1,-3,7.6],[-14,-.8,-6,7.6],[-24,-1.8,-11,7.2],[-36,-9,-18,8.7],[-52,-19,-24,8.1],[-70,-28,-34,10],[-80,-32,-42,7.5]],shell);
 // Reinforced fingertip and the raised side seam follow the curved finger.
 oval(g,[-8,-.6,-2.7],[7.5,4.1,6],rubber,[0,-.35,0]);
 thread(g,[[-3,-1,-4.1],[-12,3,-9],[-24,3.2,-15],[-36,-3,-24],[-50,-10,-29],[-64,-19,-36]],seam,.45);
 oval(g,[-91,-40,-56],[30,16,28],shell,[.38,-.55,.52]);
 for(let i=0;i<3;i++){const z=-40-i*11,y=-35-i*2;
  if(grip){
   const tip=-4-i*6,spread=-13-i*12;
   digit(g,[[tip-2,-4,spread+1,1.5],[tip,0,spread,5.5],[tip-4,4,spread-2,6.6],[tip-12,6,spread-6,6.9],[-38,-8,spread-17,7.5],[-63,-25,spread-28,8.1],[-82,-35,spread-33,8.5]],shell);
  }else digit(g,[[-43,y+4,z-8,1.3],[-42,y+7,z-9,6.6],[-46,y+13,z-13,7.6],[-57,y+13,z-15,8.1],[-69,y+8,z-14,8.4],[-83,y,z-13,8.5]],rubber);
 }
 digit(g,[[-58,-35,-24,.7],[-53,-33,-25,7],[-56,-30,-33,7.3],[-69,-33,-42,8],[-83,-37,-48,10]],shell);
 oval(g,[-119,-59,-75],[34,16,25],cuff,[.36,-.58,.52]);
 const sleeve=[[-109,-54,-66,24],[-126,-62,-77,25],[-141,-73,-84,27]];
 sleeve.push(...(grip?[[-151,-81,-91,27]]:[[-181,-102,-110,32],[-215,-128,-140,34]]));
 digit(g,sleeve,cuff);
 return g;
}
