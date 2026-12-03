"""Make the continuity board from the actual H2 cut and native P1 contact frame."""
import argparse
import io
from pathlib import Path
import subprocess
from PIL import Image,ImageDraw,ImageOps
from action_inserts import BASE

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--human',type=Path,required=True)
    ap.add_argument('--product',type=Path,required=True);args=ap.parse_args()
    data=subprocess.check_output(['ffmpeg','-v','error','-sseof','-0.17','-i',str(args.human),
                                  '-frames:v','1','-vcodec','png','-f','image2pipe','-'])
    stills=[Image.open(io.BytesIO(data)).convert('RGB'),Image.open(args.product).convert('RGB')]
    result=Image.new('RGB',(1290,393),(23,24,24));draw=ImageDraw.Draw(result)
    for col,(img,label) in enumerate(zip(stills,('H2   /   LIFT THE PAGE','P1   /   PRESS START   -   F30'))):
        x=4+col*643;draw.text((x+3,7),label,fill=(231,232,223))
        result.paste(ImageOps.fit(img,(640,360),method=Image.Resampling.LANCZOS,centering=(.5,.48)),(x,27))
    result.save(BASE/'proof'/'performer-continuity.jpg',quality=95)
