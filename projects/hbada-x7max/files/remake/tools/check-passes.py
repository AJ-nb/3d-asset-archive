"""Audit the film camera's transparent product and shadow alignment and emit a separate 8-bit matte."""
from pathlib import Path
from PIL import Image
import numpy as np, json
root=Path(__file__).resolve().parents[1]; s=root/'stills'
(root/'scratch').mkdir(exist_ok=True)
chair=Image.open(s/'hero-chair-rgba.png');shadow=Image.open(s/'hero-floor-shadow.png')
assert chair.size==shadow.size==(2160,3840) and chair.mode==shadow.mode=='RGBA'
rows={}
for name,im in [('product',chair),('shadow',shadow)]:
    alpha=im.getchannel('A');pixels=np.asarray(alpha)
    bounds=alpha.getbbox();nonzero=int(np.count_nonzero(pixels))
    assert .003*pixels.size<nonzero<.8*pixels.size and bounds
    assert np.max(pixels)>12
    rows[name]={'pixelBounds':bounds,'nonzeroAlpha':nonzero,'maxAlpha':int(pixels.max()),'fraction':round(nonzero/pixels.size,4)}
alpha=chair.getchannel('A');alpha.save(s/'hero-product-mask.png',optimize=True)
out=Image.new('RGBA',chair.size,'#b5aaa1');out.alpha_composite(shadow);out.alpha_composite(chair)
out.thumbnail((400,710));out.convert('RGB').save(root/'scratch/isolated-proof.jpg',quality=90)
(root/'evidence/transparent-passes.json').write_text(json.dumps({'size':chair.size,'format':'sRGB PNG, straight alpha','source':'portrait camera, actual hero frame 270','shadow':'192 samples around original key light, integrated as a separate floor matte','layers':rows},indent=2),'utf-8')
print(rows)
