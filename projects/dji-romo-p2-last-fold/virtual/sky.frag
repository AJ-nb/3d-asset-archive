#version 330
in vec2 uv;
uniform mat4 inv_vp;
uniform vec3 eye;
uniform sampler2D inkgrain;
out vec4 frag;
void main(){
    vec4 world=inv_vp*vec4(uv*2.-1.,.90,1);
    vec3 ray=normalize(world.xyz/world.w-eye);
    vec2 a=vec2(atan(ray.x,ray.y),asin(ray.z));
    float light=smoothstep(-.07,.50,a.y);
    vec3 col=mix(vec3(.821,.821,.716),vec3(.954,.906,.772),light);
    float strata=.5+.28*sin(31.*a.x+5.6*sin(a.x*7.))+ .2*sin(a.x*14.-1.);
    float lower=.08+.08*strata;
    float coast=smoothstep(lower+.004,lower-.002,a.y);
    col=mix(col,vec3(.50,.628,.636),coast*.65);
    float farther=.13+.05*sin(a.x*11.)+.042*sin(a.x*19.+.5);
    col=mix(col,vec3(.68,.744,.712),smoothstep(farther+.004,farther-.002,a.y)*(1.-coast)*.82);
    vec2 centred=a-vec2(.10,.255);
    float r=length(centred);
    float sun=1.-smoothstep(.077,.0785,r);
    float lines=smoothstep(-.5,.6,cos((a.y+centred.x*.05)*1200.));
    vec3 orb=mix(vec3(.876,.575,.315),vec3(.92,.477,.222),.30+.36*lines);
    col=mix(col,orb,sun*.92);
    float wave=a.y*82.+1.6*sin(6.3*a.x)+2.4*sin(a.x*13.);
    float dist=abs(fract(wave)-.5);
    float engrave=1.-smoothstep(.04,.12,dist);
    float cloud=smoothstep(.31,.82,cos(a.x*11.-a.y*37.)*.6+sin(a.x*3.5+a.y*22.)*.47);
    col=mix(col,vec3(.53,.63,.624),engrave*cloud*(1.-sun)*.53);
    col+=(texture(inkgrain,a*1.5).r-.5)*.041;
    frag=vec4(col,1);
}
