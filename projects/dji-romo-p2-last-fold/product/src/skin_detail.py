"""Original seamless fine skin relief for the shot's adult fingertip, in millimetres."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter

def make(path):
    w,h=2304,1152
    u,a=np.meshgrid(np.linspace(-8,84,w,dtype=np.float32),np.linspace(2*np.pi,0,h,dtype=np.float32))
    dorsal=(1+np.sin(a))*.5
    az=np.arctan2(np.sin(a-1.5*np.pi),np.cos(a-1.5*np.pi))*7
    rho=np.sqrt(((u-2.8)*.93)**2+(az+.8*np.sin(u*.15))**2+.4)
    ridges=np.cos(2*np.pi*(rho/.48+.075*np.sin(az*.79)+.025*np.sin(u*.85)))
    side=(1-dorsal**2)*np.exp(-((u-3)/19)**2)
    height=.52+.18*ridges*side
    # Dorsal interphalangeal wrinkles bow and divide asymmetrically.
    signed=(a-np.pi*.5+np.pi)%(2*np.pi)-np.pi
    for center,power,width in [(14.8,.19,.21),(16.2,.28,.26),(17.6,.21,.23),(19.3,.09,.24),
                               (36,.11,.22),(37.8,.24,.31),(39.7,.21,.3),(41.1,.11,.26)]:
        axis=center+1.5*signed**2+.32*np.sin(signed*4.4+center)
        reach=np.exp(-(signed/1.17)**4)
        height-=power*reach*np.exp(-((u-axis)/width)**2)
        height+=.42*power*reach*np.exp(-((u-axis-.33)/(.43+width))**2)
    # Fine diamond-like dorsum texture and low level pores.
    arc=a*7
    lanes=np.cos((u+.44*arc+.35*np.sin(arc*1.25))*9.5)
    crosses=np.cos((u-.68*arc+.3*np.sin(u*.78))*7.5)
    height-=.06*dorsal*(np.clip((lanes-.64)*2.8,0,1)+np.clip((crosses-.69)*2.8,0,1))
    rng=np.random.default_rng(8967);height+=rng.normal(0,.023,height.shape)
    # Transfer the local wrinkle contrast, without the lighting gradient, from
    # the same film performer. The original square is on the dorsal thumb joint.
    sample=Path(__file__).with_name('actor-skin-sample.png')
    imported=np.zeros_like(height)
    if sample.is_file():
        photo=Image.open(sample).convert('L')
        fine=(np.asarray(photo,dtype=np.float32)-np.asarray(photo.filter(ImageFilter.GaussianBlur(4.4)),dtype=np.float32))/255
        cross=np.clip(signed*19,-24,24)
        sx=np.rint(92-(u-17)*4.4+.43*cross).astype(int).clip(0,fine.shape[1]-1)
        sy=np.rint(65-(u-17)*1.95-.90*cross).astype(int).clip(0,fine.shape[0]-1)
        reach=np.exp(-(signed/1.2)**4)*np.exp(-((u-19)/15)**4)
        imported=fine[sy,sx]*reach
        height+=1.8*imported
    albedo=np.clip(.52+.57*(height-.52-.14*ridges*side)+1.35*imported,0,1)
    Image.fromarray((albedo*255).astype('uint8')).save(path.with_name('skin-pigment.png'))
    Image.fromarray((np.clip(height,0,1)*255).astype('uint8')).save(path)

if __name__=='__main__':make(Path(__file__).with_name('skin-relief.png'))
