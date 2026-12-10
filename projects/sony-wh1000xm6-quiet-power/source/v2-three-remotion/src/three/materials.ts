// Comic-injected physical materials.
// Every surface is a MeshStandardMaterial (real CG look: PBR + environment reflections) whose
// final colour is blended into a comic print look (toon bands, Ben-Day halftone, hatching,
// hard specular, rim ink) wherever a world-space "ink wipe" sphere has passed.
// Surface detail comes from procedural GLSL textures (leather grain, brushed metal, carbon
// weave, PCB traces, ...) so the product itself carries the style.
import * as THREE from "three";

export const G = {
  uWipeCenter: { value: new THREE.Vector3(0, 0, 0) },
  uWipeRadius: { value: -1 },
  uWipeSoft: { value: 0.35 },
  uComicAll: { value: 0 }, // forces comic on everything (1 after the wipe)
  uRes: { value: new THREE.Vector2(1080, 1920) },
  uDot: { value: 9.0 }, // halftone cell size in px
  uInk: { value: new THREE.Color("#0b0b14") },
  uPaper: { value: new THREE.Color("#fff6e0") },
  uTime: { value: 0 },
  uDesat: { value: 0 }, // silence moment: paper and ink only
  uEdgeGlow: { value: new THREE.Color("#19c3ff") },
  uBoilOff: { value: new THREE.Vector2(0, 0) }, // hatching jumps every 3 frames, like redrawn cels
};

export enum Tex { None = 0, Speckle = 1, Leather = 2, Brushed = 3, Carbon = 4, PCB = 5, Wrap = 6, Windows = 7, Panel = 8, Grille = 9, Street = 10, Fabric = 11 }

const COMMON = /* glsl */ `
varying vec3 vWPos; varying vec3 vOPos; varying vec3 vONrm;
uniform vec3 uWipeCenter; uniform float uWipeRadius; uniform float uWipeSoft; uniform float uComicAll;
uniform vec2 uRes; uniform float uDot; uniform vec3 uInk; uniform vec3 uPaper; uniform float uTime; uniform float uDesat;
uniform vec3 uEdgeGlow; uniform vec2 uBoilOff; uniform vec3 uComicColor; uniform vec3 uComicShade; uniform float uTexScale; uniform float uBump; uniform float uComicSelf; uniform float uDarkInk;
float h31(vec3 p){ p = fract(p*0.1031); p += dot(p, p.yzx+33.33); return fract((p.x+p.y)*p.z); }
float h21(vec2 p){ vec3 p3 = fract(vec3(p.xyx)*0.1031); p3 += dot(p3, p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
float vnoise(vec3 p){ vec3 i=floor(p); vec3 f=fract(p); f=f*f*(3.0-2.0*f);
  return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec3 p){ float a=0.5, s=0.0; for(int i=0;i<4;i++){ s+=a*vnoise(p); p*=2.03; a*=0.5; } return s; }
float worley(vec3 p){ vec3 i=floor(p); vec3 f=fract(p); float d1=1.0, d2=1.0;
  for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++) for(int z=-1;z<=1;z++){ vec3 g=vec3(x,y,z);
    vec3 o=vec3(h31(i+g), h31(i+g+17.1), h31(i+g+31.7)); float d=length(g+o-f); if(d<d1){d2=d1;d1=d;} else if(d<d2) d2=d; }
  return d2-d1; }
float wipeAmt(){ float d = distance(vWPos, uWipeCenter); return 1.0 - smoothstep(uWipeRadius - uWipeSoft, uWipeRadius, d); }
`;

// returns height in .x, albedo multiplier in .y, roughness offset in .z, metal-ish flag in .w
const TEXFN = /* glsl */ `
vec4 procTex(vec3 p, vec3 n){
  float s = uTexScale;
#if TEX == 1
  float h = fbm(p*s*9.0); float sp = step(0.9, h31(floor(p*s*140.0)));
  return vec4(h*0.05, 0.97 + 0.05*h + 0.04*sp, 0.04*h, 0.0);
#elif TEX == 2
  float w = worley(p*s*55.0); float f = fbm(p*s*4.0);
  float h = smoothstep(0.0, 0.3, w); return vec4(h*0.12 + f*0.05, 0.93 + 0.1*h, -0.1*h + 0.06, 0.0);
#elif TEX == 3
  float l = vnoise(vec3(p.x*s*3.0, p.y*s*420.0, p.z*s*3.0)) + 0.5*vnoise(vec3(p.x*s*8.0, p.y*s*900.0, p.z*s*8.0));
  return vec4(l*0.04, 0.95 + 0.06*l, -0.06 + 0.1*l, 1.0);
#elif TEX == 4
  vec2 q = p.xy*s*38.0; vec2 c = floor(q); float tw = mod(c.x + c.y, 4.0) < 2.0 ? 1.0 : 0.0;
  vec2 fq = fract(q); float fiber = tw > 0.5 ? sin(fq.x*3.14159) : sin(fq.y*3.14159);
  return vec4(fiber*0.12, 0.6 + 0.5*tw, -0.12*tw, 0.0);
#elif TEX == 5
  vec2 q = p.xy*s*40.0; vec2 c = floor(q); float r = h21(c);
  float lineX = step(0.82, fract(q.y)) * step(0.5, r); float lineY = step(0.82, fract(q.x)) * step(0.72, h21(c+7.0));
  float pad = step(length(fract(q)-0.5), 0.18) * step(0.93, r);
  float tr = clamp(lineX + lineY + pad, 0.0, 1.0);
  return vec4(tr*0.08, 1.0 + 2.4*tr, -0.3*tr, tr);
#elif TEX == 6
  float band = smoothstep(0.02, 0.0, abs(p.y*s - 0.02)); float nz = fbm(p*s*12.0);
  return vec4(nz*0.2, 0.95 - 0.5*band + 0.08*nz, 0.0, 1.0 - band);
#elif TEX == 7
  // windows on building blocks, object space; faces facing up get roofs
  vec2 q = abs(n.x) > 0.5 ? p.zy : p.xy; q *= vec2(2.2, 1.9);
  vec2 f = fract(q); float win = step(0.22, f.x)*step(f.x, 0.78)*step(0.25, f.y)*step(f.y, 0.75);
  win *= 1.0 - step(0.5, abs(n.y)); float lit = step(0.55, h21(floor(q)+floor(p.xz*3.0)));
  return vec4(-win*0.4, 1.0 - win*(0.55 - 0.45*lit), 0.0, win*lit);
#elif TEX == 8
  float g = fbm(p*1.5); return vec4(0.0, 0.9 + 0.2*g, 0.0, 0.0);
#elif TEX == 9
  float dd = length(fract(p.xy*s*55.0)-0.5); float hole = 1.0 - smoothstep(0.18, 0.26, dd);
  return vec4(-hole*0.15, 1.0 - 0.8*hole, 0.1*hole, 0.0);
#elif TEX == 10
  vec2 q = p.xz; float lane = step(0.96, fract(q.x*0.19)) + step(0.96, fract(q.y*0.19));
  return vec4(0.0, 0.9 + 0.5*clamp(lane,0.0,1.0), 0.0, 0.0);
#elif TEX == 11
  vec2 q = p.xy*s*140.0; float wv = sin(q.x)*sin(q.y);
  return vec4(wv*0.05, 0.95 + 0.05*wv, 0.05, 0.0);
#else
  return vec4(0.0, 1.0, 0.0, 0.0);
#endif
}
vec3 perturbN(vec3 surf_pos, vec3 surf_norm, float h, float scale){
  vec3 sx = dFdx(surf_pos); vec3 sy = dFdy(surf_pos);
  vec3 r1 = cross(sy, surf_norm); vec3 r2 = cross(surf_norm, sx); float det = dot(sx, r1);
  vec2 dh = vec2(dFdx(h), dFdy(h)) * scale; vec3 grad = sign(det) * (dh.x*r1 + dh.y*r2);
  return normalize(abs(det)*surf_norm - grad);
}
`;

const COMIC = /* glsl */ `
{
  float cAmt = max(max(uComicAll, uComicSelf), wipeAmt());
  vec3 lit = outgoingLight;
  float L = dot(lit, vec3(0.2126, 0.7152, 0.0722));
  // shade from irradiance, not albedo, so a black product still gets readable comic bands
  float alb = max(dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722)), 0.012);
  float Ls = L / (alb + 0.03);
  float Lm = Ls / (Ls + 1.1) * 1.45;
  float band = Lm > 0.62 ? 1.0 : (Lm > 0.32 ? 0.66 : (Lm > 0.14 ? 0.42 : 0.24));
  vec2 fc = gl_FragCoord.xy; float ca = 0.7071;
  vec2 rp = vec2(ca*fc.x - ca*fc.y, ca*fc.x + ca*fc.y) / uDot;
  float dd = length(fract(rp) - 0.5);
  vec3 base;
  if (uDarkInk > 0.5) {
    // black object, comic style: ink fill, blue Ben-Day highlights, white hard specular
    base = uComicColor * (0.6 + 0.55*band);
    float radH = clamp((Lm - 0.42) * 1.0, 0.0, 0.5);
    float dotsH = 1.0 - smoothstep(radH - 0.06, radH + 0.06, dd);
    base = mix(base, uComicShade, dotsH * 0.85);
    base = mix(base, uPaper, smoothstep(0.98, 1.04, Lm));
  } else {
    base = uComicColor * (0.25 + 0.95*band) * (0.75 + 0.25*procT.y);
#if defined(USE_INSTANCING_COLOR) || defined(USE_COLOR)
    base *= vColor.rgb;
#endif
    float rad = clamp(0.62 - Lm*0.75, 0.0, 0.55);
    float dots = 1.0 - smoothstep(rad - 0.06, rad + 0.06, dd);
    base = mix(base, uComicShade, dots * 0.75);
    vec2 hc = fc + uBoilOff;
    float wv = sin(hc.y * 0.045 + uBoilOff.x) * 2.0; // hand-drawn strokes are never straight
    float hat = step(fract((hc.x + hc.y + wv) / 7.0), 0.34) * (1.0 - smoothstep(0.05, 0.18, Lm));
    hat = max(hat, step(fract((hc.x - hc.y - wv) / 7.0), 0.3) * (1.0 - smoothstep(0.02, 0.09, Lm)));
    base = mix(base, uInk, hat * 0.85);
    base = mix(base, uPaper, smoothstep(0.9, 0.95, Lm));
  }
  // rim ink
  vec3 Vv = normalize(vViewPosition);
  float fr = 1.0 - abs(dot(normal, Vv));
  base = mix(base, uInk, smoothstep(0.78, 0.86, fr));
  // the travelling edge of the wipe: an electric seam
  float d = distance(vWPos, uWipeCenter);
  float seam = (1.0 - smoothstep(0.0, 0.09, abs(d - uWipeRadius + 0.05))) * step(uComicAll, 0.5) * step(uComicSelf, 0.5) * step(0.0, uWipeRadius);
  vec3 outc = mix(lit, base, cAmt) + uEdgeGlow * seam * 3.0;
  float gray = dot(outc, vec3(0.333));
  outc = mix(outc, mix(uPaper, uInk, step(gray, 0.18)), uDesat);
  outgoingLight = outc;
}
`;

export interface ComicOpts {
  color: THREE.ColorRepresentation;
  roughness?: number;
  metalness?: number;
  tex?: Tex;
  texScale?: number;
  bump?: number;
  comic?: THREE.ColorRepresentation; // flat comic base colour
  shade?: THREE.ColorRepresentation; // halftone dot colour
  always?: boolean; // always comic (noise letters, city)
  dark?: boolean; // black product: ink fill with blue dot highlights
  emissive?: THREE.ColorRepresentation;
  emissiveIntensity?: number;
  side?: THREE.Side;
  transparent?: boolean;
  opacity?: number;
  envMapIntensity?: number;
}

export function comicMat(o: ComicOpts): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({
    color: o.color, roughness: o.roughness ?? 0.5, metalness: o.metalness ?? 0,
    emissive: o.emissive ?? 0x000000, emissiveIntensity: o.emissiveIntensity ?? 1,
    side: o.side ?? THREE.FrontSide, transparent: o.transparent ?? false, opacity: o.opacity ?? 1,
    envMapIntensity: o.envMapIntensity ?? 1,
  });
  const tex = o.tex ?? Tex.None;
  const local = {
    uComicColor: { value: new THREE.Color(o.comic ?? o.color) },
    uComicShade: { value: new THREE.Color(o.shade ?? "#1d6bff") },
    uTexScale: { value: o.texScale ?? 1 },
    uBump: { value: o.bump ?? 0.004 },
    uComicSelf: { value: o.always ? 1 : 0 },
    uDarkInk: { value: o.dark ? 1 : 0 },
  };
  m.userData.local = local;
  m.defines = { TEX: tex };
  m.customProgramCacheKey = () => "comic" + tex;
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, G, local);
    sh.vertexShader = sh.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vWPos; varying vec3 vOPos; varying vec3 vONrm;")
      .replace("#include <project_vertex>", `#include <project_vertex>
#ifdef USE_INSTANCING
vWPos = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;
vOPos = position * vec3(length(instanceMatrix[0].xyz), length(instanceMatrix[1].xyz), length(instanceMatrix[2].xyz));
#else
vWPos = (modelMatrix * vec4(transformed, 1.0)).xyz; vOPos = position;
#endif
vONrm = normal;`);
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", "#include <common>\n" + COMMON + TEXFN)
      .replace("#include <color_fragment>", "#include <color_fragment>\nvec4 procT = procTex(vOPos, vONrm); diffuseColor.rgb *= procT.y;")
      .replace("#include <roughnessmap_fragment>", "#include <roughnessmap_fragment>\nroughnessFactor = clamp(roughnessFactor + procT.z, 0.04, 1.0);")
      .replace("#include <normal_fragment_maps>", "#include <normal_fragment_maps>\nnormal = perturbN(-vViewPosition, normal, procT.x, uBump * 10.0);")
      .replace("#include <opaque_fragment>", COMIC + "\n#include <opaque_fragment>");
  };
  return m;
}

// Flat "ink" material for unlit comic FX (rings, bursts, speed lines)
export function inkMat(color: THREE.ColorRepresentation, opacity = 1, additive = false) {
  return new THREE.MeshBasicMaterial({
    color, transparent: true, opacity, depthWrite: false, side: THREE.DoubleSide,
    blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending, toneMapped: false,
  });
}
