"""Project a skiff ID matte with and without the other geometry for every delivered frame."""
import json
import numpy as np
from render import ROOT,Studio,DURATIONS,FPS

def inspect():
    studio=Studio()
    report={'method':'384 by 216 landscape and 216 by 384 portrait, four-sample ID mattes, full scene versus isolated boat. Normalized coordinates use top-left origin.','shots':{}}
    for layout in ('wide','vertical'):
        for shot,length in DURATIONS.items():
            w,h=(384,216) if layout=='wide' else (216,384)
            count=length*FPS;rows=[]
            for i in range(count):
                t=i/(count-1)
                solo=studio.frame(shot,t,w,h,mask='solo')
                actual=studio.frame(shot,t,w,h,mask='scene')
                yy,xx=np.nonzero(actual)
                if len(xx):
                    center=[round(float(xx.mean()/w),4),round(float(yy.mean()/h),4)]
                    bounds=[round(float(xx.min()/w),4),round(float(yy.min()/h),4),round(float(xx.max()/w),4),round(float(yy.max()/h),4)]
                else:
                    center=bounds=None
                rows.append({'frame':i,'visible_fraction':round(float(actual.sum()/max(1,solo.sum())),4),'center':center,'bounds':bounds})
            low=min(rows,key=lambda item:item['visible_fraction'])
            case={'start':rows[0],'end':rows[-1],'least_visible':low,'all_frames':rows}
            report['shots'][f'v{shot}-{layout}']=case
            print(f'v{shot}-{layout}','end',case['end'],'worst',low,flush=True)
    (ROOT/'visibility.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

if __name__=='__main__':inspect()
