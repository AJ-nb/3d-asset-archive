import * as THREE from 'three';

// Shading study from the guide's white quarter view. The 19 mm UV tile is
// inherited from the construction mesh; yarn gauge and finish are estimates.
export function yarnFinish(source){
  const porous=source.alphaTest>0;
  const n=256, color=new Uint8Array(n*n*4), normal=new Uint8Array(n*n*4),height=new Float32Array(n*n);
  const tau=Math.PI*2;
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const u=(x+.5)*4/n,v=(y+.5)*2/n, i=y*n+x;
    // A warp snakes through each crossover; alternating wales cross out of phase.
    const wale=Math.floor(u), parity=wale%2;
    const rowV=v+parity*.44+.055*Math.cos(tau*u);
    const row=Math.floor(rowV), dy=rowV-row-.5;
    const centre=.50+.095*Math.sin(tau*(v+parity*.5))+.025*Math.sin(tau*(2*v+u));
    const dx=u-wale-centre;
    const r=(Math.abs(dx)/.28)**2.45+(Math.abs(dy)/.395)**2.1;
    const a=r**.47;
    const rim=Math.exp(-((a-1.19)**2)/.15);
    const warp=Math.exp(-((Math.abs(dx)-.365)**2)/.014);
    const interlace=.5+.5*Math.cos(tau*(2.8*dx+dy*.58+.16*Math.sin(tau*dy)));
    const twist=.5+.5*Math.sin(tau*(10*u+10*v)+1.4*Math.sin(tau*v));
    const hole=Math.max(0,1-Math.min(1,a));
    const grain=2.0*Math.sin(tau*(36*u+13*v))*Math.cos(tau*(u+26*v));
    const brightness=Math.max(50,Math.min(205,102+27*warp+40*rim+19*interlace+14*twist-45*hole+grain));
    let alpha=255;
    if(porous){const op=Math.max(0,Math.min(1,(a-.38)/.22));alpha=Math.round(255*op);}
    color.set([brightness,brightness*.995,brightness*.976,alpha],4*i);
    height[i]=.17+.23*warp+.30*rim+.11*interlace+.055*twist-.18*hole;
  }
  const h=(x,y)=>height[((y+n)%n)*n+(x+n)%n];
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const nx=(h(x-1,y)-h(x+1,y))*2.7,ny=(h(x,y-1)-h(x,y+1))*2.7,l=Math.hypot(nx,ny,1);
    normal.set([Math.round(127.5+127.5*nx/l),Math.round(127.5+127.5*ny/l),Math.round(127.5+127.5/l),255],4*(y*n+x));
  }
  function tex(data,label,albedo){
    const t=new THREE.DataTexture(data,n,n);
    t.name=(porous?'Open mesh':'Support fabric')+' / '+label;t.wrapS=t.wrapT=THREE.RepeatWrapping;
    t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.magFilter=THREE.LinearFilter;
    t.anisotropy=12;if(albedo)t.colorSpace=THREE.SRGBColorSpace;t.needsUpdate=true;return t;
  }
  const m=source.clone();m.name=porous?'灰白网面 · 开孔':'灰白承托织面';
  m.map=tex(color,'yarn colour',true);m.normalMap=tex(normal,'yarn relief',false);m.normalScale.set(.36,.36);
  m.roughness=.88;m.userData={construction:'Procedural textile based on reference appearance',tileMm:19};
  return m;
}


