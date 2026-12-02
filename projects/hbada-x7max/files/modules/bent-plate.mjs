import * as THREE from 'three';

// Subdivide long triangles before bending. The same edge-length rule is applied
// on both adjacent triangles, preserving the outline and the two sides of every opening.
export function bendGeometry(source,map,maxEdge=36){
  const attr=source.attributes, pos=[], normals=[], uv=[];
  const v=(x,y,z)=>new THREE.Vector3(x,y,z);
  const fetch=i=>({p:v().fromBufferAttribute(attr.position,i),n:v().fromBufferAttribute(attr.normal,i),u:new THREE.Vector2().fromBufferAttribute(attr.uv,i)});
  const mid=(a,b)=>({p:a.p.clone().lerp(b.p,.5),n:a.n.clone().lerp(b.n,.5).normalize(),u:a.u.clone().lerp(b.u,.5)});
  const at=(x,y,z)=>v(...map(x,y,z));
  const p0=at(0,0,0),flip=at(1,0,0).sub(p0).cross(at(0,1,0).sub(p0)).dot(at(0,0,1).sub(p0))<0;
  function write(a){
    const {x,y,z}=a.p, h=.02, pt=at(x,y,z),dx=at(x+h,y,z).sub(pt),dy=at(x,y+h,z).sub(pt),dz=at(x,y,z+h).sub(pt);
    const n=dy.clone().cross(dz).multiplyScalar(a.n.x).add(dz.clone().cross(dx).multiplyScalar(a.n.y)).add(dx.clone().cross(dy).multiplyScalar(a.n.z)).normalize();
    if(flip)n.negate();pos.push(pt.x,pt.y,pt.z);normals.push(n.x,n.y,n.z);uv.push(a.u.x,a.u.y);
  }
  function tri(a,b,c){
    const ab=a.p.distanceToSquared(b.p),bc=b.p.distanceToSquared(c.p),ca=c.p.distanceToSquared(a.p);
    if(Math.max(ab,bc,ca)<=maxEdge*maxEdge){write(a);write(flip?c:b);write(flip?b:c);return;}
    if(ab>=bc&&ab>=ca){const m=mid(a,b);tri(a,m,c);tri(m,b,c);}
    else if(bc>=ca){const m=mid(b,c);tri(b,m,a);tri(m,c,a);}
    else{const m=mid(c,a);tri(c,m,b);tri(m,a,b);}
  }
  for(let i=0;i<attr.position.count;i+=3)tri(fetch(i),fetch(i+1),fetch(i+2));
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
  g.setAttribute('normal',new THREE.Float32BufferAttribute(normals,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));return g;
}

