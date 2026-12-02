"""Render the graphics on the original plates, mix, and validate both release encodes.
From remake/design: python -X utf8 master.py wide|tall|both
Use --sample to inspect the first picture from each completed setup before the full encode.
"""
import argparse
import hashlib
import io
import json
import subprocess
from pathlib import Path
import numpy as np

from PIL import Image,ImageDraw
from graphics import FPS,ROOT,SIZES,TIMES,Layout,stage_frame

SCRIPTS={
    'wide':[(0,33,'交付倒计时。附件版本有误，任务被退回。'),(33,72,'工作群：请补发最终版。'),(72,144,'长按 AI 键 3 秒。'),(144,240,'三分区腰托随姿态贴合。'),(240,312,'手动抽出脚托。'),(312,337,'再将托面翻起。'),(337,360,'在工作台点击“发送终稿”。'),(360,456,'终版已送达，收件人已签收。'),(456,576,'黑白调 X7 Max。把工位切到主场。')],
    'tall':[(0,48,'交付倒计时。附件被退回，请补发最终版。'),(48,120,'长按 AI 键 3 秒。'),(120,180,'三分区腰托随姿态贴合。'),(180,218,'手动抽出脚托。'),(218,240,'翻起托面，再在工作台发送终稿。'),(240,288,'终稿已签收。黑白调 X7 Max，把工位切到主场。')]
}

def fmt_time(n):
    ms=round(n/FPS*1000)
    h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'

def subtitles(fmt):
    text='\n\n'.join(f'{i+1}\n{fmt_time(begin)} --> {fmt_time(end)}\n{copy}' for i,(begin,end,copy) in enumerate(SCRIPTS[fmt]))+'\n'
    (ROOT/'design'/f'{fmt}.zh-CN.srt').write_text(text,encoding='utf-8-sig')

def ff(args):
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)

def packet_hash(path,stream):
    output=subprocess.check_output(['ffmpeg','-hide_banner','-loglevel','error','-i',str(path),'-map',f'0:{stream}:0','-c','copy','-f','streamhash','-hash','sha256','-'],text=True)
    return output.strip().split('=')[-1]

def frame_alpha_hashes(path):
    text=subprocess.check_output(['ffmpeg','-hide_banner','-loglevel','error','-i',str(path),'-map','0:v:0','-an','-pix_fmt','bgra','-c:v','rawvideo','-threads','3','-f','framemd5','-'],text=True)
    return [line.rsplit(',',1)[-1].strip() for line in text.splitlines() if line and not line.startswith('#')]

def export_layer(fmt,source):
    dest=ROOT/'design'/'layers';dest.mkdir(parents=True,exist_ok=True)
    temp=source.parent/f'{fmt}-ffv1.mkv';output=dest/f'{fmt}-graphics.mkv'
    ff(['-i',source,'-map','0:v:0','-an','-c:v','ffv1','-level','3','-coder','1','-context','0','-g','1','-slicecrc','1','-slices','8','-threads','6','-pix_fmt','bgra',temp])
    encoded=probe(temp)['streams'][0]
    if encoded['codec_name']!='ffv1' or encoded['pix_fmt']!='bgra':raise ValueError('Lossless alpha codec mismatch')
    original=frame_alpha_hashes(source);converted=frame_alpha_hashes(temp)
    if len(original)!=TIMES[fmt][-1] or original!=converted:raise ValueError('Decoded BGRA frames changed when exporting the edit layer')
    temp.replace(output)
    return {'file':'layers/'+output.name,'codec':'FFV1 level 3','pixelFormat':'BGRA, straight alpha','fps':24,'identicalDecodedFrames':len(converted),'decodedFrameMD5SequenceSHA256':hashlib.sha256('\n'.join(converted).encode()).hexdigest(),'fileSHA256':hashlib.sha256(output.read_bytes()).hexdigest(),'bytes':output.stat().st_size}

def probe(path,frames=False):
    args=['ffprobe','-v','error']
    if frames:args+=['-count_frames']
    return json.loads(subprocess.check_output([*args,'-show_streams','-show_format','-of','json',str(path)]))

def source(fmt):
    p=ROOT/'plates'/f'{fmt}.mp4'
    tracking=json.loads((ROOT/'plates'/f'tracking-{fmt}.json').read_text(encoding='utf-8-sig'))
    frames=tracking['frames']
    if len(frames)!=TIMES[fmt][-1]:raise ValueError('Tracking length differs from camera edit')
    if any(row.get('frame',i)!=i for i,row in enumerate(frames)):raise ValueError('Tracking is out of order')
    return p,frames

def capture_identity(fmt,plate):
    manifest=json.loads((ROOT/'plates'/f'{fmt}-capture-manifest.json').read_text('utf-8-sig'))
    sha=hashlib.sha256(plate.read_bytes()).hexdigest()
    if not manifest['complete'] or sha!=manifest['video_sha256']:
        raise ValueError('Camera plate differs from the completed capture manifest')
    return {'plateFileSHA256':sha,'lockedCameraBundleSHA256':manifest['bundle_sha256']}

def extract_rgb(plate,n,size):
    width,height=size
    out=subprocess.check_output(['ffmpeg','-hide_banner','-loglevel','error','-ss',f'{n/FPS:.7f}','-i',str(plate),'-frames:v','1','-vf','scale=in_color_matrix=bt709:out_range=full,format=rgb24','-f','rawvideo','-'])
    return Image.frombytes('RGB',(width,height),out).convert('RGBA')

def contact(fmt,plate,tracking,encoded=False):
    from PIL import ImageFont
    frames=([12,52,125,198,277,336,356,365,408,535] if fmt=='wide' else [8,38,95,150,200,230,237,244,275])
    w,h=SIZES[fmt];tile=(480,270) if fmt=='wide' else (243,432)
    cols=2 if fmt=='wide' else 3
    rows=(len(frames)+cols-1)//cols
    margin=10
    canvas=Image.new('RGB',((tile[0]+margin)*cols+margin,(tile[1]+36)*rows+margin),(23,29,27))
    draw=ImageDraw.Draw(canvas)
    ft=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15)
    picture_contrast=[]
    for j,i in enumerate(frames):
        x=margin+(j%cols)*(tile[0]+margin);y=margin+(j//cols)*(tile[1]+36)
        overlay,boxes,role=stage_frame(fmt,i,tracking[i])
        decoded=extract_rgb(plate,i,(w,h))
        img=(decoded if encoded else Image.alpha_composite(decoded,overlay)).convert('RGB')
        # Actual decoded pixels, in the largest title's bounding box. Ink and
        # backing use robust percentiles to exclude edge antialiasing.
        title,region=max(boxes,key=lambda z:(z[1][2]-z[1][0])*(z[1][3]-z[1][1]))
        colors=np.asarray(img.crop(region),dtype=np.float32)/255
        lin=np.where(colors<=.04045,colors/12.92,((colors+.055)/1.055)**2.4)
        light=lin@np.array([.2126,.7152,.0722],dtype=np.float32)
        edge,bg=np.percentile(light,[95,15])
        picture_contrast.append({'frame':i,'text':title,'luminancePercentileContrast':round(float((edge+.05)/(bg+.05)),2)})
        canvas.paste(img.resize(tile,Image.Resampling.LANCZOS),(x,y))
        draw.text((x,y+tile[1]+4),f'{i:03d}f   {i/FPS:.2f}s   {role.upper()}',font=ft,fill=(208,219,196))
    canvas.save(ROOT/'design'/f'{fmt}-storyboard.jpg',quality=91)
    return picture_contrast

def validate(path,fmt):
    data=probe(path,True);v=next(s for s in data['streams'] if s['codec_type']=='video');a=next(s for s in data['streams'] if s['codec_type']=='audio')
    assert (v['width'],v['height'])==SIZES[fmt],v
    assert len(data['streams'])==2 and v['r_frame_rate']=='24/1' and int(v['nb_read_frames'])==TIMES[fmt][-1],v
    assert all(v.get(k)=='bt709' for k in ['color_space','color_transfer','color_primaries']),v
    assert a['sample_rate']=='48000' and a['channels']==2 and a['codec_name']=='aac',a
    assert abs(float(v['duration'])-float(a['duration']))<.025
    assert abs(float(v['start_time'])-float(a['start_time']))<.001
    return {'file':path.name,'dimensions':SIZES[fmt],'video':v['codec_name'],'audio':a['codec_name'],'sampleRate':48000,'channels':2,'fps':24,'frames':int(v['nb_read_frames']),'seconds':float(v['duration']),'color':'BT.709','bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def center_occlusion(fmt,tracking):
    width,height=SIZES[fmt];regions={}
    for n,r in enumerate(tracking):
        keys={'key':['key'],'lumbar':['lumbarL','lumbarR','lumbarCenter'],'foot':['foot']}.get(r['shot'],[])
        if not keys:continue
        layer=stage_frame(fmt,n,r)[0]
        for key in keys:
            point=r[key]
            if not point['visible']:continue
            px=round((width-1)*point['x']),round((height-1)*point['y'])
            alpha=layer.getpixel(px)[3]
            if alpha>=128:raise ValueError(f'Graphics obscure centre of {key} at frame {n}')
            regions[key]=max(regions.get(key,0),alpha)
    return {'scale':'RGBA alpha, 0 transparent to 255 opaque, at the tracked centre only','maximumAlpha':regions}

def prepare(fmt,tracking):
    tmp=ROOT/'scratch'/'design';tmp.mkdir(parents=True,exist_ok=True)
    overlay=tmp/f'{fmt}-alpha.mkv';meta=tmp/f'{fmt}-alpha.json'
    tracker=json.dumps(tracking,sort_keys=True,separators=(',',':')).encode()
    signature=hashlib.sha256((ROOT/'design'/'graphics.py').read_bytes()+tracker).hexdigest()
    if overlay.exists() and meta.exists():
        cached=json.loads(meta.read_text('utf-8'))
        if cached['signature']==signature:return overlay,cached
    staging=tmp/f'{fmt}-alpha-staging.mkv'
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate','24','-c:v','png','-i','pipe:0','-an','-c:v','copy',str(staging)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    wide,h=SIZES[fmt];bbox={};visible={};limits=Layout(fmt).limits
    try:
        for i,row in enumerate(tracking):
            art,boxes,role=stage_frame(fmt,i,row)
            for text,(x0,y0,x1,y1) in boxes:
                if not(x0>=limits[0] and y0>=limits[1] and x1<=limits[2] and y1<=limits[3]):raise ValueError(f'Title outside the {fmt} type-safe box at frame {i}: {text}')
                box=bbox.setdefault(role,[wide,h,0,0]);box[:]=[min(box[0],x0),min(box[1],y0),max(box[2],x1),max(box[3],y1)]
            keys={'key':['key'],'waist':['lumbarL','lumbarCenter','lumbarR'],'foot':['foot']}.get(role,[])
            for key in keys:
                point=row.get(key);acc=visible.setdefault(key,{'inFrame':0,'frames':0,'withinMarkerSafeArea':0});acc['frames']+=1
                if not point or not point.get('visible',True) or not(0<point['x']<1 and 0<point['y']<1):continue
                acc['inFrame']+=1
                if .06<point['x']<.94 and .10<point['y']<.92:acc['withinMarkerSafeArea']+=1
            packed=io.BytesIO()
            art.save(packed,format='PNG',compress_level=1)
            proc.stdin.write(packed.getbuffer())
            if (i+1)%96==0:print(fmt,'graphics frame',i+1,flush=True)
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('Graphics encode failed')
    except BaseException:
        proc.kill();proc.wait();raise
    staging.replace(overlay)
    cached={'signature':signature,'titlesBoundsPixels':bbox,'typeSafeBoxPixels':limits,'trackingVisibility':visible}
    meta.write_text(json.dumps(cached),encoding='utf-8')
    return overlay,cached

def render(fmt,preview=False):
    plate,tracking=source(fmt);mix=ROOT/'sound'/f'{fmt}-mix.wav'
    provenance={} if preview else capture_identity(fmt,plate)
    image=probe(plate)['streams'][0]
    assert (image['width'],image['height'])==SIZES[fmt]
    total=TIMES[fmt][-1]
    audio=probe(mix)['streams'][0]
    assert abs(float(audio['duration'])-total/FPS)<.025
    output=ROOT/'film';output.mkdir(exist_ok=True)
    overlay,cached=prepare(fmt,tracking)
    tmp=overlay.parent;final=output/f'{fmt}.mp4';clean=output/f'{fmt}-clean.mp4'
    # Convert the graphic to the plate's matrix before 4:4:4 compositing.
    filters=('[0:v]settb=1/24,setpts=N,format=yuv444p[base];'
             '[1:v]settb=1/24,setpts=N,scale=in_range=full:out_range=limited:out_color_matrix=bt709,format=yuva444p[ui];'
             '[base][ui]overlay=format=yuv444:shortest=1,format=yuv420p,sidedata=mode=delete:type=ICC_PROFILE,'
             'setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[out]')
    audio_opts=['-c:a','aac','-ar','48000','-b:a','256k','-movflags','+faststart+write_colr','-t',str(total/FPS)]
    tempvideo=tmp/f'{fmt}-graphics.mp4'
    tags=['-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv']
    ff(['-i',plate,'-i',overlay,'-i',mix,'-filter_complex_threads','4','-filter_complex',filters,'-map','[out]','-map','2:a:0','-threads','7','-c:v','libx264','-preset','fast','-crf','16','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709',*tags,*audio_opts,tempvideo])
    if preview:
        tempvideo.replace(tmp/f'{fmt}-preliminary.mp4')
        return
    tempvideo.replace(final)
    clean_temp=tmp/f'{fmt}-clean.mp4'
    ff(['-i',plate,'-i',mix,'-map','0:v:0','-map','1:a:0','-c:v','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',*tags,*audio_opts,clean_temp])
    clean_temp.replace(clean)
    plate_hash=packet_hash(plate,'v')
    if plate_hash!=packet_hash(clean,'v'):raise ValueError('Clean plate picture payload differs')
    audio_hash=packet_hash(final,'a')
    if audio_hash!=packet_hash(clean,'a'):raise ValueError('Mix differs between clean and designed outputs')
    result={**cached,**provenance,'master':validate(final,fmt),'clean':validate(clean,fmt),'captionFile':f'{fmt}.zh-CN.srt','holdFrames':72,'stableEndSeconds':2 if fmt=='wide' else 1.08,'copy':SCRIPTS[fmt]}
    result['matchingCleanPicturePacketSHA256']=plate_hash
    result['identicalMasterAudioPacketSHA256']=audio_hash
    result['mixWavSHA256']=hashlib.sha256(mix.read_bytes()).hexdigest()
    result['gestureFrames']={'notificationAndRedStamp':9 if fmt=='wide' else 6,'holdDown':72 if fmt=='wide' else 48,'holdConfirmed':144 if fmt=='wide' else 120,'workstationSubmitClick':356 if fmt=='wide' else 237,'signedReceipt':360 if fmt=='wide' else 240}
    result['featuredPartCenterOverlay']=center_occlusion(fmt,tracking)
    result['decodedTitleContrastSamples']=contact(fmt,final,tracking,encoded=True)
    result['editableLosslessLayer']=export_layer(fmt,overlay)
    (ROOT/'design'/f'{fmt}-audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    print(fmt,'verified',final,flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('format',choices=['wide','tall','both']);p.add_argument('--sample',action='store_true');p.add_argument('--subtitles-only',action='store_true');p.add_argument('--prepare',action='store_true');p.add_argument('--preview',action='store_true');a=p.parse_args()
    for fmt in (['wide','tall'] if a.format=='both' else [a.format]):
        subtitles(fmt)
        if a.subtitles_only:continue
        if a.prepare:
            _,tracking=source(fmt);prepare(fmt,tracking);continue
        if a.sample:
            plate,tracking=source(fmt);contact(fmt,plate,tracking)
        else:render(fmt,preview=a.preview)
if __name__=='__main__':main()
