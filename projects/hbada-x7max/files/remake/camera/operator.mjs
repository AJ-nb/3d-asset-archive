import * as T from 'three';

const v=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const up=v(0,1,0);
const tile=128,grid=new Uint8Array(tile*tile*4);
for(let y=0;y<tile;y++)for(let x=0;x<tile;x++){
 const f=.56*Math.cos((x+y)*Math.PI/3.2)+.36*Math.cos((x-y)*Math.PI/4)+.08*Math.sin(y*Math.PI/2);
 const val=Math.round(127+58*f),i=(y*tile+x)*4;grid.set([val,val,val,255],i);
}
const micro=new T.DataTexture(grid,tile,tile,T.RGBAFormat);
micro.wrapS=micro.wrapT=T.RepeatWrapping;micro.repeat.set(6,5);micro.generateMipmaps=true;micro.minFilter=T.LinearMipmapLinearFilter;micro.needsUpdate=true;
const cloth=new T.MeshStandardMaterial({vertexColors:true,roughness:.84,bumpMap:micro,bumpScale:.48});
const make=(color,roughness=.78,metalness=0)=>new T.MeshStandardMaterial({color,roughness,metalness});

const shell=make('#3d4d55');
function item(group,geo,mat){const o=new T.Mesh(geo,mat);o.castShadow=o.receiveShadow=true;group.add(o);return o;}
function ball(group,loc,rad,mat,rot=0){const o=item(group,new T.SphereGeometry(1,36,24),mat);o.position.copy(loc);o.scale.fromArray(rad);o.rotation.x=rot;return o;}
function tailored(group,profile,base,phase){
 const rings=42,sides=48,vertices=[],colors=[],idx=[],uv=[],col=new T.Color(base);
 const folds=phase===0?[[.13,.055,.07],[.23,.039,.10],[.67,.024,.055],[.79,.045,.12],[.91,.033,.11]]:[[.08,.030,.12],[.14,.015,.07],[.35,.042,.06],[.45,.022,.09],[.79,.054,.033]];
 for(let i=0;i<=rings;i++){
  const u=i/rings,j=Math.min(profile.length-2,Math.floor(u*(profile.length-1))),k=u*(profile.length-1)-j;
  const radius=T.MathUtils.lerp(profile[j],profile[j+1],k);
  for(let s=0;s<=sides;s++){
   const a=2*Math.PI*s/sides,acc=folds.reduce((sum,[t,w,amp],f)=>{const b=(u-t-.018*Math.sin(a*(1+f%2)+1.4*f+phase))/w;return sum+amp*(Math.exp(-b*b)-.58*Math.exp(-((b-1.06)**2)));},0);
   const rr=radius*(1+acc+.018*Math.sin(4*a+u*3));
   vertices.push(rr*Math.cos(a),u,rr*.91*Math.sin(a));
   const shade=.94+.07*Math.cos(a-.5)+acc*.45+.016*Math.sin(u*43);
   if(s===12||s===13){colors.push(col.r*1.35,col.g*1.35,col.b*1.35);}
   else colors.push(col.r*shade,col.g*shade,col.b*shade);
   uv.push(s/sides,u);
   if(i<rings&&s<sides){const n=i*(sides+1)+s;idx.push(n,n+sides+1,n+1,n+1,n+sides+1,n+sides+2);}
  }
 }
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(vertices,3));g.setAttribute('color',new T.Float32BufferAttribute(colors,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(idx);g.computeVertexNormals();
 return item(group,g,cloth);
}
function aim(o,a,b){const d=b.clone().sub(a);o.position.copy(a);o.quaternion.setFromUnitVectors(up,d.clone().normalize());o.scale.y=d.length();}
export function makeOperator(scene,hand){
 const root=new T.Group();root.name='Operator / articulated jacket sleeve';scene.add(root);
 const fore=tailored(root,[29,35,41,47,51,53,49],'#3d4d55',0),upper=tailored(root,[50,57,61,69,72,71,64],'#485861',1);
 const shoulderYoke=tailored(root,[62,70,82,94],'#485861',1);
 const band=tailored(root,[30,32,36],'#253138',1),brace=ball(root,v(),[52,49,51],shell);
 const distal=v(-147,-78,-89),wrist=v(),elbow=v(),shoulder=v(),outerShoulder=v(),dir=v(),bend=v(),cuffEnd=v();
 return function place(visible){
  root.visible=visible;if(!visible)return;
  hand.updateWorldMatrix(true,false);wrist.copy(distal).applyMatrix4(hand.matrixWorld);
  // A kneeling operator shifts his weight with the reach while the elbow stays below the shoulder.
  shoulder.set(wrist.x+264,wrist.y+137,wrist.z+424);
  dir.copy(shoulder).sub(wrist);const d=dir.length();dir.divideScalar(d);
  const forearm=232,upperarm=322,h=(forearm**2-upperarm**2+d*d)/(2*d);
  bend.set(-.03,-1,.02).addScaledVector(dir,-v(-.03,-1,.02).dot(dir)).normalize();
  elbow.copy(wrist).addScaledVector(dir,h).addScaledVector(bend,Math.sqrt(Math.max(0,forearm**2-h*h)));
  aim(fore,wrist,elbow);aim(upper,elbow,shoulder);brace.position.copy(elbow);
  outerShoulder.copy(shoulder).addScaledVector(dir.copy(shoulder).sub(elbow).normalize(),140);
  aim(shoulderYoke,shoulder,outerShoulder);
  cuffEnd.copy(wrist).lerp(elbow,.12);aim(band,wrist,cuffEnd);

 };
}
