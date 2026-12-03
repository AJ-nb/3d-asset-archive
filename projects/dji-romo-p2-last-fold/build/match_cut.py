"""Validate the cut between the animated sea and the orange boat on the printed page."""
import json

import cv2
import numpy as np
from editor import Source, ROOT, FPS
from PIL import Image, ImageDraw
from delivery import font

def boat(frame):
    h,w=frame.shape[:2]
    hsv=cv2.cvtColor(frame,cv2.COLOR_BGR2HSV)
    # Printed vermilion facets; exclude cyan water, peach skin, and the oak background.
    mask=(hsv[:,:,0]<17)&(hsv[:,:,1]>179)&(hsv[:,:,2]>98)
    mask[:int(h*.32)]=False
    mask[int(h*.82):]=False
    mask[:,:int(w*.19)]=False
    mask[:,int(w*.82):]=False
    mask=cv2.morphologyEx(mask.astype('uint8'),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    num,ids,stats,centers=cv2.connectedComponentsWithStats(mask)
    target=1+int(stats[1:,cv2.CC_STAT_AREA].argmax())
    x,y,bw,bh,area=stats[target];cx,cy=centers[target]
    return {'cx':round(cx/w,4),'cy':round(cy/h,4),'width':round(bw/w,4),'height':round(bh/h,4),'pixels':int(area)}

def report():
    out={}
    board=Image.new('RGB',(1058,706),'#142832')
    pencil=ImageDraw.Draw(board)
    pencil.text((22,8),'纸船靠岸',font=font('simsun.ttc',33),fill='#f2e6cb')
    pencil.text((197,24),'MATCH CUT   /   00:40',font=font('consola.ttf',17),fill='#df956d')
    for layout,size in [('wide',(960,540)),('vertical',(540,960))]:
        old=Source('v4',layout,False,size,120)
        home=Source('h4',layout,False,size,96)
        frames=[old.frame(119),home.frame(0),home.frame(12)]
        out[layout]=dict(zip(('virtual_last','home_first','home_12'),map(boat,frames)))
        tw,th=(334,188) if layout=='wide' else (210,374)
        y=64 if layout=='wide' else 288
        for i,(frame,name) in enumerate(zip(frames,('折页内 · 最后一帧','现实 · 第一帧','现实 · 半秒后'))):
            x=20+i*342
            rgb=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
            board.paste(rgb.resize((tw,th),Image.Resampling.LANCZOS),(x,y))
            pencil.text((x,y+th+3),name,font=font('msyh.ttc',15),fill='#e0dbcb')
        old.close();home.close()
    board.save(ROOT/'proof'/'boat-match.jpg',quality=95,subsampling=0)
    return out
if __name__=='__main__':
    values=report()
    print(json.dumps(values,indent=2))
    (ROOT/'proof'/'boat-match.json').write_text(json.dumps(values,indent=2)+'\n',encoding='utf8')

