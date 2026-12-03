"""Build the review page images from project stills and the two native-framing clean masters."""
import argparse
from io import BytesIO
from pathlib import Path
import subprocess
from PIL import Image

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--previs',action='store_true',help='Use storyboard stills as temporary posters')
    args=parser.parse_args()
    root=args.root.resolve()
    out=root/'review';out.mkdir(parents=True,exist_ok=True)
    stills={'assembly.jpg':('01-Assembly.png',1200),'window-light.jpg':('17-Window-light.png',1200),'robot-top.jpg':('02-Robot-top.png',640),
            'station-front.jpg':('03-Station-front.png',640),'robot-profile.jpg':('08-Robot-profile.png',720)}
    for name in ("12-Window-macro","14-Rolling-assembly","15-Service-access","16-Tank-hinge"):
        stills[name+".jpg"]=(name+".png",720)
    for target,(source,maxdim) in stills.items():
        with Image.open(root/'stills'/source) as im:
            rgba=im.convert('RGBA')
            im=Image.new('RGB',rgba.size,'#c8cdd0')
            im.paste(rgba,mask=rgba.getchannel('A'))
            im.thumbnail((maxdim,maxdim), Image.Resampling.LANCZOS)
            im.save(out/target,'JPEG',quality=88,optimize=True)
    for layout in ('wide','vertical'):
        if args.previs:
            src=root/'previs'/layout/'f_0391.jpg'
            im=Image.open(src)
        else:
            src=root/'deliverables'/f'ROMO-P2-{layout}-clean.mp4'
            # Frame 391 in both camera edits. Each poster comes from its own aspect master.
            cmd=['ffmpeg','-nostdin','-v','error','-i',str(src),'-ss','16.25','-frames:v','1',
                 '-f','image2pipe','-c:v','png','pipe:1']
            im=Image.open(BytesIO(subprocess.check_output(cmd)))
        im=im.convert('RGB')
        im.thumbnail((1140,1140), Image.Resampling.LANCZOS)
        im.save(out/('poster-'+layout+'.jpg'),quality=91,optimize=True)

if __name__=='__main__':main()
