// All coordinates are world-space millimetres. A horizontal section is represented
// by line segments in XZ, including intersections with independently modelled parts.
const PLANE_EPSILON = 1e-7;
const JOIN_GRID = 1e-6;
const BIN_HEIGHT = 16;

function drawableRanges(mesh, count) {
  const { drawRange, groups } = mesh.geometry;
  const start = Math.max(0, drawRange.start);
  const end = Math.min(count, start + drawRange.count);
  if (!Array.isArray(mesh.material)) return mesh.material?.visible === false ? [] : [[start, end]];
  return groups.filter(g => mesh.material[g.materialIndex]?.visible).map(g =>
    [Math.max(start, g.start), Math.min(end, g.start + g.count)]);
}

function worldVertices(mesh, transform) {
  const attribute = mesh.geometry.getAttribute('position');
  const points = new Float64Array(attribute.count * 3);
  const vector = mesh.position.clone();
  const deformed = mesh.isSkinnedMesh || mesh.morphTargetInfluences?.some(weight => weight !== 0);
  for (let i = 0; i < attribute.count; i++) {
    if (deformed) mesh.getVertexPosition(i, vector);
    else vector.fromBufferAttribute(attribute, i);
    vector.applyMatrix4(transform).toArray(points, i * 3);
  }
  return points;
}

function growBounds(bounds, points, i) {
  const x = points[i], y = points[i + 1], z = points[i + 2];
  if (x < bounds.minX) bounds.minX = x;
  if (x > bounds.maxX) bounds.maxX = x;
  if (y < bounds.minY) bounds.minY = y;
  if (y > bounds.maxY) bounds.maxY = y;
  if (z < bounds.minZ) bounds.minZ = z;
  if (z > bounds.maxZ) bounds.maxZ = z;
}

export function prepareSliceMesh(group) {
  group.updateWorldMatrix(true, true);
  const bounds = { minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity, minZ: Infinity, maxZ: -Infinity };
  const batches = [];
  let triangleCount = 0, meshCount = 0, instanceCount = 0;
  group.traverseVisible(mesh => {
    if (!mesh.isMesh || !mesh.geometry?.getAttribute('position')) return;
    const index = mesh.geometry.index;
    const count = index ? index.count : mesh.geometry.getAttribute('position').count;
    const ranges = drawableRanges(mesh, count);
    if (!ranges.some(([start, end]) => end - start >= 3)) return;
    meshCount++;
    const instances = mesh.isInstancedMesh ? mesh.count : 1;
    for (let instance = 0; instance < instances; instance++) {
      const transform = mesh.matrixWorld.clone();
      if (mesh.isInstancedMesh) {
        mesh.getMatrixAt(instance, transform);
        transform.premultiply(mesh.matrixWorld);
      }
      const points = worldVertices(mesh, transform);
      if (!points.every(Number.isFinite)) throw new Error('Non-finite vertex in ' + mesh.name);
      const indices = [], bins = new Map();
      let minY = Infinity, maxY = -Infinity;
      const used = new Uint8Array(points.length / 3);
      for (const [start, end] of ranges) {
        for (let i = start; i + 2 < end; i += 3) {
          const a = (index ? index.getX(i) : i) * 3;
          const b = (index ? index.getX(i + 1) : i + 1) * 3;
          const c = (index ? index.getX(i + 2) : i + 2) * 3;
          const abX = points[b] - points[a], abY = points[b+1] - points[a+1], abZ = points[b+2] - points[a+2];
          const acX = points[c] - points[a], acY = points[c+1] - points[a+1], acZ = points[c+2] - points[a+2];
          if (Math.max(Math.abs(abY*acZ-abZ*acY), Math.abs(abZ*acX-abX*acZ), Math.abs(abX*acY-abY*acX)) <= 1e-12) continue;
          const low = Math.min(points[a + 1], points[b + 1], points[c + 1]);
          const high = Math.max(points[a + 1], points[b + 1], points[c + 1]);
          minY = Math.min(minY, low);
          maxY = Math.max(maxY, high);
          used[a / 3] = used[b / 3] = used[c / 3] = 1;
          const id = indices.length;
          indices.push(a, b, c);
          const lastBin = Math.floor((high + PLANE_EPSILON) / BIN_HEIGHT);
          for (let k = Math.floor((low - PLANE_EPSILON) / BIN_HEIGHT); k <= lastBin; k++) {
            if (!bins.has(k)) bins.set(k, []);
            bins.get(k).push(id);
          }
        }
      }
      if (!indices.length) continue;
      for (let i = 0; i < used.length; i++) if (used[i]) growBounds(bounds, points, i * 3);
      for (const [k, list] of bins) bins.set(k, Uint32Array.from(list));
      batches.push({ name: mesh.name, instance, points, indices: Uint32Array.from(indices), bins, minY, maxY });
      triangleCount += indices.length / 3;
      instanceCount++;
    }
  });
  return { bounds: batches.length ? bounds : null, batches, triangleCount, meshCount, instanceCount };
}

function segmentKey(x1, z1, x2, z2) {
  const a = Math.round(x1 / JOIN_GRID) + ',' + Math.round(z1 / JOIN_GRID);
  const b = Math.round(x2 / JOIN_GRID) + ',' + Math.round(z2 / JOIN_GRID);
  return a === b ? null : a < b ? a + ':' + b : b + ':' + a;
}

export function sliceAtY(prepared, y) {
  if (!Number.isFinite(y)) throw new TypeError('Section elevation must be finite.');
  const output = [], seen = new Set();
  let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity;
  function add(x1, z1, x2, z2) {
    const key = segmentKey(x1, z1, x2, z2);
    if (key === null || seen.has(key)) return;
    seen.add(key);
    output.push(x1, z1, x2, z2);
    minX = Math.min(minX, x1, x2); maxX = Math.max(maxX, x1, x2);
    minZ = Math.min(minZ, z1, z2); maxZ = Math.max(maxZ, z1, z2);
  }
  const bin = Math.floor(y / BIN_HEIGHT);
  for (const { points, indices, bins, minY, maxY } of prepared.batches) {
    if (y < minY - PLANE_EPSILON || y > maxY + PLANE_EPSILON) continue;
    const candidates = bins.get(bin);
    if (!candidates) continue;
    // Coplanar triangles contribute patch boundaries; cancelling their shared edges
    // prevents the diagonal triangulation of a horizontal face from appearing.
    const coplanar = new Map();
    function faceEdge(i, j) {
      const key = segmentKey(points[i], points[i+2], points[j], points[j+2]);
      if (key === null) return;
      if (coplanar.has(key)) coplanar.delete(key);
      else coplanar.set(key, [points[i], points[i+2], points[j], points[j+2]]);
    }
    for (const offset of candidates) {
      const a = indices[offset], b = indices[offset+1], c = indices[offset+2];
      let da = points[a+1] - y, db = points[b+1] - y, dc = points[c+1] - y;
      if (Math.abs(da) <= PLANE_EPSILON) da = 0;
      if (Math.abs(db) <= PLANE_EPSILON) db = 0;
      if (Math.abs(dc) <= PLANE_EPSILON) dc = 0;
      if (da > 0 && db > 0 && dc > 0 || da < 0 && db < 0 && dc < 0) continue;
      if (da === 0 && db === 0 && dc === 0) {
        faceEdge(a,b); faceEdge(b,c); faceEdge(c,a);
        continue;
      }
      let n = 0, x1, z1, x2, z2;
      function hit(x,z) {
        if (n === 0) { x1 = x; z1 = z; }
        else { x2 = x; z2 = z; }
        n++;
      }
      function edge(i, j, di, dj) {
        if (di === 0) hit(points[i], points[i+2]);
        else if (di * dj < 0) {
          const t = di / (di - dj);
          hit(points[i] + t * (points[j] - points[i]), points[i+2] + t * (points[j+2] - points[i+2]));
        }
      }
      edge(a,b,da,db); edge(b,c,db,dc); edge(c,a,dc,da);
      if (n === 2) add(x1,z1,x2,z2);
    }
    for (const edge of coplanar.values()) add(...edge);
  }
  return { y, segments: Float64Array.from(output), segmentCount: output.length / 4,
    bounds: output.length ? { minX, maxX, minZ, maxZ } : null };
}
