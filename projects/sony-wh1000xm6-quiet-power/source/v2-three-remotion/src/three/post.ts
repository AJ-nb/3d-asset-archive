// Post pipeline: HDR main pass (MSAA) + normal/depth/comic-amount pass -> composite with
// ink outlines (Sobel on normals and depth, only where the surface is comic), CMYK
// misregistration, print-screen halftone, bloom, speed lines, iris wipe, flash, grain.
import * as THREE from "three";
import { G } from "./materials";

export const LAYER_WIPE = 0, LAYER_ALWAYS = 1, LAYER_FX = 2;
export interface View { cam: THREE.PerspectiveCamera; x: number; y: number; w: number; h: number; }

const NORMAL_VS = /* glsl */ `
varying vec3 vN; varying vec3 vW; varying float vZ;
void main(){
  mat4 im = mat4(1.0);
#ifdef USE_INSTANCING
  im = instanceMatrix;
#endif
  vec4 wp = modelMatrix * im * vec4(position, 1.0);
  vW = wp.xyz;
  vec4 mv = viewMatrix * wp; vZ = -mv.z;
  vN = normalize(mat3(viewMatrix) * mat3(modelMatrix) * mat3(im) * normal);
  gl_Position = projectionMatrix * mv;
}`;
const NORMAL_FS = /* glsl */ `
varying vec3 vN; varying vec3 vW; varying float vZ;
uniform vec3 uWipeCenter; uniform float uWipeRadius; uniform float uWipeSoft; uniform float uComicAll; uniform float uForce;
void main(){
  vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n;
  float w = 1.0 - smoothstep(uWipeRadius - uWipeSoft, uWipeRadius, distance(vW, uWipeCenter));
  float amt = max(max(uComicAll, uForce), w);
  gl_FragColor = vec4(n.xy * 0.5 + 0.5, amt, vZ);
}`;

const FS_QUAD_VS = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

const BRIGHT_FS = /* glsl */ `
varying vec2 vUv; uniform sampler2D tSrc; uniform float uThresh;
void main(){ vec3 c = texture2D(tSrc, vUv).rgb; float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(uThresh, uThresh + 0.6, l), 1.0); }`;
const BLUR_FS = /* glsl */ `
varying vec2 vUv; uniform sampler2D tSrc; uniform vec2 uDir;
void main(){ vec3 s = texture2D(tSrc, vUv).rgb * 0.227;
  s += (texture2D(tSrc, vUv + uDir*1.385).rgb + texture2D(tSrc, vUv - uDir*1.385).rgb) * 0.316;
  s += (texture2D(tSrc, vUv + uDir*3.231).rgb + texture2D(tSrc, vUv - uDir*3.231).rgb) * 0.070;
  gl_FragColor = vec4(s, 1.0); }`;

const COMP_FS = /* glsl */ `
varying vec2 vUv;
uniform sampler2D tColor; uniform sampler2D tNorm; uniform sampler2D tBloom;
uniform vec2 uRes; uniform float uInkW; uniform float uMisreg; uniform float uPrint; uniform float uBloom; uniform float uExposure;
uniform float uGrain; uniform float uTime; uniform float uVignette; uniform float uFlash; uniform vec3 uFlashColor;
uniform vec4 uIris; uniform float uSpeed; uniform vec2 uSpeedC; uniform vec3 uInk; uniform vec3 uPaper; uniform float uSat; uniform float uDesat;
uniform float uBoil; uniform float uWobble; uniform float uPaperTex;
// style clash: region layout + one style per region
uniform float uMode; uniform float uSty[8]; uniform vec3 uLens; uniform float uAng; uniform float uCells; uniform float uSeed;
uniform float uStripW; uniform float uScroll; uniform vec4 uPanels[4]; uniform float uPanelN; uniform float uGlitch; uniform float uSeam;

float vn2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  float a = fract(sin(dot(i, vec2(127.1,311.7)))*43758.5453), b = fract(sin(dot(i+vec2(1,0), vec2(127.1,311.7)))*43758.5453);
  float c = fract(sin(dot(i+vec2(0,1), vec2(127.1,311.7)))*43758.5453), d = fract(sin(dot(i+vec2(1,1), vec2(127.1,311.7)))*43758.5453);
  return mix(mix(a,b,f.x), mix(c,d,f.x), f.y); }
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float lum(vec3 c){ return dot(c, vec3(0.299, 0.587, 0.114)); }
vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0.0, 1.0); }
vec3 toSRGB(vec3 c){ return mix(c*12.92, 1.055*pow(c, vec3(1.0/2.4)) - 0.055, step(0.0031308, c)); }
float screen(vec2 fc, float ang, float v, float cell){
  float c = cos(ang), s = sin(ang); vec2 r = vec2(c*fc.x - s*fc.y, s*fc.x + c*fc.y) / cell;
  float d = length(fract(r) - 0.5); float rad = sqrt(clamp(v, 0.0, 1.0)) * 0.62;
  return 1.0 - smoothstep(rad - 0.08, rad + 0.08, d);
}

// tone-mapped scene colour with CMYK misregistration and bloom
vec3 colorAt(vec2 uv){
  vec2 px = 1.0 / uRes; vec2 off = vec2(uMisreg, -uMisreg * 0.55) * px;
  vec3 col;
  col.r = texture2D(tColor, uv + off).r; col.g = texture2D(tColor, uv - off * 0.4).g; col.b = texture2D(tColor, uv - off).b;
  col += texture2D(tBloom, uv).rgb * uBloom;
  col = toSRGB(aces(col * uExposure));
  return mix(vec3(lum(col)), col, uSat);
}
// x = geometry edge (normals, depth, silhouette), y = comic amount at the edge
vec2 edgeAt(vec2 uv, float w){
  vec2 o = w / uRes;
  vec4 c0 = texture2D(tNorm, uv);
  vec4 n1 = texture2D(tNorm, uv + vec2(o.x, 0.0)), n2 = texture2D(tNorm, uv - vec2(o.x, 0.0));
  vec4 n3 = texture2D(tNorm, uv + vec2(0.0, o.y)), n4 = texture2D(tNorm, uv - vec2(0.0, o.y));
  vec2 res = vec2(0.0);
  if (c0.a > 0.0) {
    float dn = length(n1.xy - n2.xy) + length(n3.xy - n4.xy);
    float z0 = c0.a; float zd = 0.0; float amt = c0.b;
    for (int k = 0; k < 4; k++) {
      vec4 nn = k == 0 ? n1 : (k == 1 ? n2 : (k == 2 ? n3 : n4));
      float zz = nn.a <= 0.0 ? z0 * 4.0 : nn.a;
      zd = max(zd, abs(zz - z0) / z0); amt = max(amt, nn.b);
    }
    res = vec2(max(smoothstep(0.25, 0.5, dn), smoothstep(0.03, 0.07, zd)), amt);
  } else {
  float any = max(max(step(0.0001, n1.a), step(0.0001, n2.a)), max(step(0.0001, n3.a), step(0.0001, n4.a)));
  float m = max(max(n1.a > 0.0 ? n1.b : 0.0, n2.a > 0.0 ? n2.b : 0.0), max(n3.a > 0.0 ? n3.b : 0.0, n4.a > 0.0 ? n4.b : 0.0));
  res = vec2(any, m);
  }
  return res;
}
// style 0: the comic render with boiling hand-drawn ink
vec3 comicAt(vec2 uv){
  vec2 fp = uv * uRes;
  vec2 wob = vec2(vn2(fp / 34.0 + uBoil * 7.13), vn2(fp / 34.0 + 31.7 + uBoil * 7.13)) - 0.5;
  wob += (vec2(vn2(fp / 9.0 + uBoil * 3.1), vn2(fp / 9.0 + 9.2 + uBoil * 3.1)) - 0.5) * 0.35;
  vec2 uvE = uv + wob * uWobble / uRes;
  float press = 0.7 + 0.75 * vn2(fp / 120.0 + uBoil * 1.7);
  vec3 col = colorAt(uv);
  vec2 e = edgeAt(uvE, uInkW * press);
  float grain = 0.78 + 0.22 * hash(floor(fp / 1.5) + uBoil);
  return mix(col, uInk, e.x * e.y * 0.94 * grain);
}
// style 1: pencil sketch on paper with a faint watercolour wash
vec3 sSketch(vec2 uv, vec2 fp){
  vec3 c = colorAt(uv); float L = lum(c);
  vec2 w = fp + (vec2(vn2(fp / 40.0 + uBoil * 3.0), vn2(fp / 40.0 + 7.0 + uBoil * 3.0)) - 0.5) * 7.0;
  float h1 = step(fract((w.x + w.y) / 7.0), 0.17) * step(L, 0.74);
  float h2 = step(fract((w.x - w.y) / 7.0), 0.17) * step(L, 0.5);
  float h3 = step(fract((w.x * 0.3 + w.y) / 5.0), 0.2) * step(L, 0.27);
  float g = max(max(h1, h2), h3) * (0.55 + 0.45 * hash(floor(fp / 1.5) + uBoil));
  float e = edgeAt(uv + (w - fp) * 0.45 / uRes, 2.0).x;
  vec3 col = mix(vec3(0.96, 0.94, 0.88), vec3(0.2, 0.2, 0.24), max(g * 0.8, e * 0.95));
  return col * mix(vec3(1.0), 0.75 + c * 0.5, 0.3);
}
// style 2: children's crayon drawing: kid palette, waxy strokes, colour over the lines
vec3 kidPal(vec3 c){
  vec3 best = c; float bd = 1e9;
  for (int i = 0; i < 10; i++) {
    vec3 p = i == 0 ? vec3(0.93,0.2,0.18) : i == 1 ? vec3(1.0,0.55,0.1) : i == 2 ? vec3(1.0,0.86,0.15) : i == 3 ? vec3(0.3,0.75,0.25) : i == 4 ? vec3(0.15,0.45,0.9)
      : i == 5 ? vec3(0.55,0.3,0.8) : i == 6 ? vec3(1.0,0.55,0.75) : i == 7 ? vec3(0.55,0.35,0.2) : i == 8 ? vec3(0.13,0.12,0.16) : vec3(0.98,0.96,0.9);
    float d = distance(c, p); if (d < bd) { bd = d; best = p; }
  }
  return best;
}
vec3 sCrayon(vec2 uv, vec2 fp){
  vec2 j = (vec2(vn2(fp / 26.0 + uBoil), vn2(fp / 26.0 + 5.0 + uBoil)) - 0.5) * 16.0;
  vec3 fill = kidPal(clamp(colorAt(uv + j / uRes) * 1.25 + 0.05, 0.0, 1.0));
  vec2 r = mat2(0.8, -0.6, 0.6, 0.8) * fp;
  float wax = vn2(r * vec2(0.07, 0.9) + uBoil * 2.0) * 0.65 + hash(floor(fp / 2.0)) * 0.35;
  vec3 col = mix(vec3(0.99, 0.97, 0.91), fill, smoothstep(0.22, 0.5, wax));
  vec2 jj = (vec2(vn2(fp / 14.0 + uBoil * 2.0), vn2(fp / 14.0 + 3.0 + uBoil * 2.0)) - 0.5) * 6.0;
  float e = edgeAt(uv + jj / uRes, 4.5).x;
  return mix(col, vec3(0.12, 0.1, 0.14), e * (0.75 + 0.25 * hash(floor(fp / 3.0))));
}
// style 3/8/10: pop art tritone with big Ben-Day dots
vec3 sPop(vec2 uv, vec2 fp, float k){
  vec3 c = colorAt(uv); float L = lum(c);
  vec3 A = k < 0.5 ? vec3(1.0, 0.16, 0.55) : (k < 1.5 ? vec3(0.05, 0.8, 1.0) : vec3(0.45, 0.2, 0.95));
  vec3 B = k < 0.5 ? vec3(1.0, 0.92, 0.12) : (k < 1.5 ? vec3(1.0, 0.32, 0.2) : vec3(0.7, 1.0, 0.2));
  vec3 K = vec3(0.04, 0.04, 0.07);
  vec3 col = L > 0.6 ? B : (L > 0.28 ? A : K);
  vec2 rp = mat2(0.7071, -0.7071, 0.7071, 0.7071) * fp / 15.0; float d = length(fract(rp) - 0.5);
  float dots = 1.0 - smoothstep(0.24, 0.3, d);
  if (L > 0.28 && L <= 0.6) col = mix(col, B, dots); else if (L <= 0.28) col = mix(col, A * 0.6, dots * 0.5);
  return mix(col, K, edgeAt(uv, 3.0).x);
}
// style 4: datamosh glitch
vec3 sGlitch(vec2 uv, vec2 fp){
  float t = floor(uTime / 2.0);
  float bh = 10.0 + 60.0 * hash(vec2(floor(fp.y / 70.0), t));
  float band = floor(fp.y / bh); float r = hash(vec2(band, t + 3.0));
  vec2 u = uv;
  if (r > 0.45) u.x += (hash(vec2(band, t + 9.0)) - 0.5) * 0.5 * (r - 0.45);
  if (r > 0.82) u = (floor(u * uRes / 18.0) + 0.5) * 18.0 / uRes;
  vec3 col = vec3(comicAt(u + vec2(0.01, 0.0)).r, comicAt(u).g, comicAt(u - vec2(0.01, 0.0)).b);
  if (r < 0.1) col = col.brg;
  if (r > 0.93) col = vec3(1.0) - col;
  return col * (0.85 + 0.15 * step(0.5, fract(fp.y / 3.0)));
}
// style 5/9: electronic neon wireframe on a dark CRT grid
vec3 sNeon(vec2 uv, vec2 fp, float k){
  vec3 c = colorAt(uv);
  float e1 = edgeAt(uv, 1.5).x, e2 = edgeAt(uv, 4.5).x, e3 = edgeAt(uv, 9.0).x;
  vec3 nc = k < 0.5 ? vec3(0.15, 1.0, 0.95) : vec3(1.0, 0.25, 0.95);
  vec3 col = vec3(0.02, 0.0, 0.07) + c * vec3(0.1, 0.06, 0.18);
  col += nc * (e1 * 1.1 + e2 * 0.45 + e3 * 0.2);
  float grid = max(step(0.965, fract(fp.x / 54.0)), step(0.965, fract(fp.y / 54.0)));
  col += vec3(0.35, 0.08, 0.6) * grid * 0.4;
  return col * (0.82 + 0.18 * step(0.5, fract(fp.y / 4.0)));
}
// style 6: 8-bit pixels in a 16 colour console palette
vec3 pico(vec3 c){
  vec3 best = c; float bd = 1e9;
  for (int i = 0; i < 16; i++) {
    vec3 p = i==0?vec3(0.0):i==1?vec3(0.114,0.169,0.326):i==2?vec3(0.494,0.145,0.326):i==3?vec3(0.0,0.529,0.318):i==4?vec3(0.671,0.322,0.212):i==5?vec3(0.373,0.341,0.31)
      :i==6?vec3(0.761,0.765,0.78):i==7?vec3(1.0,0.945,0.91):i==8?vec3(1.0,0.0,0.302):i==9?vec3(1.0,0.639,0.0):i==10?vec3(1.0,0.925,0.153):i==11?vec3(0.0,0.894,0.212)
      :i==12?vec3(0.161,0.678,1.0):i==13?vec3(0.514,0.463,0.612):i==14?vec3(1.0,0.467,0.659):vec3(1.0,0.8,0.667);
    float d = distance(c, p); if (d < bd) { bd = d; best = p; }
  }
  return best;
}
vec3 sPixel(vec2 fp){
  vec2 q = (floor(fp / 12.0) + 0.5) * 12.0;
  vec3 col = pico(comicAt(q / uRes));
  vec2 f = fract(fp / 12.0);
  return col * (1.0 - 0.18 * step(0.9, max(f.x, f.y)));
}
// style 7: green ASCII terminal
vec3 sAscii(vec2 fp){
  vec2 cell = vec2(12.0, 18.0); vec2 id = floor(fp / cell); vec2 p = fract(fp / cell);
  float L = lum(colorAt((id + 0.5) * cell / uRes));
  int lev = int(clamp(L * 7.0, 0.0, 6.99)); float lw = 0.12; float ink = 0.0;
  if (lev == 1) ink = step(length((p - vec2(0.5, 0.25)) * vec2(1.0, 1.5)), 0.13);
  else if (lev == 2) ink = step(abs(p.y - 0.5), lw * 0.6) * step(abs(p.x - 0.5), 0.3);
  else if (lev == 3) ink = max(step(abs(p.y - 0.5), lw * 0.6) * step(abs(p.x - 0.5), 0.32), step(abs(p.x - 0.5), lw) * step(abs(p.y - 0.5), 0.28));
  else if (lev == 4) ink = max(step(abs((p.x - 0.5) - (p.y - 0.5) * 0.66), lw), step(abs((p.x - 0.5) + (p.y - 0.5) * 0.66), lw)) * step(abs(p.y - 0.5), 0.32);
  else if (lev == 5) ink = max(max(step(abs(p.x - 0.36), lw), step(abs(p.x - 0.64), lw)) * step(abs(p.y - 0.5), 0.36), max(step(abs(p.y - 0.38), lw * 0.6), step(abs(p.y - 0.62), lw * 0.6)) * step(abs(p.x - 0.5), 0.36));
  else if (lev == 6) ink = step(abs(p.x - 0.5), 0.36) * step(abs(p.y - 0.5), 0.4);
  return vec3(0.0, 0.03, 0.01) + vec3(0.3, 1.0, 0.45) * ink * (0.55 + 0.45 * L);
}
vec3 styleCol(float sid, vec2 uv, vec2 fp){
  vec3 c;
  if (sid < 0.5) c = comicAt(uv);
  else if (sid < 1.5) c = sSketch(uv, fp);
  else if (sid < 2.5) c = sCrayon(uv, fp);
  else if (sid < 3.5) c = sPop(uv, fp, 0.0);
  else if (sid < 4.5) c = sGlitch(uv, fp);
  else if (sid < 5.5) c = sNeon(uv, fp, 0.0);
  else if (sid < 6.5) c = sPixel(fp);
  else if (sid < 7.5) c = sAscii(fp);
  else if (sid < 8.5) c = sPop(uv, fp, 1.0);
  else if (sid < 9.5) c = sNeon(uv, fp, 1.0);
  else c = sPop(uv, fp, 2.0);
  return c;
}
// region layout: x = region index (0..7), y = distance to the region boundary in px
vec2 region(vec2 p){
  if (uMode < 0.5) return vec2(0.0, 1e4);
  if (uMode < 1.5) { float d = length(p - uLens.xy) - uLens.z; return vec2(d < 0.0 ? 0.0 : 1.0, abs(d)); }
  if (uMode < 2.5) { vec2 n = vec2(cos(uAng), sin(uAng)); float d = dot(p - uLens.xy, n); return vec2(d < 0.0 ? 0.0 : 1.0, abs(d)); }
  if (uMode < 3.5) { vec2 n = vec2(cos(uAng), sin(uAng)); float t = dot(p, n) + uScroll; float k = floor(t / uStripW); float fr = fract(t / uStripW) * uStripW; return vec2(mod(k, uCells), min(fr, uStripW - fr)); }
  if (uMode < 4.5) {
    float d1 = 1e9, d2 = 1e9, id = 0.0;
    for (int i = 0; i < 12; i++) {
      if (float(i) >= uCells) break;
      vec2 s = vec2(hash(vec2(float(i), uSeed)), hash(vec2(float(i) + 31.0, uSeed))) * uRes;
      float d = length(p - s); if (d < d1) { d2 = d1; d1 = d; id = float(i); } else if (d < d2) d2 = d;
    }
    return vec2(mod(id, 8.0), (d2 - d1) * 0.5);
  }
  if (uMode < 5.5) {
    for (int i = 0; i < 4; i++) { if (float(i) >= uPanelN) break; vec4 r = uPanels[i]; if (p.x >= r.x && p.x < r.x + r.z && p.y >= r.y && p.y < r.y + r.w) return vec2(float(i), 1e4); }
    return vec2(0.0, 1e4);
  }
  float y = p.y + uScroll; float b = floor(y / uStripW); float h = hash(vec2(b, uSeed));
  float fr = fract(y / uStripW) * uStripW;
  return vec2(floor(h * uCells), min(fr, uStripW - fr));
}

void main(){
  vec2 uv = vUv; vec2 fp = uv * uRes; vec2 fpT = vec2(fp.x, uRes.y - fp.y);
  // regions are cut by hand: their borders wobble like torn paper
  vec2 cw = (vec2(vn2(fpT / 90.0 + uSeed), vn2(fpT / 90.0 + 13.0 + uSeed)) - 0.5) * 26.0;
  vec2 rg = region(fpT + cw);
  float sid = uSty[int(rg.x)];
  vec3 col = styleCol(sid, uv, fp);
  // noise hits glitch the picture
  if (uGlitch > 0.001) { float band = floor(fp.y / 23.0); if (hash(vec2(band, floor(uTime / 2.0) + 0.5)) < uGlitch) col = sGlitch(uv, fp); }
  // collage seam between styles: a paper margin with an ink cut line
  if (uSeam > 0.0 && ((uMode > 0.5 && uMode < 4.5) || uMode > 5.5)) {
    float s = rg.y;
    col = mix(col, uPaper, (1.0 - smoothstep(4.0, 7.0, s)) * uSeam);
    col = mix(col, uInk, (1.0 - smoothstep(1.0, 2.6, abs(s - 7.5))) * uSeam);
  }
  // paper: fibres and a faint tooth, strongest on light areas
  float fib = vn2(fp * vec2(0.9, 0.12) + 3.0) * 0.5 + vn2(fp * vec2(0.12, 0.8) + 11.0) * 0.5;
  float tooth = hash(floor(fp / 2.0));
  col *= 1.0 - uPaperTex * (0.07 * fib + 0.05 * tooth) * smoothstep(0.15, 0.8, dot(col, vec3(0.333)));
  // print screen (CMYK halftone of the whole frame)
  if (uPrint > 0.001) {
    vec2 fc = gl_FragCoord.xy; float k = 1.0 - max(col.r, max(col.g, col.b));
    vec3 cmy = (1.0 - col - k) / max(1.0 - k, 1e-3);
    float C = screen(fc, 0.2618, cmy.r, 7.0), M = screen(fc, 1.309, cmy.g, 7.0), Y = screen(fc, 0.0, cmy.b, 7.0), K = screen(fc, 0.785, k, 7.0);
    vec3 pr = uPaper * (1.0 - C * vec3(1.0, 0.0, 0.0)) * (1.0 - M * vec3(0.0, 1.0, 0.0)) * (1.0 - Y * vec3(0.0, 0.0, 1.0)) * (1.0 - K * 0.92);
    col = mix(col, pr, uPrint);
  }
  if (uSpeed > 0.001) {
    vec2 d = (uv - uSpeedC) * vec2(uRes.x / uRes.y, 1.0); float ang = atan(d.y, d.x); float r = length(d);
    float id = floor((ang + 3.14159) / 6.28318 * 160.0); float on = step(0.72, hash(vec2(id, floor(uTime * 0.25))));
    col = mix(col, uInk, on * smoothstep(0.18, 0.7, r) * uSpeed * 0.85);
  }
  col = mix(col, mix(uPaper, uInk, step(dot(col, vec3(0.333)), 0.32)), uDesat);
  vec2 vv = uv - 0.5; col *= 1.0 - uVignette * dot(vv, vv) * 1.6;
  col += (hash(uv * uRes + uTime * 13.1) - 0.5) * uGrain;
  if (uIris.w > 0.5) {
    vec2 d = (uv - uIris.xy) * vec2(uRes.x / uRes.y, 1.0);
    float inside = 1.0 - smoothstep(uIris.z, uIris.z + 0.004, length(d));
    float ring = smoothstep(uIris.z + 0.004, uIris.z, length(d)) * smoothstep(uIris.z - 0.02, uIris.z - 0.012, length(d));
    col = mix(uInk, col, inside); col = mix(col, uPaper, ring);
  }
  col = mix(col, uFlashColor, uFlash);
  gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
`;

export class Post {
  rtMain: THREE.WebGLRenderTarget; rtNorm: THREE.WebGLRenderTarget; rtA: THREE.WebGLRenderTarget; rtB: THREE.WebGLRenderTarget;
  normWipe: THREE.ShaderMaterial; normAlways: THREE.ShaderMaterial;
  quadScene = new THREE.Scene(); quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad: THREE.Mesh;
  bright: THREE.ShaderMaterial; blur: THREE.ShaderMaterial; comp: THREE.ShaderMaterial;
  P = {
    uInkW: { value: 1.6 }, uMisreg: { value: 0 }, uPrint: { value: 0 }, uBloom: { value: 0.6 }, uExposure: { value: 1.0 },
    uGrain: { value: 0.035 }, uTime: { value: 0 }, uVignette: { value: 0.35 }, uFlash: { value: 0 }, uFlashColor: { value: new THREE.Color("#ffffff") },
    uIris: { value: new THREE.Vector4(0.5, 0.5, 2, 0) }, uSpeed: { value: 0 }, uSpeedC: { value: new THREE.Vector2(0.5, 0.5) },
    uSat: { value: 1 }, uDesat: { value: 0 }, uThresh: { value: 1.2 },
    uBoil: { value: 0 }, uWobble: { value: 2.5 }, uPaperTex: { value: 1 },
    uMode: { value: 0 }, uSty: { value: [0, 0, 0, 0, 0, 0, 0, 0] }, uLens: { value: new THREE.Vector3(540, 900, 400) }, uAng: { value: 0 },
    uCells: { value: 1 }, uSeed: { value: 0 }, uStripW: { value: 200 }, uScroll: { value: 0 },
    uPanels: { value: [new THREE.Vector4(), new THREE.Vector4(), new THREE.Vector4(), new THREE.Vector4()] }, uPanelN: { value: 0 },
    uGlitch: { value: 0 }, uSeam: { value: 1 },
  };
  constructor(public w: number, public h: number) {
    this.rtMain = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 4 });
    this.rtNorm = new THREE.WebGLRenderTarget(w, h, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.rtA = new THREE.WebGLRenderTarget(w / 4, h / 4, { type: THREE.HalfFloatType });
    this.rtB = new THREE.WebGLRenderTarget(w / 4, h / 4, { type: THREE.HalfFloatType });
    const nu = { uWipeCenter: G.uWipeCenter, uWipeRadius: G.uWipeRadius, uWipeSoft: G.uWipeSoft, uComicAll: G.uComicAll };
    this.normWipe = new THREE.ShaderMaterial({ vertexShader: NORMAL_VS, fragmentShader: NORMAL_FS, uniforms: { ...nu, uForce: { value: 0 } }, side: THREE.DoubleSide });
    this.normAlways = new THREE.ShaderMaterial({ vertexShader: NORMAL_VS, fragmentShader: NORMAL_FS, uniforms: { ...nu, uForce: { value: 1 } }, side: THREE.DoubleSide });
    this.bright = new THREE.ShaderMaterial({ vertexShader: FS_QUAD_VS, fragmentShader: BRIGHT_FS, uniforms: { tSrc: { value: null }, uThresh: this.P.uThresh } });
    this.blur = new THREE.ShaderMaterial({ vertexShader: FS_QUAD_VS, fragmentShader: BLUR_FS, uniforms: { tSrc: { value: null }, uDir: { value: new THREE.Vector2() } } });
    this.comp = new THREE.ShaderMaterial({
      vertexShader: FS_QUAD_VS, fragmentShader: COMP_FS,
      uniforms: { tColor: { value: this.rtMain.texture }, tNorm: { value: this.rtNorm.texture }, tBloom: { value: this.rtA.texture }, uRes: { value: new THREE.Vector2(w, h) }, uInk: G.uInk, uPaper: G.uPaper, ...this.P },
    });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.comp); this.quad.frustumCulled = false; this.quadScene.add(this.quad);
  }
  pass(r: THREE.WebGLRenderer, mat: THREE.Material, target: THREE.WebGLRenderTarget | null) {
    this.quad.material = mat; r.setRenderTarget(target); r.render(this.quadScene, this.quadCam);
  }
  render(r: THREE.WebGLRenderer, scene: THREE.Scene, views: View[], beforeView?: (v: View) => void) {
    const full = views.length === 1 && views[0].w >= this.w && views[0].h >= this.h;
    const setRect = (rt: THREE.WebGLRenderTarget, v: View | null) => {
      if (!v) { rt.viewport.set(0, 0, this.w, this.h); rt.scissor.set(0, 0, this.w, this.h); rt.scissorTest = false; return; }
      const y = this.h - v.y - v.h; rt.viewport.set(v.x, y, v.w, v.h); rt.scissor.set(v.x, y, v.w, v.h); rt.scissorTest = true;
    };
    // main colour: paper gutters, then each panel
    setRect(this.rtMain, null); r.setRenderTarget(this.rtMain); r.setClearColor(new THREE.Color(1.0, 0.92, 0.75), 1); r.clear();
    const prevAuto = r.autoClear;
    for (const v of views) {
      beforeView?.(v); const cam = v.cam; cam.layers.enableAll();
      setRect(this.rtMain, full ? null : v); r.setRenderTarget(this.rtMain); r.setClearColor(0x000000, 1); r.autoClear = true; r.render(scene, cam);
    }
    // normal/depth/comic pass (no FX layer, no background)
    const bg = scene.background; scene.background = null;
    setRect(this.rtNorm, null); r.setRenderTarget(this.rtNorm); r.setClearColor(0x000000, 0); r.clear();
    r.autoClear = false;
    for (const v of views) {
      beforeView?.(v); const cam = v.cam;
      setRect(this.rtNorm, full ? null : v); r.setRenderTarget(this.rtNorm);
      scene.overrideMaterial = this.normWipe; cam.layers.set(LAYER_WIPE); r.render(scene, cam);
      scene.overrideMaterial = this.normAlways; cam.layers.set(LAYER_ALWAYS); r.render(scene, cam);
      cam.layers.enableAll();
    }
    scene.overrideMaterial = null; r.autoClear = prevAuto; scene.background = bg;
    setRect(this.rtMain, null); setRect(this.rtNorm, null);
    // bloom
    this.bright.uniforms.tSrc.value = this.rtMain.texture; this.pass(r, this.bright, this.rtA);
    for (let i = 0; i < 2; i++) {
      this.blur.uniforms.tSrc.value = this.rtA.texture; this.blur.uniforms.uDir.value.set((1 + i) * 4 / this.w, 0); this.pass(r, this.blur, this.rtB);
      this.blur.uniforms.tSrc.value = this.rtB.texture; this.blur.uniforms.uDir.value.set(0, (1 + i) * 4 / this.h); this.pass(r, this.blur, this.rtA);
    }
    this.pass(r, this.comp, null);
  }
}
