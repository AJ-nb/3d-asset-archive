import { rearFrame } from './modules/rear-frame.mjs';
import * as THREE from 'three';
import {material,addMesh,cushion,plate,cord,rod,roundedContour,knitMaterial} from './modules/surfaces.mjs';
import {buildHardware} from './modules/hardware.mjs';
import {applyFinishes} from './finish.mjs';

const group=(parent,name)=>{const part=new THREE.Group(); part.name=name;parent.add(part);return part;};
// Control points run around the visible perimeter; cross-chair symmetry is imposed only on paired upholstery.
function mirrorOutline(half){return [...half,...half.slice(1,-1).reverse().map(([x,y])=>[-x,y])];}
function scaled(points,kx,ky){return points.map(([x,y])=>[x*kx,y*ky]);}
const soft=[[0,-11],[.55,-11],[.88,-10],[.965,-6],[.992,-1],[1,3],[.993,9],[.97,14],[.90,18],[.73,21],[.46,23],[.20,24],[0,24]];
const molded=[[0,-8],[.70,-8],[.89,-7],[.975,-4],[1,0],[.993,4],[.96,7],[.84,8],[0,8]];
export function buildChair(){
  const root=new THREE.Group();root.name='Hbada X7 Max | 星轨白';
  const porcelain=material('暖白色注塑外壳','#dedcd4',.39,.12);
  const skin=material('灰白细纹软包','#b3ada7',.71);
  const edge=material('灰褐色包边','#a49e95',.73);
  const satin=material('珍珠银背杆','#bbb9b1',.31,.70);
  const chrome=material('抛光铝合金','#c9cdca',.21,.86);
  const charcoal=material('石墨色接缝','#434647',.58,.20);
  const mesh=knitMaterial('Cloud 灰白经编网面',true),dense=knitMaterial('Cloud 灰白承托织面',false);
  const strip=material('青绿色透光边条','#79aa9f',.38,.32);
  const seat=group(root,'坐垫 / Seat');
  const seatOutline=mirrorOutline([[0,199],[110,197],[178,185],[212,155],[227,95],[239,15],[244,-94],[234,-153],[203,-183],[145,-202],[0,-209]]);
  const seatMap=(x,y,t)=>{
    const u=Math.min(1,Math.abs(x)/244), front=Math.max(0,-y/210);
    const bolster=36*u**2*(.58+.42*Math.cos((y-15)/165));
    return [x*1.002,458+bolster+10*Math.max(0,y/205)**2-27*front**2+t,114-y*1.0167];
  };
  const shellProfile=[[0,-102],[.55,-101],[.80,-93],[.92,-72],[.984,-42],[1,-8],[.987,0],[.90,3],[0,3]];
  const panMap=(x,y,t)=>seatMap(x,y,t-Math.max(0,(Math.abs(x)-118)/120)*Math.max(0,-t)*.34);
  cushion(seat,'seat-lower-shell',scaled(seatOutline,.988,.979),panMap,shellProfile,porcelain);
  const seatTop=[[0,-4],[.65,-4],[.94,-13],[.992,-11],[1,-5],[.994,1],[.972,10],[.91,15],[.76,17],[.48,16],[0,14]];
  cushion(seat,'seat-fabric',seatOutline,seatMap,seatTop,dense);
  cord(seat,'seat-edge-piping',roundedContour(seatOutline,90).map(p=>seatMap(p.x*.995,p.y*.995,-10)),1.8,edge,true);

  const back=group(root,'胸背网框 / Thoracic back');
  const backOutline=mirrorOutline([[0,155],[113,157],[180,156],[205,145],[216,113],[216,44],[207,-63],[197,-128],[170,-155],[98,-159],[0,-157]]);
  const backMap=(x,y,t)=>[x*1.065,787+y*1.035,-138-.10*y+.00032*x*x-34*(y/160)**2+9*Math.cos(y*.014)+Math.min(22,Math.max(0,-y)*.16)+t];
  // Two separate mesh windows are bounded by one continuous molded frame.
  const leftWindow=[[-179,125],[-128,132],[-80,121],[-58,95],[-50,32],[-48,-77],[-59,-119],[-108,-122],[-163,-117],[-182,-94],[-190,-29],[-192,58]];
  const rightWindow=leftWindow.map(([x,y])=>[-x,y]);
  plate(back,'back-two-window-frame',scaled(backOutline,.994,.995),[leftWindow,rightWindow],(x,y,t)=>backMap(x,y,-29+t),17,5.5,porcelain);
  const meshProfile=[[0,-1],[.65,-1],[.94,-1],[.991,1],[1,4],[.987,8],[.94,9],[.7,8],[.45,7],[0,7]];
  cushion(back,'back-fabric',backOutline,backMap,meshProfile,mesh);
  cord(back,'back-upholstery-retaining-bead',roundedContour(backOutline).map(p=>backMap(p.x*.968,p.y*.968,-4.5)),6.5,edge,true);
  cord(back,'back-edge-welt',roundedContour(backOutline).map(p=>backMap(p.x*.997,p.y*.997,3)),2.0,edge,true);
  // Front and rear faces of this fabric represent its continuous envelope for slicing; pores are a material effect.

  const neck=group(root,'双轴头枕 / Head restraint');
  const headOutline=mirrorOutline([[0,80],[85,80],[134,75],[166,57],[180,23],[178,-26],[162,-60],[131,-78],[75,-85],[0,-85]]);
  const headMap=(x,y,t)=>[x*1.06,1010+y*1.19,-164-.19*y+.0011*x*x+16*Math.cos((y+13)/70)+9*THREE.MathUtils.smoothstep(-y,20,70)+t];
  cushion(neck,'head-rear-molded-shell',scaled(headOutline,.986,.98),(x,y,t)=>headMap(x,y,-22-t),
    [[0,14],[.65,15],[.90,12],[.98,7],[1,2],[.985,-1],[.93,-3],[0,-4]],porcelain);
  cushion(neck,'head-fabric',headOutline,headMap,soft.map(([r,t])=>[r,t*1.42]),mesh);
  cord(neck,'head-edge-welt',roundedContour(headOutline,85).map(p=>headMap(p.x*.997,p.y*.997,4)),1.5,edge,true);
  const neckMap=(x,y,t)=>[x,943+y,-246-.06*y-t];
  const neckArm=mirrorOutline([[0,95],[25,93],[33,80],[31,58],[21,43],[19,-58],[12,-68],[0,-68]]);
  plate(neck,'head-height-slide',neckArm,[],neckMap,12,3,porcelain);
  for(const [i,y] of [936,948,960,972].entries()){
    const z=-261.3-.06*(y-943);
    rod(neck,'head-height-notch-'+i,[-12,y,z],[12,y,z],1.6,1.6,edge);
  }
  rod(neck,'head-tilt-pivot',[-32,1009,-253],[32,1009,-253],13,13,chrome);
  const hanger=[[-179,60],[-180,38],[-166,17],[-126,-4],[-68,-30],[0,-36],[68,-30],[126,-4],[166,17],[180,38],[179,60],[159,65],[145,41],[110,22],[58,-2],[0,-10],[-58,-2],[-110,22],[-145,41],[-159,65]];
  plate(neck,'head-rear-hanger',hanger,[],(x,z,t)=>[x,1001+7*(x/180)**2+t,-292+z],5,2.3,satin);
  for(const s of [-1,1]){
    rod(neck,'head-rear-crossbar-'+s,[s*16,1008,-249],[s*132,1010,-206],7,6,satin);
    rod(neck,'head-bracket-stud-'+s,[s*132,1010,-230],[s*132,1010,-163],9,9,chrome);
    rod(neck,'head-hanger-base-'+s,[s*18,1007,-249],[s*20,1004,-306],10,9,porcelain);
  }
  const lumbar=group(root,'三分区腰托 / Lumbar');
  const centerOutline=mirrorOutline([[0,81],[79,81],[125,72],[145,52],[153,12],[156,-39],[145,-68],[115,-83],[50,-86],[0,-86]]);
  const centerMap=(x,y,t)=>[x,571+y*1.02,-106-.12*y+.00072*x*x+15*Math.cos(y/86*1.45)+20*THREE.MathUtils.smoothstep(y,18,49)+t];
  // The upper return is a thin moulding passing in front of the lower back
  // fabric. A full-depth block here traps the lower thoracic frame on extension.
  const lumbarShellMap=(x,y,t)=>centerMap(x,y,THREE.MathUtils.lerp(t-38,-8+.15*(t-15),THREE.MathUtils.smoothstep(y,23,48)));
  const lumbarProfile=[[0,-68],[.12,-67],[.24,-65],[.36,-63],[.47,-61],[.53,-60],[.59,-57],[.65,-53],[.71,-49],[.77,-45],[.82,-41],[.88,-33],[.92,-27],[.95,-22],[.98,-12],[1,0],[.98,8],[.92,11],[.86,12.6],[.80,13],[.74,13.3],[.68,13.6],[.62,13.8],[.56,14],[.50,14.2],[.44,14.4],[.38,14.5],[.32,14.6],[.26,14.7],[.20,14.8],[.14,14.9],[.08,15],[0,15]];
  cushion(lumbar,'lumbar-center-shell',scaled(centerOutline,1.018,1.032),lumbarShellMap,lumbarProfile,porcelain);
  cushion(lumbar,'lumbar-center-fabric',centerOutline,centerMap,soft,dense);
  cord(lumbar,'lumbar-center-welt',roundedContour(centerOutline).map(p=>centerMap(p.x,p.y,2)),1.7,edge,true);
  const wingOutline=[[-40,62],[-22,78],[12,91],[40,90],[49,75],[50,24],[45,-31],[31,-65],[2,-79],[-23,-79],[-36,-56],[-43,-2]];
  for(const s of [-1,1]){
    const angle=s*.89;
    const wingMap=(u,y,t)=>[s*202+u*Math.cos(angle)-t*Math.sin(angle)+s*y*.086,571+y+10*THREE.MathUtils.smoothstep(-y,34,76),-33+u*Math.sin(angle)+t*Math.cos(angle)-16*(y/90)**2-y*.04];
    const wingPoints=wingOutline.map(([x,y])=>[x*s,y]);const label=s<0?'L':'R';
    cushion(lumbar,'lumbar-wing-'+label+'-carrier',scaled(wingPoints,1.07,1.04),(x,y,t)=>wingMap(x,y,t-13),molded,porcelain);
    cushion(lumbar,'lumbar-wing-'+label+'-front',wingPoints,wingMap,soft.map(([r,t])=>[r,t*.52]),skin);
    rod(lumbar,'lumbar-wing-hinge-'+label,[s*139,566,-130],[s*194,579,-62],10,9,chrome);
    rod(lumbar,'lumbar-wing-pin-'+label,[s*189,570,-72],[s*189,589,-72],12,12,satin);
  }

  rearFrame(root,{porcelain,chrome,satin,charcoal,strip});
  buildHardware(root,{porcelain,skin,edge,satin,chrome,charcoal,dense});
  applyFinishes(root);
  return root;
}




