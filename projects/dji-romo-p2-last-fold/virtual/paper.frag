#version 330
in vec3 pos,nrm,local_pos;
in vec4 shadow_pos;
flat in float mat,band;
uniform sampler2D inkgrain,depth_map;
uniform float moment,chapter,opening;
uniform vec2 skiff_xy;
uniform vec3 eye;
out vec4 frag;

const vec3 navy=vec3(.052,.135,.214), etch=vec3(.123,.249,.326), milk=vec3(.925,.879,.747);
const vec3 muted=vec3(.58,.69,.662), warm=vec3(.94,.344,.092), yellow=vec3(.976,.724,.376);
float rule(float a,float width){
    float d=abs(fract(a+.5)-.5);
    float aa=max(.003,fwidth(a)*.68);
    return (1.-smoothstep(width-aa,width+aa,d))*(1.-smoothstep(.33,.83,aa));
}
float course(float y){
    return 2.6*sin(y*.113-.5)+1.2*sin(y*.194+.3)+4.2*exp(-pow((y-45.)/6.3,2.))+3.85*smoothstep(49.,58.,y);
}
float channel(float y){return 2.6*sin(y*.113-.5)+1.2*sin(y*.194+.3);}
float noise_at(vec2 uv){return texture(inkgrain,uv).r;}
float shadow(){
    vec3 s=shadow_pos.xyz/shadow_pos.w*.5+.5;
    if(any(lessThan(s,vec3(0)))||any(greaterThan(s,vec3(1))))return 1.;
    float answer=0.;
    for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){
        float d=texture(depth_map,s.xy+vec2(x,y)/2048.).r;
        answer+=smoothstep(s.z-.0017,s.z-.00035,d);
    }
    return answer/9.;
}
vec3 paper(vec3 p,vec3 n,float seed){
    float scale=mix(.87,1.01,noise_at(p.xy*.031));
    float key=clamp(dot(n,normalize(vec3(-.46,-.45,.78)))*.54+.49,.18,1.);
    float vintage=.36+.22*sin(seed);
    vec3 col=mix(vec3(.25,.395,.454),milk*(.94+.047*cos(seed*1.3)),key);
    vec2 uv=p.xy+vec2(.20,.85)*p.z;
    float strata=p.z*1.75+p.x*.035+p.y*.086+.24*sin(uv.y*.82)+.10*sin(uv.x*2.4);
    float h1=rule(strata*2.6,.093);
    float h2=rule((uv.x*.66+uv.y*.96)*3.7+.22*sin(p.z*2.),.080);
    col=mix(col,etch,h1*(.27+.34*(1.-key)));
    col=mix(col,navy,h2*(.13+.30*(1.-key))*smoothstep(.40,.83,noise_at(uv*.062+seed)));
    col=mix(col,milk,rule(strata*.63+.06,.035)*.46);
    float plate=rule(uv.x*1.9-uv.y*.37+.15*sin(uv.y*.92),.04);
    col*=1.-plate*vintage*(1.-key);
    return col*scale;
}
vec3 sea(){
    vec2 p=pos.xy;
    float swell=p.y*.41+p.x*.17+.43*sin(p.x*.76+p.y*.26)+.24*sin(p.x*1.19-p.y*.33);
    float currents=.80*sin(p.x*.36+p.y*.15)+.22*sin(p.x*.82-p.y*.36);
    float field=.34*sin(swell)+.30*noise_at(p*.043);
    vec3 col=mix(navy,vec3(.113,.292,.383),smoothstep(-.32,.55,field));
    float stroke=rule(swell*8.3+.28*sin(p.x*.91+p.y*.52),.092);
    float broken=smoothstep(-.26,.46,sin(p.x*2.5+p.y*1.4+currents*3.) + .48*sin(p.x*5.2));
    col=mix(col,vec3(.49,.66,.67),stroke*(.29+.56*broken));
    col=mix(col,vec3(.58,.739,.716),rule(swell*2.75+.18,.065)*(.20+.55*broken));
    col=mix(col,navy,rule(swell*8.3+.52,.045)*.53);
    float curl=sin(p.x*.73+.85*sin(p.y*.34))*1.3+.69*sin(p.y*.69-p.x*.22)+.32*sin(p.y*.82+p.x*.43);
    float comb=smoothstep(.82,1.37,curl);
    col=mix(col,vec3(.70,.784,.74),rule(curl*4.2+.09*sin(p.x*1.3),.085)*comb*.70);
    float bank=abs(p.x-channel(p.y));
    col*=1.-.24*smoothstep(4.8,8.5,bank);
    float cap=-.3+sin(p.x*7.7+p.y*5.8)*sin(p.x*4.-p.y*10.1);
    col=mix(col,milk,.32*comb*smoothstep(.46,.69,cap)*(1.-min(fwidth(cap),1.)));
    float teaEdge=abs(p.y-44.7-p.x*.085-.37*sin(p.x*.76)-.22*sin(p.x*1.66));
    float tide=(1.-smoothstep(.16,1.38,teaEdge))*(1.-opening);
    col=mix(col,vec3(.42,.26,.19),tide*.63);
    col=mix(col,vec3(.72,.49,.28),tide*.45*rule(teaEdge*4.,.095));
    // Pressed copper nautical chart. The route beyond the tear only develops after the sweep.
    float pathX=p.x-course(p.y);
    float visible=1.-smoothstep(42.,43.,p.y);
    if(chapter>3.5)visible=max(visible,1.-smoothstep(42.+opening*40.,43.+opening*40.,p.y));
    float aa=max(fwidth(pathX),.012);
    float core=1.-smoothstep(.040-aa,.040+aa,abs(pathX));
    float parallel=1.-smoothstep(.012-aa,.012+aa,abs(abs(pathX)-.19));
    float dash=smoothstep(.12,.32,fract(p.y*.78));
    col=mix(col,yellow,core*visible*.96);
    col=mix(col,vec3(.70,.47,.25),parallel*visible*dash*.84);
    // White wakes are cut into the plate behind the skiff.
    vec2 aft=p-skiff_xy;
    col*=1.-exp(-dot(aft,aft*vec2(3.4,1.25)))*.43;
    float back=max(-aft.y,0.);
    float wakeEnv=exp(-back*.40)*smoothstep(.05,.55,back)*(1.-smoothstep(4.,5.,back));
    float wakes=rule((abs(aft.x)-.39*back)*3.4,.11)*smoothstep(1.35,.12,abs(abs(aft.x)-.41*back));
    col=mix(col,milk,wakes*wakeEnv*.75);
    if(chapter>3.5){
        vec2 v=p-vec2(course(45.)+1.3,44.);
        float ang=atan(v.y,-v.x);
        float front=-.66+opening*2.15;
        float env=exp(-pow((ang-front)/.105,2.))*smoothstep(.15,.8,length(v))*(1.-smoothstep(6.,10.,length(v)));
        col=mix(col,yellow,env*(.28+.45*rule(length(v)*2.3,.10))*sin(opening*3.14159));
    }
    return col;
}
void main(){
    vec3 n=normalize(nrm);
    vec3 p=pos;
    vec3 col;
    if(mat<.5)col=sea();
    else if(mat<1.5)col=paper(p,n,band);
    else if(mat<2.5){
        col=mix(etch,milk,.37+.20*cos(band*1.1));
        col=mix(col,navy,rule(p.z*11.+.12*sin(p.y),.14)*.75);
        col=mix(col,milk,rule(p.z*5.5+.47,.09)*.7);
    }else if(mat<3.5){
        float k=clamp(.63+.32*dot(n,normalize(vec3(-.3,-.45,.7))),0.,1.);
        col=mix(muted,milk,k);
        float f=p.z*3.+.15*sin(p.y*.6)+.20*p.x;
        col=mix(col,etch,rule(f,.096)*.65);
        col=mix(col,etch,rule(f*2.6+.15,.055)*smoothstep(.22,.7,noise_at(p.xy*.065))*.43);
    }else if(mat<5.5){
        float tone=clamp(.50+.30*dot(n,normalize(vec3(-.65,-.48,.61)))+.13*cos(band),0.,1.);
        col=mat<4.5?mix(vec3(.58,.148,.048),vec3(1.,.495,.134),tone):mix(vec3(.69,.27,.091),vec3(1.,.816,.554),tone);
        float h=rule((local_pos.y+.59*local_pos.z)*20.+local_pos.x*6.,.07);
        col=mix(col,vec3(.43,.20,.11),h*.22);
    }else if(mat<6.5)col=navy;
    else if(mat<7.5)col=mix(muted,milk,.35);
    else if(mat<8.5){
        col=mix(vec3(.28,.173,.129),vec3(.65,.391,.214),.47+.35*cos(band));
        float bark=local_pos.z*4.+.21*sin(local_pos.x*1.6)+.32*local_pos.x;
        col=mix(col,navy,rule(bark,.105)*.68);
        col=mix(col,yellow,rule(bark*.5+.25,.065)*.37);
        col=mix(col,milk,.15*rule(local_pos.x*6.2+.45*local_pos.z,.09));
    }else{
        float marked=1.-smoothstep(3.1,10.,abs(p.y-skiff_xy.y));
        col=mix(muted*.85+milk*.10,warm,.16+.82*marked);
    }
    float sh=shadow();
    col=mix(col*(mat<.5?vec3(.51,.62,.72):vec3(.63,.71,.77)),col,sh);
    float mist=clamp((length(pos-eye)-27.)/110.,0.,.53);
    col=mix(col,vec3(.652,.728,.707),mist);
    vec2 surf=abs(n.z)>.65?pos.xy:(abs(n.x)>abs(n.y)?pos.yz:pos.xz);
    float grain=noise_at(surf*.21)*.52+noise_at(surf*.054)*.48;
    col+=(grain-.5)*.055;
    frag=vec4(col,1);
}
