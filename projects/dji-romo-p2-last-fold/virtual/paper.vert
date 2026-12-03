#version 330
in vec3 v_pos;
in vec3 v_nrm;
in float v_mat;
in float v_band;
uniform mat4 model, vp, sun_vp;
out vec3 pos, nrm, local_pos;
out vec4 shadow_pos;
flat out float mat, band;
void main(){
    vec4 wp=model*vec4(v_pos,1);
    pos=wp.xyz;
    local_pos=v_pos;
    nrm=normalize(mat3(model)*v_nrm);
    mat=v_mat;
    band=v_band;
    shadow_pos=sun_vp*wp;
    gl_Position=vp*wp;
}
