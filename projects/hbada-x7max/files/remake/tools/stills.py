"""Extract publication stills and web poster frames from the locked delivery encodes."""
from pathlib import Path
from io import BytesIO
import subprocess
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'stills'
out.mkdir(exist_ok=True)
shots=[('wide',21.95,'wide-cover.webp'),('tall',11.43,'tall-cover.webp'),
       ('wide',.68,'rejected.png'),('wide',4.65,'hold.png'),('wide',12.05,'rail.png'),
       ('wide',15.7,'receipt.png'),('wide-clean',22.25,'star-white.png')]
for fmt,t,name in shots:
    frame=subprocess.check_output(['ffmpeg','-hide_banner','-loglevel','error','-ss',str(t),'-i',str(ROOT/'film'/f'{fmt}.mp4'),'-frames:v','1','-vf','scale=in_color_matrix=bt709:out_range=pc,format=rgb24','-vcodec','png','-f','image2pipe','-'])
    im=Image.open(BytesIO(frame))
    if name.endswith('.webp'):im.save(out/name,quality=90,method=5)
    else:im.save(out/name,optimize=True)
    print(name,im.size)
