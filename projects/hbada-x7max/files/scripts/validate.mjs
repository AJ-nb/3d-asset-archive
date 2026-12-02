import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { createReadStream, createWriteStream } from 'node:fs';
import { mkdir, readFile, rename, stat, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { createGzip, createGunzip, gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { prepareSliceMesh, sliceAtY } from '../slice-core.mjs';

const project = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { values } = parseArgs({ options: {
  model: { type: 'string', default: path.join(project, 'model.mjs') },
  out: { type: 'string', default: path.join(project, 'evidence') },
  'self-test': { type: 'boolean' }, extract: { type: 'string' }, svg: { type: 'string' },
}});
const output = path.resolve(values.out);
const archive = path.join(output, 'sections-1mm.bin.gz');
const MAGIC = 'X7SLICE1';
const TOL = 1e-5;
const approx = (actual, expected, tol = TOL) => assert.ok(Math.abs(actual - expected) <= tol,
  'Expected ' + expected + ' ± ' + tol + ', got ' + actual);
const round = n => Number(n.toFixed(6));

function lengthOf(section) {
  let length = 0;
  const a = section.segments;
  for (let i = 0; i < a.length; i += 4) length += Math.hypot(a[i+2] - a[i], a[i+3] - a[i+1]);
  return length;
}

function inspectPartTopology(batch) {
  const p=batch.points, idx=batch.indices;
  const weld=new Map(), welded=new Uint32Array(p.length/3);
  for(let j=0;j<p.length;j+=3) {
    const tag=[p[j],p[j+1],p[j+2]].map(x=>Math.round(x*1e5)).join(',');
    if(!weld.has(tag)) weld.set(tag,weld.size);
    welded[j/3]=weld.get(tag);
  }
  const edges=new Map();
  function edge(a,b) {
    const id=Math.min(a,b)*weld.size+Math.max(a,b);
    const info=edges.get(id)??{uses:0,balance:0};
    info.uses++; info.balance+=a<b?1:-1;
    edges.set(id,info);
  }
  let volume=0;
  const base=idx[0], ox=p[base],oy=p[base+1],oz=p[base+2];
  for(let i=0;i<idx.length;i+=3) {
    const a=idx[i],b=idx[i+1],c=idx[i+2];
    const wa=welded[a/3],wb=welded[b/3],wc=welded[c/3];
    if(wa===wb||wb===wc||wc===wa) continue;
    edge(wa,wb);edge(wb,wc);edge(wc,wa);
    const ax=p[a]-ox,ay=p[a+1]-oy,az=p[a+2]-oz;
    const bx=p[b]-ox,by=p[b+1]-oy,bz=p[b+2]-oz;
    const cx=p[c]-ox,cy=p[c+1]-oy,cz=p[c+2]-oz;
    volume+=(ax*(by*cz-bz*cy)+ay*(bz*cx-bx*cz)+az*(bx*cy-by*cx))/6;
  }
  let boundary=0,nonmanifold=0,inconsistent=0;
  for(const info of edges.values()) {
    if(info.uses===1) boundary++;
    if(info.uses>2) nonmanifold++;
    if(info.uses===2&&info.balance!==0) inconsistent++;
  }
  const closed=boundary===0&&nonmanifold===0&&inconsistent===0;
  return {name:batch.name,instance:batch.instance,closedAndConsistentlyOrientedEdges:closed,
    boundaryEdges:boundary,nonmanifoldEdges:nonmanifold,inconsistentEdgePairs:inconsistent,
    signedVolumeMm3:closed?volume:null,netInwardWinding:closed?volume<0:null};
}

function analyticalChecks() {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(8, 10, 12), new THREE.MeshBasicMaterial());
  const group = new THREE.Group();
  group.position.set(8, -2, 6);
  group.add(mesh);
  const prepared = prepareSliceMesh(group);
  const mid = sliceAtY(prepared, -2);
  assert.deepEqual(mid.bounds, {minX:4, maxX:12, minZ:0, maxZ:12});
  approx(lengthOf(mid), 40);
  for (const y of [-7,3]) {
    const face = sliceAtY(prepared, y);
    assert.equal(face.segmentCount, 4);
    approx(lengthOf(face), 40);
  }
  assert.equal(sliceAtY(prepared, 4).segmentCount, 0);
  group.rotation.y = 0.31;
  mesh.scale.set(-2, 0.7, 0.5);
  const transformed = sliceAtY(prepareSliceMesh(group), -2);
  approx(lengthOf(transformed), 44);
  approx(transformed.bounds.maxX - transformed.bounds.minX, 16*Math.cos(0.31) + 6*Math.sin(0.31));
  const pair = new THREE.InstancedMesh(mesh.geometry, mesh.material, 2);
  pair.setMatrixAt(0, new THREE.Matrix4().makeTranslation(-20,0,0));
  pair.setMatrixAt(1, new THREE.Matrix4().makeTranslation(20,0,0));
  const instanced = sliceAtY(prepareSliceMesh(pair), 0);
  approx(lengthOf(instanced), 80);
  approx(instanced.bounds.minX, -24); approx(instanced.bounds.maxX, 24);
  const triangle = new THREE.BufferGeometry();
  triangle.setAttribute('position', new THREE.Float32BufferAttribute([0,0,0, 8,0,0, 2,8,6], 3));
  const isolated = prepareSliceMesh(new THREE.Mesh(triangle, mesh.material));
  const half = sliceAtY(isolated, 4);
  assert.deepEqual(half.bounds, {minX:1, maxX:5, minZ:3, maxZ:3});
  assert.equal(half.segmentCount, 1);
  assert.equal(sliceAtY(isolated, 8).segmentCount, 0);
  approx(lengthOf(sliceAtY(isolated, 0)), 8);
  // Isolated coplanar open patch: no side faces to rescue a wrong edge-cancellation rule.
  const sheet = new THREE.Mesh(new THREE.PlaneGeometry(6, 8, 2, 2), mesh.material);
  sheet.rotation.x = Math.PI/2;
  const perimeter = sliceAtY(prepareSliceMesh(sheet), 0);
  assert.equal(perimeter.segmentCount, 8); approx(lengthOf(perimeter), 28);
  mesh.visible = false;
  assert.equal(prepareSliceMesh(group).triangleCount, 0);
  return ['axis-aligned prism interior', 'top and bottom coplanar faces', 'outside plane',
    'rotated and reflected nonuniform transformed prism', 'separate instances', 'open triangular face',
    'vertex tangency and exact edge', 'coplanar subdivided open patch', 'hidden object exclusion'];
}

function measureChairPose(group,ground) {
  const seat=group.getObjectByName('seat-fabric'), arm=group.getObjectByName('arm-soft-touch-pad-L');
  const base=group.getObjectByName('五星椅脚和脚轮 / Five-star base');
  if(!seat||!arm||!base) return null;
  const seatBox=new THREE.Box3().setFromObject(seat,true), armBox=new THREE.Box3().setFromObject(arm,true);
  const origin=seatBox.getCenter(new THREE.Vector3()); origin.y=seatBox.max.y+100;
  const seatHit=new THREE.Raycaster(origin,new THREE.Vector3(0,-1,0)).intersectObject(seat,false)[0];
  const points=[], v=new THREE.Vector3();
  let radius=0;
  base.traverseVisible(part=>{
    if(!part.isMesh) return;
    const a=part.geometry.attributes.position;
    for(let i=0;i<a.count;i++) {
      v.fromBufferAttribute(a,i).applyMatrix4(part.matrixWorld);
      points.push([v.x,v.z]);radius=Math.max(radius,Math.hypot(v.x,v.z));
    }
  });
  points.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
  const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  function hullChain(sorted) {
    const hull=[];
    for(const point of sorted) {
      while(hull.length>=2&&cross(hull.at(-2),hull.at(-1),point)<=0) hull.pop();
      hull.push(point);
    }
    return hull.slice(0,-1);
  }
  const hull=hullChain(points).concat(hullChain(points.reverse()));
  let diameter=0;
  for(let i=0;i<hull.length;i++) for(let j=i+1;j<hull.length;j++) {
    diameter=Math.max(diameter,Math.hypot(hull[i][0]-hull[j][0],hull[i][1]-hull[j][1]));
  }
  return {units:'mm',pose:'Static unloaded mesh in its authored adjustment state.',
    seatFabricWidth:seatBox.max.x-seatBox.min.x,seatFabricDepth:seatBox.max.z-seatBox.min.z,
    seatTopAtPlanformBoundingBoxCenter:seatHit?seatHit.point.y-ground:null,leftArmPadTop:armBox.max.y-ground,
    fiveStarBaseIncludingCasters:{maxPointToPointSpanInThisPose:diameter,diameterOfAxialRotationalEnvelope:2*radius,
      method:'Longest distance between horizontal footprint convex-hull vertices; second figure is twice the maximum radial distance from the gas lift axis (world X=Z=0). These definitions yield different values.'}};
}

function uniqueSorted(values) {
  values.sort((a, b) => a - b);
  return values.filter((n, i) => !i || Math.abs(n - values[i - 1]) > TOL);
}

// Independent traversal of all triangles, sorted by vertex height. Sweep every
// integer elevation spanned by each triangle and accumulate its extreme X/Z
// values. This does not use the primary slicer's spatial bins, edge iteration,
// endpoint stitching, or exported sections.
function sweepEnvelopes(prepared,start,end) {
  const eps=1e-7;
  const rows=Array.from({length:end-start+1},()=>[Infinity,-Infinity,Infinity,-Infinity]);
  function include(row,x,z) {
    row[0]=Math.min(row[0],x); row[1]=Math.max(row[1],x);
    row[2]=Math.min(row[2],z); row[3]=Math.max(row[3],z);
  }
  function crossing(p,a,b,y,row) {
    const t=(y-p[a+1])/(p[b+1]-p[a+1]);
    include(row,p[a]+(p[b]-p[a])*t,p[a+2]+(p[b+2]-p[a+2])*t);
  }
  for(const batch of prepared.batches) {
    const p=batch.points, ids=batch.indices;
    for(let i=0;i<ids.length;i+=3) {
      let a=ids[i],b=ids[i+1],c=ids[i+2];
      if(p[a+1]>p[b+1]) [a,b]=[b,a];
      if(p[b+1]>p[c+1]) [b,c]=[c,b];
      if(p[a+1]>p[b+1]) [a,b]=[b,a];
      const low=p[a+1],mid=p[b+1],high=p[c+1];
      const first=Math.max(start,Math.ceil(low-eps)), last=Math.min(end,Math.floor(high+eps));
      for(let y=first;y<=last;y++) {
        const row=rows[y-start];
        if(Math.abs(y-low)<=eps) {
          if(Math.abs(y-mid)>eps) continue; // a single tangent point
          include(row,p[a],p[a+2]); include(row,p[b],p[b+2]);
          if(Math.abs(y-high)<=eps) include(row,p[c],p[c+2]);
        } else if(Math.abs(y-high)<=eps) {
          if(Math.abs(y-mid)>eps) continue;
          include(row,p[b],p[b+2]); include(row,p[c],p[c+2]);
        } else {
          crossing(p,a,c,y,row);
          if(Math.abs(y-mid)<=eps) include(row,p[b],p[b+2]);
          else if(y<mid) crossing(p,a,b,y,row);
          else crossing(p,b,c,y,row);
        }
      }
    }
  }
  return rows;
}

// An exact horizontal plane can touch a cylinder along one edge or coincide
// with a cap. A rendering ray tangent to that surface can legally report no
// triangle hit. Certify each missing point directly against a horizontal 3D
// edge of a non-coplanar triangle, so internal cap triangulation never counts.
function isOnHorizontalMeshEdge(prepared,y,x,z) {
  for(const {points:p,indices,minY,maxY} of prepared.batches) {
    if(y<minY-1e-7||y>maxY+1e-7) continue;
    for(let i=0;i<indices.length;i+=3) {
      const a=indices[i],b=indices[i+1],c=indices[i+2];
      const level=[a,b,c].filter(j=>Math.abs(p[j+1]-y)<=1e-7);
      if(level.length!==2) continue;
      const [v,w]=level,dx=p[w]-p[v],dz=p[w+2]-p[v+2],den=dx*dx+dz*dz;
      if(!den)continue;
      const t=Math.max(0,Math.min(1,((x-p[v])*dx+(z-p[v+2])*dz)/den));
      if(Math.hypot(x-p[v]-t*dx,z-p[v+2]-t*dz)<=1e-5) return true;
    }
  }
  return false;
}

function rayValidation(group, prepared, section, b, wideProbe) {
  const objects = [], priorSides = new Map();
  group.traverseVisible(object => {
    if (!object.isMesh) return;
    const materials = Array.isArray(object.material) ? object.material : [object.material];
    if (!materials.some(m => m?.visible)) return;
    for (const material of materials.filter(Boolean)) {
      if (!priorSides.has(material)) priorSides.set(material, material.side);
      material.side = THREE.DoubleSide;
    }
    objects.push(object);
  });
  const rays = [];
  try {
    if (!section.bounds) return rays;
    const s = section.segments, bb = section.bounds;
    for (const xRay of [true,false]) {
      const cIndex = xRay ? 1 : 0, valueIndex = 1 - cIndex;
      const lo = xRay ? bb.minZ : bb.minX;
      const hi = xRay ? bb.maxZ : bb.maxX;
      let widest=0, tracePoint=null;
      for(let i=0;i<s.length;i+=4) {
        const delta=s[i+2+cIndex]-s[i+cIndex];
        if(Math.abs(delta)>widest) {widest=Math.abs(delta);tracePoint=s[i+cIndex]+delta*0.437173;}
      }
      const offsets=wideProbe ? [0.173173,0.413413,0.678679,0.852853].map(f=>lo+(hi-lo)*f) : [];
      if(tracePoint!==null) offsets.push(tracePoint);
      for (const fixed of offsets) {
        const expected = [];
        for (let i = 0; i < s.length; i += 4) {
          const a = s[i + cIndex], end = s[i + 2 + cIndex];
          if ((a < fixed && end >= fixed) || (end < fixed && a >= fixed)) {
            const t = (fixed-a) / (end-a);
            expected.push(s[i+valueIndex] + t*(s[i+2+valueIndex]-s[i+valueIndex]));
          }
        }
        const origin = xRay ? new THREE.Vector3(b.minX-10, section.y, fixed)
          : new THREE.Vector3(fixed, section.y, b.minZ-10);
        const ray = new THREE.Raycaster(origin, xRay ? new THREE.Vector3(1,0,0) : new THREE.Vector3(0,0,1));
        const hits = ray.intersectObjects(objects, false).filter(hit => {
          const m = hit.object.material;
          return Array.isArray(m) ? m[hit.face.materialIndex]?.visible : m.visible;
        });
        const actual = uniqueSorted(hits.map(hit => xRay ? hit.point.x : hit.point.z));
        const wanted = uniqueSorted(expected);
        const residual = actual.length === wanted.length ?
          actual.reduce((maximum,v,i) => Math.max(maximum, Math.abs(v-wanted[i])),0) : null;
        const rawPass=residual!==null && residual<=0.001;
        const extra=rawPass?[]:actual.filter(v=>!wanted.some(w=>Math.abs(w-v)<=TOL));
        const missing=rawPass?[]:wanted.filter(w=>!actual.some(v=>Math.abs(w-v)<=TOL));
        const edgeContacts=missing.filter(w=>isOnHorizontalMeshEdge(prepared,section.y,xRay?w:fixed,xRay?fixed:w));
        const certified=missing.length>0 && actual.length+missing.length===wanted.length && !extra.length && missing.length===edgeContacts.length;
        rays.push({ y: section.y, axis: xRay ? 'X':'Z', fixed: round(fixed), sectionHits: wanted.length,
          raycasterHits: actual.length, maxResidualMm: residual, rawRaycasterPassed:rawPass,
          ...(edgeContacts.length?{independentlyVerifiedTangentOrCapEdgeHitsMm:edgeContacts}:{}), passed:rawPass||certified });
      }
    }
  } finally {
    for (const [material, side] of priorSides) material.side = side;
  }
  return rays;
}

function svgPathFor(segments) {
  const p = n => Math.round(n*1000)/1000;
  const pieces = [];
  for (let i=0; i<segments.length; i+=4) {
    pieces.push('M'+p(segments[i])+' '+p(segments[i+1])+'L'+p(segments[i+2])+' '+p(segments[i+3]));
  }
  return pieces.join('');
}

function sampleSheet(samples, b) {
  const viewW = b.maxX-b.minX, viewD = b.maxZ-b.minZ;
  const scale = Math.min(230/viewW, 192/viewD);
  const tiles = samples.map((s,i) => {
    const x = 16 + (i%4)*260, y = 82 + Math.floor(i/4)*244;
    const dx = x+125-(b.minX+b.maxX)*scale/2, dy = y+104-(b.minZ+b.maxZ)*scale/2;
    return '<g><rect x="'+x+'" y="'+y+'" width="250" height="234" fill="white" stroke="#d1d9df"/>'
      +'<g transform="translate('+dx+' '+dy+') scale('+scale+')"><path d="'+svgPathFor(s.segments)
      +'" fill="none" stroke="#125773" stroke-width="'+(1/scale)+'"/></g><text x="'+(x+12)+'" y="'+(y+220)
      +'" font-size="14">Y = '+s.y+' mm</text></g>';
  });
  const height=98+Math.ceil(samples.length/4)*244;
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1062 '+height+'"><rect width="100%" height="100%" fill="#f7f7f4"/>'
    +'<g font-family="Arial,sans-serif" fill="#193341"><text x="18" y="32" font-size="24">Horizontal sections of the reconstruction</text>'
    +'<text x="18" y="57" font-size="15">Common scale and origin across panels. Front (+Z) faces down. All visible mesh surfaces are included.</text>'
    +tiles.join('')+'</g></svg>';
}

async function extractLayer(y, target) {
  assert.ok(Number.isInteger(y), 'Use an integer millimetre elevation.');
  const raw = gunzipSync(await readFile(archive));
  assert.equal(raw.toString('ascii',0,8),MAGIC);
  let offset=12;
  for (let row=0;row<raw.readUInt32LE(8);row++) {
    const plane=raw.readInt32LE(offset), count=raw.readUInt32LE(offset+4);
    offset+=8;
    if (plane !== y) { offset += count*16; continue; }
    const coords = new Float32Array(count*4);
    let x0=Infinity,x1=-Infinity,z0=Infinity,z1=-Infinity;
    for (let i=0;i<coords.length;i+=2) {
      const x=raw.readFloatLE(offset+i*4), z=raw.readFloatLE(offset+i*4+4);
      coords[i]=x; coords[i+1]=z;
      x0=Math.min(x0,x); x1=Math.max(x1,x); z0=Math.min(z0,z); z1=Math.max(z1,z);
    }
    if (!count) { x0=z0=-5; x1=z1=5; }
    const view=[x0-5,z0-5,x1-x0+10,z1-z0+10].map(round);
    await writeFile(target, '<svg xmlns="http://www.w3.org/2000/svg" width="'+view[2]+'mm" height="'+view[3]
      +'mm" viewBox="'+view.join(' ')+'"><title>Y = '+y+' mm; +Z downward</title><path d="'+svgPathFor(coords)
      +'" fill="none" stroke="#173e55" stroke-width="0.45"/></svg>');
    return;
  }
  throw new Error('Elevation outside the archive: '+y);
}

async function run() {
  const fixtures=analyticalChecks();
  if (values['self-test']) { console.log('Passed '+fixtures.length+' analytical fixture groups.'); return; }
  if (values.extract !== undefined) {
    await extractLayer(Number(values.extract), path.resolve(values.svg ?? path.join(output,'section-'+Number(values.extract)+'.svg')));
    return;
  }
  const modulePath=path.resolve(values.model);
  const {buildChair} = await import(pathToFileURL(modulePath).href);
  const group=await buildChair();
  const preparation=prepareSliceMesh(group);
  const b=preparation.bounds;
  assert.ok(b && preparation.triangleCount, 'The model contains no visible triangle geometry.');
  const start=Math.ceil(b.minY-1e-7), end=Math.floor(b.maxY+1e-7), total=end-start+1;
  assert.ok(total>0);
  const sampleYs=new Set(Array.from({length:12},(_,i)=>Math.round(start+(end-start)*(i+0.45)/12)));
  const probeYs=new Set(Array.from({length:9},(_,i)=>Math.round(start+(end-start)*(i+0.414)/9)));
  const csv=['y_mm,segments,min_x_mm,max_x_mm,min_z_mm,max_z_mm,trace_length_mm'];
  const samples=[], probes=[], empty=[];
  const envelopes=sweepEnvelopes(preparation,start,end), envelopeFailures=[];
  let maxTrace=0, totalSegments=0, float32Residual=0, allInside=true, envelopeMaxError=0;
  const digest=createHash('sha256');
  function* records() {
    const header=Buffer.alloc(12); header.write(MAGIC); header.writeUInt32LE(total,8);
    digest.update(header); yield header;
    for(let y=start;y<=end;y++) {
      const s=sliceAtY(preparation,y), bb=s.bounds;
      const trace=lengthOf(s); maxTrace=Math.max(maxTrace,trace);
      if (!s.segmentCount) empty.push(y);
      if (bb && (bb.minX<b.minX-TOL || bb.maxX>b.maxX+TOL || bb.minZ<b.minZ-TOL || bb.maxZ>b.maxZ+TOL)) allInside=false;
      const oracle=envelopes[y-start];
      const oracleEmpty=!Number.isFinite(oracle[0]);
      const error=bb&&!oracleEmpty ? Math.max(...[bb.minX,bb.maxX,bb.minZ,bb.maxZ].map((value,i)=>Math.abs(value-oracle[i]))) : null;
      if(error!==null) envelopeMaxError=Math.max(envelopeMaxError,error);
      if(Boolean(bb)===oracleEmpty || error!==null&&error>TOL) envelopeFailures.push({y,errorMm:error,oracleEmpty,sectionEmpty:!bb});
      csv.push([y,s.segmentCount,...(bb?[bb.minX,bb.maxX,bb.minZ,bb.maxZ].map(round):['','','','']),round(trace)].join(','));
      totalSegments+=s.segmentCount;
      const buf=Buffer.allocUnsafe(8+s.segments.length*4);
      buf.writeInt32LE(y,0); buf.writeUInt32LE(s.segmentCount,4);
      for(let i=0;i<s.segments.length;i++) {
        const v=s.segments[i];
        assert.ok(Number.isFinite(v),'Nonfinite exported intersection.');
        buf.writeFloatLE(v,8+i*4);
        float32Residual=Math.max(float32Residual,Math.abs(v-Math.fround(v)));
      }
      if(sampleYs.has(y)) samples.push(s);
      probes.push(...rayValidation(group,preparation,s,b,probeYs.has(y)));
      digest.update(buf); yield buf;
    }
  }
  await mkdir(output,{recursive:true});
  const tmp=archive+'.tmp';
  await pipeline(Readable.from(records()),createGzip({level:6}),createWriteStream(tmp));
  const sha=digest.digest('hex'), verify=createHash('sha256');
  for await(const chunk of createReadStream(tmp).pipe(createGunzip())) verify.update(chunk);
  const shaMatches=verify.digest('hex')===sha;
  assert.ok(shaMatches && allInside,'Archive roundtrip or world bounds verification failed.');
  await rename(tmp,archive);
  const failures=probes.filter(r=>!r.passed);
  const geometryDigest=createHash('sha256');
  const topology=preparation.batches.map(inspectPartTopology);
  for (const batch of preparation.batches) {
    const counts=Buffer.alloc(8);
    counts.writeUInt32LE(batch.points.length,0); counts.writeUInt32LE(batch.indices.length,4);
    geometryDigest.update(counts);
    geometryDigest.update(Buffer.from(batch.points.buffer,batch.points.byteOffset,batch.points.byteLength));
    geometryDigest.update(Buffer.from(batch.indices.buffer,batch.indices.byteOffset,batch.indices.byteLength));
  }
  const report={
    units:'mm', frame:'Y up; +Z front. Elevations are relative to model coordinates.',
    verificationTarget:'Mathematical sections of the digital reconstruction. Physical product contour agreement is unmeasured.',
    sourceFile:path.basename(modulePath), sourceModuleSha256:createHash('sha256').update(await readFile(modulePath)).digest('hex'),
    preparedGeometrySha256:geometryDigest.digest('hex'),
    worldBoundsMm:b, measuredModelDimensions:measureChairPose(group,b.minY),
    meshObjects:preparation.meshCount, meshInstances:preparation.instanceCount, triangles:preparation.triangleCount,
    pitchMm:1, firstYmm:start, lastYmm:end, layers:total, emptyElevationsMm:empty, totalTraceSegments:totalSegments,
    maxTraceLengthMm:maxTrace, segmentSemantics:'All visible independently modelled mesh surfaces, including internal interfaces. Material-only detail, including texture alpha holes or simulated yarn, has no triangle representation and is excluded. Overlapping solids have not been boolean-unioned. Coplanar face boundary edges retained; zero-length point contacts omitted. Trace length sums the recorded line segments, not a solid-union perimeter.',
    numerics:{planeToleranceMm:1e-7, endpointDedupGridMm:1e-6, export:'IEEE-754 binary32 little-endian', maxExportRoundoffMm:float32Residual},
    archive:{file:path.basename(archive), compressedBytes:(await stat(archive)).size, uncompressedSha256:sha, roundTripSha256Matches:shaMatches,
      format:'gzip of X7SLICE1 (8 ASCII bytes), uint32 layer count, then for every elevation int32 y, uint32 n, n arrays of float32[x0,z0,x1,z1]; all numeric fields little-endian.'},
    analyticalFixtures:fixtures, allSegmentsWithinWorldBounds:allInside,
    partTopology:{method:'Edges welded on a 0.00001 mm grid per mesh instance. Diagnostic for the digital asset. Net signed volume is reported only for edge-closed, locally consistently oriented parts.',
      closedAndConsistentlyOrientedParts:topology.filter(p=>p.closedAndConsistentlyOrientedEdges).length,
      netInwardParts:topology.filter(p=>p.netInwardWinding).map(p=>p.name),
      openBoundaryParts:topology.filter(p=>p.boundaryEdges).length, details:topology},
    allLayerEnvelopeComparison:{method:'Independently sweep triangles in sorted vertex-height order and compare each integer layer occupancy and its four X/Z extrema.',
      testedElevations:total,passedElevations:total-envelopeFailures.length,maxAbsoluteResidualMm:envelopeMaxError,
      toleranceMm:TOL, failures:envelopeFailures},
    rayComparison:{method:'Independent Three.js double-sided Raycaster triangle hits vs 2D intersections of section traces. Two trace-targeted orthogonal lines per elevation where each transverse span exists, plus eight distributed lines at nine heights. For a rendering ray tangent to a horizontal edge or cap, every omitted hit must be confirmed independently on an exact horizontal 3D edge of a non-coplanar triangle. Numerical pipeline check, not physical metrology.',
      extraDistributedProbeElevationsMm:[...probeYs], testedElevations:new Set(probes.map(r=>r.y)).size,
      testedRays:probes.length, raysWithHits:probes.filter(r=>r.raycasterHits>0).length,
      rawRaycasterPassedRays:probes.filter(r=>r.rawRaycasterPassed).length,
      raysRequiringIndependentEdgeCheck:probes.filter(r=>!r.rawRaycasterPassed&&r.passed).length,
      passedRays:probes.length-failures.length, failedRays:failures.length, toleranceMm:0.001, details:probes},
  };
  await Promise.all([writeFile(path.join(output,'section-index.csv'),csv.join('\n')+'\n'),
    writeFile(path.join(output,'section-samples.svg'),sampleSheet(samples,b)),
    writeFile(path.join(output,'validation.json'),JSON.stringify(report,null,2)+'\n')]);
  console.log(JSON.stringify({layers:total,firstYmm:start,lastYmm:end,empty:empty.length,totalSegments,
    triangles:preparation.triangleCount,archiveBytes:report.archive.compressedBytes,rayChecks:probes.length,
    failedRays:failures.length,failedEnvelopeLayers:envelopeFailures.length,maxEnvelopeResidualMm:envelopeMaxError,maxExportRoundoffMm:float32Residual}));
  if (failures.length||envelopeFailures.length) process.exitCode=1;
}
await run();
