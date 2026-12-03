"""Render original ink-and-paper 3D virtual-world inserts. Requires NumPy, ModernGL, Pillow and FFmpeg."""
import argparse
from pathlib import Path
import json,math,subprocess,time
import moderngl as gl
import numpy as np
from PIL import Image,ImageDraw
import paper_world as art

ROOT=Path(__file__).resolve().parent
DURATIONS={1:4,2:4,3:4,4:5}
IDENTITY=np.eye(4,dtype='f4')
FPS=24
def normalize(a):
    a=np.array(a,dtype=float)
    return a/np.linalg.norm(a)
def look(eye,at):
    f=normalize(at-eye);s=normalize(np.cross(f,(0,0,1)));u=np.cross(s,f)
    view=np.eye(4);view[:3,:3]=[s,u,-f];view[:3,3]=-view[:3,:3]@eye
    return view
def perspective(fov,aspect,near=.09,far=208.):
    f=1/math.tan(math.radians(fov)*.5)
    a=np.zeros((4,4));a[0,0]=f/aspect;a[1,1]=f
    a[2,2]=(far+near)/(near-far);a[2,3]=2*far*near/(near-far);a[3,2]=-1
    return a
def uniform_matrix(p,name,a):
    p[name].write(np.asarray(a.T,dtype='f4').tobytes())
def s_matrix(size):
    a=np.eye(4);a[:3,:3]*=size;return a
def rot(axis,r):
    a=np.eye(4);i,j=([1,2],[2,0],[0,1])[axis]
    a[i,i]=a[j,j]=math.cos(r);a[i,j]=-math.sin(r);a[j,i]=math.sin(r)
    return a
def trans(x,y,z):
    a=np.eye(4);a[:3,3]=[x,y,z];return a

class Studio:
    def __init__(self):
        c=self.ctx=gl.create_standalone_context(require=330)
        self.main=c.program(vertex_shader=(ROOT/'paper.vert').read_text(),fragment_shader=(ROOT/'paper.frag').read_text())
        self.depth=c.program(vertex_shader='''#version 330
            in vec3 v_pos;uniform mat4 vp,model;void main(){gl_Position=vp*model*vec4(v_pos,1);}''',
            fragment_shader='#version 330\nuniform float object_id;out vec4 out_id;void main(){out_id=vec4(vec3(object_id),1);}')
        self.sky=c.program(vertex_shader='''#version 330
            in vec2 p;out vec2 uv;void main(){gl_Position=vec4(p,1,1);uv=p*.5+.5;}''',
            fragment_shader=(ROOT/'sky.frag').read_text())
        self.skyvao=c.simple_vertex_array(self.sky,c.buffer(np.array([[-1,-1],[3,-1],[-1,3]],dtype='f4')),'p')
        def obj(arr):
            buf=c.buffer(arr.tobytes())
            return (c.vertex_array(self.main,[(buf,'3f 3f 1f 1f','v_pos','v_nrm','v_mat','v_band')]),
                    c.vertex_array(self.depth,[(buf,'3f 20x','v_pos')]))
        water=art.Mesh()
        water.quad((-93,-30,0),(93,-30,0),(93,155,0),(-93,155,0),0)
        self.water=obj(water.data());self.world=obj(art.world());self.boat=obj(art.skiff());self.breaker=obj(art.barrier())
        rng=np.random.default_rng(70131)
        grain=(np.clip(rng.normal(.53,.22,(512,512))+.08*np.roll(rng.normal(0,.15,(512,512)),2,axis=1),0,1)*255).astype('u1')
        tex=self.grain=c.texture((512,512),1,grain.tobytes());tex.build_mipmaps();tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
        self.shadow=c.depth_texture((2048,2048));self.shadow.compare_func='';self.shadow.filter=(gl.NEAREST,gl.NEAREST)
        self.shadow.repeat_x=False;self.shadow.repeat_y=False
        self.sun=c.framebuffer(depth_attachment=self.shadow)
        self.main['inkgrain']=0;self.main['depth_map']=1;self.sky['inkgrain']=0
        self.buffers={}
        print('Rasterizer:',c.info['GL_RENDERER'],flush=True)

    def frame(self,shot,t,w,h,mask=None):
        c=self.ctx
        if (w,h) not in self.buffers:
            color=c.renderbuffer((w,h),components=3,samples=4)
            depth=c.depth_renderbuffer((w,h),samples=4)
            color_out=c.renderbuffer((w,h),components=3)
            self.buffers[(w,h)]=(c.framebuffer(color,depth_attachment=depth),c.framebuffer(color_out))
        fbo,out=self.buffers[(w,h)]
        vertical=h>w
        eye,target,fov=art.camera(shot,t,vertical)
        vp=perspective(fov,w/h)@look(eye,target)
        x,y,yaw=art.boat_pose(shot,t)
        phase=y*.91
        boat=trans(x,y,.012+.015*math.sin(phase))@rot(2,yaw)@rot(0,.026*math.sin(phase*.72))@rot(1,.05*math.cos(phase))@np.diag([1.48,1.66,1.06,1.])
        if shot in (3,4):
            # Match the centre of the paper skiff to the mother's book on the last cut.
            center=vp@boat@np.array([0.,0.,.58,1.])
            uv=center[:2]/center[3]*.5+.5
            if shot==4:shift=(np.array([.44,.47])-uv)*2.*float(art.ease((t-.65)/.35))
            else:shift=(np.array([.41,.35])-uv)*2.*(.55+.45*float(art.ease(t)))
            vp[0]+=vp[3]*shift[0]
            vp[1]+=vp[3]*shift[1]
        opening=float(art.ease((t-.025)/.375)) if shot==4 else 0.
        gate=trans(art.channel(45),45,-.04-.23*opening)@rot(0,-opening*1.565)
        instances=((self.world,IDENTITY),(self.breaker,gate),(self.boat,boat))
        if mask:
            fbo.use();fbo.clear(0,0,0,1,depth=1);c.enable(gl.DEPTH_TEST);uniform_matrix(self.depth,'vp',vp)
            for duo,model in ((self.water,IDENTITY),*instances):
                hero=duo is self.boat
                if mask=='solo' and not hero:continue
                self.depth['object_id']=float(hero);uniform_matrix(self.depth,'model',model);duo[1].render()
            c.copy_framebuffer(out,fbo)
            return np.frombuffer(out.read(components=1,alignment=1),dtype='u1').reshape(h,w)[::-1]>127
        sun_target=np.array([round(x),round(y)+4.,0.])
        light_eye=sun_target+np.array([-24.,-33.,44])
        clip=np.diag([1/30,1/30,-2/100,1.])
        clip[2,3]=-1
        light_vp=clip@look(light_eye,sun_target)
        self.sun.use();self.sun.clear(depth=1);c.enable(gl.DEPTH_TEST)
        uniform_matrix(self.depth,'vp',light_vp)
        for duo,model in instances:
            uniform_matrix(self.depth,'model',model);duo[1].render()
        fbo.use();fbo.clear(0,0,0,1,depth=1)
        c.disable(gl.DEPTH_TEST)
        self.grain.use(0);uniform_matrix(self.sky,'inv_vp',np.linalg.inv(vp));self.sky['eye']=tuple(eye);self.skyvao.render()
        c.enable(gl.DEPTH_TEST)
        self.shadow.use(1);uniform_matrix(self.main,'vp',vp);uniform_matrix(self.main,'sun_vp',light_vp)
        self.main['eye']=tuple(eye);self.main['chapter']=shot;self.main['opening']=opening;self.main['skiff_xy']=(x,y)
        for duo,model in ((self.water,IDENTITY),*instances):
            uniform_matrix(self.main,'model',model);duo[0].render()
        c.copy_framebuffer(out,fbo)
        return out.read(components=3,alignment=1)

def encode(studio,shot,format,scale,folder):
    vertical=format=='vertical'
    w,h=(1080,1920) if vertical else (1920,1080)
    w,h=2*round(w*scale/2),2*round(h*scale/2)
    path=folder/f'v{shot}-{format}.mp4'
    staging=path.with_name(path.stem+'-writing.mp4')
    filters='vflip,scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    command=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate',str(FPS),'-i','pipe:0','-vf',filters,'-c:v','libx264','-crf','15','-preset','veryfast','-threads','4','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',str(staging)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as producer:
        total=DURATIONS[shot]*FPS
        for i in range(total):
            producer.stdin.write(studio.frame(shot,i/(total-1),w,h))
        producer.stdin.close()
        if producer.wait()!=0:raise RuntimeError('FFmpeg stopped')
    staging.replace(path)
    print(path.name,path.stat().st_size,flush=True)

def keys(studio):
    for fmt in ('wide','vertical'):
        w,h=(1280,720) if fmt=='wide' else (720,1280)
        photos=[]
        for shot,t in enumerate((.44,.71,.88,.70),start=1):
            raw=studio.frame(shot,t,w,h)
            img=Image.frombytes('RGB',(w,h),raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            img.save(ROOT/f'v{shot}-{fmt}-style.jpg',quality=94,subsampling=0)
            photos.append(img.resize((w//2,h//2),Image.Resampling.LANCZOS))
        board=Image.new('RGB',(w,h))
        for i,img in enumerate(photos):board.paste(img,(i%2*w//2,i//2*h//2))
        board.save(ROOT/f'style-{fmt}.jpg',quality=92)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=('style','proxy','final'))
    ap.add_argument('--shot',choices=[1,2,3,4],type=int,nargs='+',default=[1,2,3,4])
    ap.add_argument('--layout',nargs='+',choices=['wide','vertical'],default=['wide','vertical'])
    args=ap.parse_args()
    studio=Studio()
    if args.mode=='style':keys(studio);return
    folder=ROOT if args.mode=='final' else ROOT/'proxy';folder.mkdir(exist_ok=True)
    for shot in args.shot:
        for fmt in args.layout:encode(studio,shot,fmt,1 if args.mode=='final' else .333333,folder)
if __name__=='__main__':main()
