"""The Last Fold. Original miniature copperplate ocean, in hand-folded sheet units."""
import math
import numpy as np

TAU = math.tau
def ease(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)

def channel(y):
    return 2.6*math.sin(y*.113-.5) + 1.2*math.sin(y*.194+.3)

def course(y):
    return channel(y) + 4.2*math.exp(-((y-45)/6.3)**2) + 3.85*float(ease((y-49.)/9.))

def bank_x(y, side):
    return channel(y)+side*(7.4 + 1.4*math.sin(y*.21+side*.8) + .9*math.sin(y*.42+side*2))

def laminated_height(x,y):
    return .045*math.sin(.48*y+.68*x) + .024*math.sin(1.05*y-.42*x)

class Mesh:
    def __init__(self):
        self.triangles=[]

    def tri(self,a,b,c,mat,ink=0):
        a,b,c=(np.asarray(p,dtype=float) for p in (a,b,c))
        norm=np.cross(b-a,c-a)
        norm/=max(1e-10,np.linalg.norm(norm))
        for p in (a,b,c):
            self.triangles.append([*p,*norm,float(mat),float(ink)])

    def quad(self,a,b,c,d,mat,ink=0):
        self.tri(a,b,c,mat,ink)
        self.tri(a,c,d,mat,ink)

    def tube(self,points,radius,mat,ink=0,faces=6):
        """Ribbon nibs, buoy stems, roof seams and the inked edges of the skiff."""
        rings=[]
        for idx,p in enumerate(points):
            p=np.array(p)
            d=np.array(points[min(idx+1,len(points)-1)])-np.array(points[max(idx-1,0)])
            d/=np.linalg.norm(d)+1e-10
            w=np.cross(d,(0,0,1))
            if np.linalg.norm(w)<.01:w=np.array([1.,0,0])
            else:w/=np.linalg.norm(w)
            h=np.cross(d,w)
            rings.append([p+radius*(w*math.cos(i*TAU/faces)+h*math.sin(i*TAU/faces)) for i in range(faces)])
        for a,b in zip(rings,rings[1:]):
            for i in range(faces):
                j=(i+1)%faces
                self.quad(a[i],a[j],b[j],b[i],mat,ink)

    def data(self):
        return np.asarray(self.triangles,dtype='f4')

def shore(mesh,side):
    # Interleaved diagonal ridges retain the cut-paper planes at raking angles.
    rails=(-.35,0,.28,1.4,3.6,5,8,12,17,22,29,38,47,61)
    levels=(-.2,.36,.41,.72,1.2,2.9,1.75,4.7,2.4,8,6,13,8.6,18)
    def point(y,index):
        dist=rails[index]
        octave=math.sin(y*.31+side*.44+index*.68)+.62*math.sin(y*.119+index*1.44)
        x=bank_x(y,side)+side*(dist+.10*dist*math.sin(y*.15+index*.35))
        h=levels[index]*(1+.43*octave)
        return x,y,h
    for n in range(-11,73):
        y=n*2
        for i in range(len(rails)-1):
            a,b,c,d=point(y,i),point(y+2,i),point(y+2,i+1),point(y,i+1)
            code=2 if i==0 else 1
            def triangle(p,q,r,seed):mesh.tri(p,q,r,code,seed) if side<0 else mesh.tri(r,q,p,code,seed)
            seed=i*1.78+side*1.31
            if (n+i)%2:triangle(a,b,c,seed);triangle(a,c,d,seed+.08)
            else:triangle(a,b,d,seed+.05);triangle(b,c,d,seed)
    edge=[point(y/2,1) for y in range(-40,231)]
    mesh.tube(edge,.045,6,0,4)

def curl(mesh,y,side,size):
    """A single engraved sheet rolled back along a coastline, with a visible paper edge."""
    x=bank_x(y,side)+side*1.12
    for k in range(23):
        def point(i,j):
            a=i/23*math.pi*1.58
            w=(j-.5)*size*1.15
            amp=size*(1-.14*abs(j-.5))
            return (x+side*(.28*size*math.sin(a)-.22*(1-math.cos(a))*size)+side*.1*w,
                    y+w+.21*size*math.sin(a),.4+amp*(1-math.cos(a))*.56)
        for j in range(4):
            a,b,c,d=point(k,j/4),point(k+1,j/4),point(k+1,(j+1)/4),point(k,(j+1)/4)
            mesh.quad(a,b,c,d,3,.17*k)
        for r in (0,1):
            mesh.tube([point(k,r),point(k+1,r)],.038,6,0,4)
    mesh.tube([point(23,j/8) for j in range(9)],.045,6)

def spindle(mesh,x,y,z,r,h,mat,seed=0,top=None,n=8):
    r2=r if top is None else top
    a=[(x+r*math.cos(TAU*i/n),y+r*math.sin(TAU*i/n),z) for i in range(n)]
    b=[(x+r2*math.cos(TAU*i/n),y+r2*math.sin(TAU*i/n),z+h) for i in range(n)]
    for i in range(n):
        j=(i+1)%n;mesh.quad(a[i],a[j],b[j],b[i],mat,seed);mesh.tri(b[i],b[j],(x,y,z+h),mat,seed)

def markers(mesh):
    # Folded navigation flags follow the safe lane. Orange is reserved for guidance.
    for k,y in enumerate((3,12,19,26,35,41,53,63,72)):
        sign=(-1)**k
        x=course(y)+sign*(2.6+(k%3)*.36)
        spindle(mesh,x,y,.05,.20,.16,6,top=.37)
        spindle(mesh,x,y,.21,.32,.23,9,top=.16)
        spindle(mesh,x,y,.52,.044,.78,6)
        mesh.tri((x,y,1.34),(x+sign*.48,y-.04,1.13),(x,y,1),9,k*.2)
        # narrow folds in the wake of the fixed marker
        for j in range(2):
            rad=.4+j*.29
            points=[(x+rad*math.cos(t)*1.6,y+rad*math.sin(t),.085) for t in np.linspace(-1.9,2.15,32)]
            mesh.tube(points,.009,7,faces=3)
    x=bank_x(65,1)+1.8;y=65
    spindle(mesh,x,y,0,1.6,1.1,2,top=1.5)
    spindle(mesh,x,y,1.1,.57,2.5,3,top=.42)
    spindle(mesh,x,y,3.6,.42,.65,4,top=.42)
    spindle(mesh,x,y,4.25,.48,.42,1,top=.47)
    spindle(mesh,x,y,4.67,.62,.52,4,top=.04)

def world():
    mesh=Mesh()
    shore(mesh,-1);shore(mesh,1)
    for y,s,size in ((-2,-1,3.5),(8,1,5),(18,-1,5.8),(25,1,3.1),(31,-1,6.8),(48,-1,4.7),(57,-1,4.4)):
        curl(mesh,y,s,size)
    markers(mesh)
    return mesh.data()

def barrier():
    # Hinged pleats collapse as the last shoreline is opened; coordinates are local to the fold.
    m=Mesh()
    heights=(2.3,3.5,3.25,4.4,3.8,5.2,4,3.85,3.6,2.47,1.95,1.5,.80,.44)
    for i in range(len(heights)-1):
        x0=-10+i*1.5;x1=x0+1.5
        def pt(x,j,z):
            y=(.62 if j%2 else -.12)
            return (x,y+.26*z,z)
        a,b,c,d=pt(x0,i,0),pt(x1,i+1,0),pt(x1,i+1,heights[i+1]),pt(x0,i,heights[i])
        m.quad(a,b,c,d,8,i*1.3)
        top_a=(a[0],a[1]+1.3,-.12);top_b=(b[0],b[1]+1.24,-.12)
        m.quad(d,c,top_b,top_a,2,i)
        m.tube([d,c],.035,3)
    return m.data()

def skiff():
    m=Mesh()
    # The physical folds are represented by two hull sheets and a nested triangular centre fold.
    bow=(0,1.52,.83);stern=(0,-1.4,.71);bottom=(0,.02,.05)
    for s in (-1,1):
        mid=(s*.65,.02,.72)
        f=(s*.49,.63,.33);r=(s*.49,-.69,.29);inner=(s*.45,.04,.53)
        m.tri(bow,f,mid,4,.3);m.tri(stern,mid,r,4,1.3)
        m.quad(mid,f,bottom,r,4,.72);m.tri(mid,bow,inner,5,.55)
        m.tri(stern,mid,inner,5,.9)
        m.tri(bottom,bow,f,4,1.1);m.tri(bottom,r,stern,4,1.1)
        peak=(s*.05,-.10,1.25);fore=(0,.86,.38);aft=(0,-.89,.32)
        m.tri(peak,fore,inner,4,.0);m.tri(peak,inner,aft,5,1)
        for a,b,rad in ((bow,mid,.018),(mid,stern,.018),(aft,peak,.014),(peak,fore,.014)):
            m.tube([a,b],rad,5,faces=4)
    return m.data()

def boat_pose(shot,p):
    if shot==1:y=3+10*p
    elif shot==2:y=13+18*p
    elif shot==3:y=31+9.6*(1-(1-p)**2)
    else:
        run=float(np.clip((p-.39)/.61,0,1))
        y=40.6+.75*float(ease(p/.43))+16.65*(.19*run+.81*float(ease(run)))
    x=course(y)
    yaw=-math.atan((course(y+.1)-course(y-.1))/.2)
    return x,y,yaw

def camera(shot,p,vertical):
    x,y,a=boat_pose(shot,p)
    pt=np.array([x,y,.5])
    if shot==1:
        offset=np.array([-3.8+.9*p,-9.4-1.7*p,5.8-3.05*ease(p)])
        focus=pt+[.0,4.6-1.25*p,-.02]
        fov=52-4*p
    elif shot==2:
        offset=np.array([4.25-5.7*ease(p),-6.3+.55*p,2.1+1.35*p])
        focus=pt+[-.02,1.57+.2*p,.22]
        fov=49-5*ease(p)
    elif shot==3:
        offset=np.array([.60-.30*ease(p),-6.5+.25*p,4.05+.7*ease(p)])
        focus=pt+[.42+1.54*ease(p),2.2+.83*p,.38+.58*ease(p)]
        fov=49-3*p
    else:
        rise=float(ease((p-.57)/.43))
        # Swing to starboard. At the match cut the bow runs left to right
        # just as it does in the child's hand above the physical woodcut.
        azimuth=math.radians(-78+82*rise)
        radius=8.54+4.70*rise
        crane=4.+4.40*rise+2.5*math.sin(math.pi*rise)
        offset=np.array([radius*math.cos(azimuth),radius*math.sin(azimuth),crane])
        focus=pt+[.35,2.2-.7*rise,.05]
        fov=50+2*p
    if vertical:
        offset[:2]*=1.30
        offset[2]*=1.30
        fov+=9.0
        focus[1]-=.60
    return pt+offset,focus,fov
