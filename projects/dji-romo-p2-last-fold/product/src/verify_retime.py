"""Compare a moving midpoint in each retimed shot with its evaluated Blender source."""
import json
from pathlib import Path
import cv2
import numpy as np
from action_inserts import BASE, SHOTS, source_at


def ssims(a,b):
    x=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype(np.float32)
    y=cv2.cvtColor(b,cv2.COLOR_BGR2GRAY).astype(np.float32)
    def blur(x):return cv2.GaussianBlur(x,(11,11),1.5)
    a=blur(x);b=blur(y)
    va=blur(x*x)-a*a;vb=blur(y*y)-b*b;cov=blur(x*y)-a*b
    fine=((2*a*b+6.5025)*(2*cov+58.5225))/((a*a+b*b+6.5025)*(va+vb+58.5225))
    return round(float(fine.mean()),5)

result=[]
for layout in ('wide','vertical'):
    for shot in SHOTS:
        frame=38
        estimate=cv2.imread(str(BASE/'work'/('retime-'+shot+'-'+layout)/f'f_{frame:04}.jpg'))
        source=cv2.imread(str(BASE/'work'/('qa-'+shot+'-'+layout)/f'f_{frame:04}.jpg'))
        assert source is not None and estimate is not None
        result.append({'shot':shot,'layout':layout,'edit_frame_one_based':frame,'source_frame':source_at(shot,frame-1),
                       'luma_ssim':ssims(estimate,source),
                       'rgb_mean_absolute_error_8bit':round(float(cv2.absdiff(estimate,source).mean()),3)})
(BASE/'proof'/'retime-sample-fidelity.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
