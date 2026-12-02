import {bendGeometry} from './bent-plate.mjs';
import * as THREE from 'three';

export const v = (x, y, z) => new THREE.Vector3(x, y, z);
export const material = (name, color, roughness=0.55, metalness=0) =>
  new THREE.MeshStandardMaterial({ name, color, roughness, metalness });

export function addMesh(group,name,geometry,mat){
  const mesh = new THREE.Mesh(geometry,mat);
  mesh.name=name; mesh.castShadow=true; mesh.receiveShadow=true; group.add(mesh); return mesh;
}
export function rod(group,name,a,b,r1,r2,mat,segments=32){
  const p=v(...a), q=v(...b), axis=q.clone().sub(p);
  const mesh=addMesh(group,name,new THREE.CylinderGeometry(r2,r1,axis.length(),segments),mat);
  mesh.position.copy(p).lerp(q,.5); mesh.quaternion.setFromUnitVectors(v(0,1,0),axis.normalize()); return mesh;
}

export function bearingSleeve(group,name,a,b,outerA,outerB,bore,mat){
  const p=v(...a),q=v(...b),axis=q.clone().sub(p),length=axis.length(),n=40;
  const vertices=[],indices=[];
  for(const [height,radius] of [[0,outerA],[length,outerB],[length,bore],[0,bore]]){
    for(let i=0;i<n;i++)vertices.push(radius*Math.cos(i*2*Math.PI/n),height,radius*Math.sin(i*2*Math.PI/n));
  }
  for(let r=0;r<4;r++)for(let i=0;i<n;i++){
    const j=(i+1)%n,k=(r+1)%4,m=r*n+i,o=r*n+j,t=k*n+j,u=k*n+i;
    indices.push(m,u,t,m,t,o);
  }
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));g.setIndex(indices);g.computeVertexNormals();
  const mesh=addMesh(group,name,g,mat);mesh.position.copy(p);mesh.quaternion.setFromUnitVectors(v(0,1,0),axis.normalize());return mesh;
}
export function roundedContour(points,count=96){
  let spaced=new THREE.CatmullRomCurve3(points.map(([x,y])=>v(x,y,0)),true,'centripetal').getSpacedPoints(count);
  spaced.pop(); if(THREE.ShapeUtils.isClockWise(spaced))spaced.reverse(); return spaced;
}

// A rounded, closed pad with its own back, rolled edge and crowned face.
// map uses local x and y in mm and a displacement positive toward the upholstered face.
export function cushion(group,name,outline,map,profile,faceMat,backMat=faceMat){
  const edge=roundedContour(outline), n=edge.length, pos=[],uv=[],idx=[];
  const write=(x,y,t,u=x,w=y)=>{const pt=map(x,y,t);pos.push(...pt);uv.push(u/19,w/19);};
  write(0,0,profile[0][1]);
  const rings=profile.slice(1,-1);
  // Travel over the rolled edge in texture space so fabric on vertical lips retains its gauge.
  for(let k=0;k<rings.length;k++){
    const [r,t]=rings[k];
    for(const p of edge){
      const length=Math.hypot(p.x,p.y);let arc=0;
      for(let j=profile.length-1;j>k+1;j--){
        arc+=Math.hypot((profile[j][0]-profile[j-1][0])*length,profile[j][1]-profile[j-1][1]);
      }
      const factor=arc/length;
      write(p.x*r,p.y*r,t,p.x*factor,p.y*factor);
    }
  }
  write(0,0,profile.at(-1)[1]);
  const end=pos.length/3-1;
  for(let j=0;j<n;j++)idx.push(0,1+(j+1)%n,1+j);
  for(let k=0;k<rings.length-1;k++)for(let j=0;j<n;j++){
    const a=1+k*n+j,b=1+k*n+(j+1)%n;
    idx.push(a,b,b+n,a,b+n,a+n);
  }
  for(let j=0;j<n;j++)idx.push(end-n+j,end-n+(j+1)%n,end);
  let volume=0;
  for(let k=0;k<idx.length;k+=3){
    const a=idx[k]*3,b=idx[k+1]*3,c=idx[k+2]*3;
    volume+=pos[a]*(pos[b+1]*pos[c+2]-pos[b+2]*pos[c+1])+pos[a+1]*(pos[b+2]*pos[c]-pos[b]*pos[c+2])+pos[a+2]*(pos[b]*pos[c+1]-pos[b+1]*pos[c]);
  }
  if(volume<0)for(let j=0;j<idx.length;j+=3)[idx[j+1],idx[j+2]]=[idx[j+2],idx[j+1]];
  const geo=new THREE.BufferGeometry();
  geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
  geo.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));geo.setIndex(idx);geo.computeVertexNormals();
  // Profile changes at the outer lip. Separating faces also exposes real shell lips in close views.
  if(faceMat!==backMat){
    const pivot=rings.findIndex(x=>x[0]===Math.max(...rings.map(t=>t[0])));
    const split=3*n+Math.max(0,pivot)*6*n;
    geo.addGroup(0,split,1);geo.addGroup(split,idx.length-split,0);
    return addMesh(group,name,geo,[faceMat,backMat]);
  }
  return addMesh(group,name,geo,faceMat);
}

export function plate(group,name,outline,holes,map,thickness,bevel,mat){
  function path(points,isHole){
    const p=roundedContour(points,72);
    if(!isHole) p.reverse(); // Shape expects a clockwise outline and opposite winding for holes.
    const s=isHole?new THREE.Path():new THREE.Shape();
    s.moveTo(p[0].x,p[0].y);for(const k of p.slice(1))s.lineTo(k.x,k.y);s.closePath();return s;
  }
  const shape=path(outline,false);
  holes.forEach(points=>shape.holes.push(path(points,true)));
  const geo=new THREE.ExtrudeGeometry(shape,{depth:thickness,bevelEnabled:bevel>0,bevelSegments:3,bevelSize:bevel,bevelThickness:bevel,steps:1,curveSegments:12});
  return addMesh(group,name,bendGeometry(geo,map),mat);
}

export function cord(group,name,coords,radius,mat,closed=false){
  const path=new THREE.CatmullRomCurve3(coords.map(p=>v(...p)),closed,'centripetal');
  const geom=new THREE.TubeGeometry(path,Math.max(48,coords.length*3),radius,8,closed);
  if(!closed){
    const ix=Array.from(geom.index.array), attr=geom.attributes.position, last=attr.count-9;
    for(let j=1;j<7;j++){ix.push(0,j,j+1,last,last+j+1,last+j);}
    geom.setIndex(ix);
  }
  return addMesh(group,name,geom,mat);
}

// One 19 mm repeat. Staggered warp loops and aperture shadows are material detail.
export function knitMaterial(name,porous=false){
  const n=128, data=new Uint8Array(n*n*4), normal=new Uint8Array(n*n*4), heights=new Float32Array(n*n);
  const clamp=(x,lo,hi)=>Math.max(lo,Math.min(hi,x));
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const u=(x+.5)/n*4, w=(y+.5)/n*2, row=Math.floor(w), py=w-row;
    const px=((u+.5*(row%2))%1)-.5, dy=py-.5;
    const hole=Math.pow(Math.abs(px+.045*Math.sin(2*Math.PI*py))/.236,2.8)+Math.pow(Math.abs(dy)/.36,2.8);
    const rim=Math.exp(-Math.pow((Math.pow(hole,.36)-1.28)/.38,2));
    const fiber=.5+.5*Math.sin(2*Math.PI*(u*5+w*12)+1.9*rim);
    const strand=.5+.5*Math.cos(2*Math.PI*(2*px+dy*.53));
    const slot=hole<.83;
    const height=slot?.09:.36+.41*rim+.16*strand+.07*fiber;
    const light=slot?65+14*fiber:clamp(106+52*rim+22*strand+14*fiber,75,206);
    const i=y*n+x;data.set([light,light*.99,light*.964,porous&&hole<.075?0:255],4*i);heights[i]=height;
  }
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const h=(a,b)=>heights[((b+n)%n)*n+(a+n)%n];
    const nx=(h(x-1,y)-h(x+1,y))*1.35,ny=(h(x,y-1)-h(x,y+1))*1.35;
    const len=Math.hypot(nx,ny,1);normal.set([127+127*nx/len,127+127*ny/len,127+127/len,255],4*(y*n+x));
  }
  function tex(values,space){
    const t=new THREE.DataTexture(values,n,n);t.name=name+(space?' yarn':' relief');
    t.wrapS=t.wrapT=THREE.RepeatWrapping;t.magFilter=THREE.LinearFilter;t.minFilter=THREE.LinearMipmapLinearFilter;
    t.generateMipmaps=true;t.anisotropy=8;if(space)t.colorSpace=THREE.SRGBColorSpace;t.needsUpdate=true;return t;
  }
  const m=material(name,'#f7f5f2',.91);m.map=tex(data,true);m.normalMap=tex(normal,false);
  m.normalScale.set(.33,.33);if(porous){m.alphaTest=.24;m.alphaToCoverage=true;}return m;
}






