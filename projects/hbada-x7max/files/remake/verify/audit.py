"""Independently decode the four final edits and compare their pictures and waveforms.

Python 3, NumPy, Pillow with animated WebP, and FFmpeg/ffprobe are required.
Use --prepare-previous PATH to build the portable old-edition reference sample.
Run without arguments for the final audit. All movie frame numbers are zero-based.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FPS, SR = 24, 48000
OLD = {'wide':'film','tall':'feature'}
TOTAL = {'wide':576,'tall':288}
GRID = {'wide':(192,108),'tall':(108,192)}
SIZE = {'wide':(1920,1080),'tall':(1080,1920)}
SAMPLES = {'wide':[40,127,195,329,401,540],'tall':[33,100,151,227,243,272]}
CAPTIONS = ['附件退回','持续长按','腰托贴合','脚托翻起','任务回执','切换主场']
WEBP_RANGES = [(32,46),(120,144),(174,190),(268,284),(320,342),(386,400),(506,532)]
FONTDIR = Path('C:/Windows/Fonts')


def cmd(args):
    return subprocess.check_output([str(x) for x in args])


def info(file):
    return json.loads(cmd(['ffprobe','-v','error','-show_streams','-show_format','-of','json',file]))


def checksum(file):
    with file.open('rb') as f:
        h=sha256()
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def rgb(file,size,indices=None):
    w,h=size;filters=[]
    if indices is not None:filters.append('select='+'+'.join('eq(n\\,%d)'%i for i in indices))
    filters.append(f'scale={w}:{h}:flags=area')
    data=cmd(['ffmpeg','-hide_banner','-loglevel','error','-xerror','-err_detect','explode','-threads','3',
              '-i',file,'-map','0:v:0','-an','-vf',','.join(filters),'-fps_mode','passthrough',
              '-f','rawvideo','-pix_fmt','rgb24','-threads','2','pipe:1'])
    a=np.frombuffer(data,'uint8').reshape(-1,h,w,3)
    if indices is not None:assert len(a)==len(indices)
    return a


def old_reference(path):
    refs={};metadata={}
    for fmt in TOTAL:
        for suffix in ('','-clean'):
            key=fmt+suffix
            source=path/('X7-Max-'+OLD[fmt]+suffix+'.mp4')
            v=next(s for s in info(source)['streams'] if s['codec_type']=='video')
            assert v['avg_frame_rate']=='24/1' and int(v['nb_frames'])==TOTAL[fmt]
            refs[key]=rgb(source,GRID[fmt],SAMPLES[fmt])
            metadata[key]=dict(file=source.name,sha256=checksum(source),size=[v['width'],v['height']],
                               sampleFrames=SAMPLES[fmt],rgbSampleSha256=sha256(refs[key].tobytes()).hexdigest())
    np.savez_compressed(HERE/'previous-samples.npz',**refs)
    (HERE/'previous-samples.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')


def audio(file):
    raw=cmd(['ffmpeg','-v','error','-xerror','-err_detect','explode','-i',file,'-map','0:a:0','-vn',
             '-ar',SR,'-ac',2,'-f','f32le','pipe:1'])
    return np.frombuffer(raw,'<f4').reshape(-1,2)


def corr(a,b):
    a=a.astype('float64');b=b.astype('float64')
    a-=a.mean();b-=b.mean()
    return float(np.sum(a*b)/max(1e-15,np.sqrt(np.sum(a*a)*np.sum(b*b))))


def pair(movie,ref,lag):
    # A positive lag means the movie audio is late relative to the reference.
    left=max(0,lag);right=max(0,-lag);n=min(len(movie)-left,len(ref)-right)
    return movie[left:left+n],ref[right:right+n]


def locate(movie,reference):
    n=min(len(movie),len(reference))//8*8
    a=movie[:n].reshape(-1,8).mean(axis=1);b=reference[:n].reshape(-1,8).mean(axis=1)
    a-=a.mean();b-=b.mean()
    size=1<<(2*len(a)-1).bit_length()
    cc=np.fft.irfft(np.fft.rfft(a,size)*np.fft.rfft(b,size).conj(),size)
    lags=np.arange(-SR//8//4,SR//8//4+1)
    best=int(lags[np.argmax(cc[lags])])*8
    return max(range(best-10,best+11),key=lambda lag:corr(*pair(movie,reference,lag)))


def audio_metrics(file,reference,a_stream,v_stream):
    wav=audio(reference);aac=audio(file)
    assert abs(len(aac)-len(wav))<=1024,'AAC presentation exceeds one padding packet'
    duration=len(wav)/SR
    # MPEG-4 edit-list start times are checked separately from sample-array alignment.
    stream_offset=float(a_stream['start_time'])-float(v_stream['start_time'])
    positions=[.35,duration*.41,duration-2.55]
    local=[]
    for t in positions:
        begin=round(t*SR);end=begin+SR*2
        local.append(locate(aac[begin:end].mean(axis=1),wav[begin:end].mean(axis=1)))
    lag=int(np.median(local))
    left,right=pair(aac,wav,lag)
    matches=[corr(left[:,ch],right[:,ch]) for ch in (0,1)]
    rms=10*np.log10(np.mean(right.astype('float64')**2,axis=0)/np.mean((right-left).astype('float64')**2,axis=0))
    # The second sound edit added a paper stamp, mouse click and a short receipt tear.
    # Whole-movie correlation alone could miss a previous, almost identical mix.
    markers=[9,356,360] if duration>20 else [6,237,240]
    cue_matches={}
    for name,frame in zip(['stamp','send','receipt'],markers):
        start=frame*(SR//FPS);stop=start+round(.13*SR)
        cue_matches[name]=[corr(left[start:stop,ch],right[start:stop,ch]) for ch in (0,1)]
    def packet_digest(source,options):
        answer=cmd(['ffmpeg','-v','error','-i',source,'-map','0:a:0',*options,'-f','streamhash','-hash','sha256','-'])
        return answer.decode().strip().split('=')[-1]
    movie_raw=packet_digest(file,['-c:a','copy'])
    fresh_raw=packet_digest(reference,['-c:a','aac','-ar',SR,'-b:a','256k','-t',str(duration)])
    return dict(reference=reference.name,referenceSHA256=checksum(reference),referenceSamples=len(wav),decodedSamples=len(aac),
                decodedPaddingSamples=len(aac)-len(wav),sampleLags=local,windowStartSeconds=positions,
                medianLagSamples=lag,positiveLagMeans='movie audio is late',streamStartDifferenceMS=round(stream_offset*1000,5),
                presentationLagMS=round(1000*(lag/SR+stream_offset),5),alignedPearsonPerChannel=matches,
                alignedSignalToErrorDB=rms.tolist(),latestSoundCueCorrelations=cue_matches,
                movieAACPacketSHA256=movie_raw,fresh256kAACPacketSHA256=fresh_raw,
                AACPacketPayloadMatchesFreshReferenceEncode=movie_raw==fresh_raw)


def signature(img):
    thumb=np.array(Image.fromarray(img).convert('L').resize((17,17),Image.Resampling.BILINEAR),dtype='int16')
    return np.concatenate([(np.diff(thumb,axis=1)>0).ravel(),(np.diff(thumb,axis=0)>0).ravel()])


def change(current,baseline,indices):
    samples=[]
    for frame,a,b in zip(indices,current,baseline):
        h,w=a.shape[:2];regional=np.s_[h//8:-h//8,w//8:-w//8]
        diff=np.abs(a.astype('int16')-b.astype('int16'))
        fraction=float(np.mean(np.max(diff,axis=2)>=16))
        sig_a,sig_b=signature(a[regional]),signature(b[regional])
        samples.append(dict(frame=frame,seconds=round(frame/FPS,4),meanAbsoluteRGB=float(diff.mean()),
                            centralMeanAbsoluteRGB=float(diff[regional].mean()),
                            fractionPixelsMaxChannelDeltaAtLeast16=fraction,
                            centralGradientHashDifferences=int(np.count_nonzero(sig_a!=sig_b)),hashBits=len(sig_a),
                            tinyFrameExactMatch=bool(np.array_equal(a,b))))
    return samples


def video_metrics(file,vs,frames,expected):
    packets=json.loads(cmd(['ffprobe','-v','error','-select_streams','v:0','-show_packets',
                            '-show_entries','packet=pts_time,duration_time','-of','json',file]))['packets']
    pts=np.sort([float(p['pts_time']) for p in packets]);delta=np.diff(pts)
    assert len(pts)==len(frames)==expected
    assert np.max(np.abs(delta-1/FPS))<.000010 and abs(pts[0])<.000010,'Irregular frame presentation times'
    y=(54*frames[:,:,:,0].astype(np.uint16)+183*frames[:,:,:,1].astype(np.uint16)+
       19*frames[:,:,:,2].astype(np.uint16))>>8
    vari=y.std(axis=(1,2))
    low_span=np.percentile(y,99,axis=(1,2))-np.percentile(y,1,axis=(1,2))
    stable_start=528 if expected==576 else 261
    last=frames[stable_start:].astype('int16')
    last_adj=np.abs(np.diff(last,axis=0)).mean(axis=(1,2,3))
    last_rel=np.abs(last-last[0]).mean(axis=(1,2,3))
    return dict(codec=vs['codec_name'],raster=[vs['width'],vs['height']],decodedFrames=len(frames),
                seconds=float(vs['duration']),fps=vs['avg_frame_rate'],pixelFormat=vs['pix_fmt'],
                colorSpace=vs.get('color_space'),colorTransfer=vs.get('color_transfer'),
                colorPrimaries=vs.get('color_primaries'),firstPts=float(pts[0]),lastPts=float(pts[-1]),
                maximumFrameStepErrorMicroseconds=float(np.max(np.abs(delta-1/FPS))*1e6),
                minLumaStdDEV=float(np.min(vari)),minP99MinusP01=float(low_span.min()),
                endHoldStartFrame=stable_start,endHoldFrames=len(last),endHoldMaxAdjacentMeanAbsRGB=float(last_adj.max()),
                endHoldMaxMeanAbsRGBFromItsStart=float(last_rel.max()),
                flatFrameCount=int((vari<1.5).sum()))


def typeface(size,bold=False):
    return ImageFont.truetype(str(FONTDIR/('msyhbd.ttc' if bold else 'msyh.ttc')),size)


def contact(source):
    indices=SAMPLES['wide'];pictures=rgb(source,(512,288),indices)
    canvas=Image.new('RGB',(1600,810),'#121a1d');draw=ImageDraw.Draw(canvas)
    draw.text((20,16),'把工位切到主场',font=typeface(38,True),fill='#f0eee9')
    draw.text((1576,33),'黑白调 X7 Max  /  24 秒横版广告片',anchor='rt',font=typeface(20),fill='#b2c1bb')
    for i,(frame,picture) in enumerate(zip(indices,pictures)):
        x=20+(i%3)*524;y=91+(i//3)*355
        canvas.paste(Image.fromarray(picture),(x,y))
        draw.text((x,y+298),CAPTIONS[i],font=typeface(23,True),fill='#e9eae6')
        draw.text((x+512,y+305),f'{frame/FPS:.2f} s',font=typeface(15),fill='#adc4ba',anchor='rt')
    canvas.save(ROOT/'stills/story-contact.jpg',quality=93,subsampling=0)


def compare_board(new,prior):
    canvas=Image.new('RGB',(1382,676),'#181f21');draw=ImageDraw.Draw(canvas)
    draw.text((22,16),'同一时刻的两版无字画面',font=typeface(29,True),fill='#ecece8')
    draw.text((22,62),'每组左为上一版，右为本次重制。使用完整原画的等比例缩略图。',font=typeface(16),fill='#bdc3bd')
    for fmt,rows in [('wide',(0,1,2,3,4,5)),('tall',(0,2,3,5))]:
        seq=0; key=fmt+'-clean'
        for j in rows:
            if fmt=='wide':
                x=22+(seq%3)*455;y=100+(seq//3)*151;size=(218,123)
            else:
                x=22+seq*340;y=419;size=(120,213)
            for k,images in enumerate([prior[key],new[key]]):
                im=Image.fromarray(images[j]).resize(size,Image.Resampling.LANCZOS)
                canvas.paste(im,(x+k*(size[0]+4),y))
            draw.text((x,y+size[1]+1),f'{SAMPLES[fmt][j]/FPS:.2f} s',font=typeface(13),fill='#bbcabf');seq+=1
    canvas.save(HERE/'previous-vs-remake.jpg',quality=91,subsampling=0)


def preview(source):
    indices=[i for start,end in WEBP_RANGES for i in range(start,end,2)]
    pictures=rgb(source,(640,360),indices)
    durations=[round((i+1)*1000/12)-round(i*1000/12) for i in range(len(pictures))]
    dest=ROOT/'stills/motion-preview.webp'
    for quality in [72,60,48,36]:
        images=[Image.fromarray(p) for p in pictures]
        images[0].save(dest,format='WEBP',save_all=True,append_images=images[1:],duration=durations,
                       quality=quality,method=5,loop=0)
        if dest.stat().st_size<=4_000_000:break
    assert dest.stat().st_size<=4_000_000
    total=0
    with Image.open(dest) as im:
        for i in range(im.n_frames):
            im.seek(i);im.load();total+=im.info['duration']
        n=im.n_frames
    assert n>1 and total==sum(durations) and 5000<=total<=6000
    return dict(source=source.name,frameRangesExclusiveEnd=WEBP_RANGES,sourceFrames=indices,framesEncoded=n,
                durationMS=total,size=[640,360],bytes=dest.stat().st_size,sha256=checksum(dest))


def summary(result):
    rows=['# 成片独立验收','',
          '使用 FFmpeg 严格解码成片的所有视频帧和音频样本。逐视频包检查显示时间戳，分别对开头、中段和结尾的两秒音频窗口做波形相关定位。正偏移表示成片音频较原始 WAV 滞后。','',
          '| 成片 | 时长 | 解码帧 | AAC 偏移 | 左 / 右声道相关系数 | 中心区域与前版 RGB 差值范围 |',
          '|---|---:|---:|---:|---:|---:|']
    for key in ('wide','wide-clean','tall','tall-clean'):
        record=result[key];v=record['video'];a=record['audio'];left,right=a['alignedPearsonPerChannel']
        delta=[s['centralMeanAbsoluteRGB'] for s in record['matchedTimeComparisons']]
        rows.append(f"| {key}.mp4 | {v['seconds']:.0f} 秒 | {v['decodedFrames']} | {a['presentationLagMS']:g} ms | {left:.5f} / {right:.5f} | {min(delta):.1f}–{max(delta):.1f} / 255 |")
    rows+=['','每个文件抽取 6 个预定时刻，和上一版相同时刻、相同方向、相同字幕状态的画面逐像素比较；表中范围取各样本中心区域的平均 RGB 绝对差。有字、无字版本均纳入对照。结论适用于抽样画面，整段素材的创作来源需另行佐证。','',
           f"横版片尾两秒从第 528 帧起，最大相邻帧 RGB 平均变化为 {result['wide']['video']['endHoldMaxAdjacentMeanAbsRGB']:.3f} / 255。图像在分析时等比缩至 192 × 108 像素，竖版沿用对应纵向尺寸。",'',
           '验收项全部通过。' if not result['failures'] else '待复查项目为 '+'、'.join(result['failures'])+'。','',
           '完整逐帧时序、AAC 对齐、视频 SHA-256 与逐样本指标见 final-audit.json。上版抽样的来源文件及摘要见 previous-samples.json，缩略像素保存在 previous-samples.npz。','',
           '使用 Python 3、NumPy、Pillow、FFmpeg 与 ffprobe 运行 `python audit.py` 可重做检查和两份预览。若有旧版完整文件，可用 `python audit.py --prepare-previous 旧版媒体目录` 从原片重建对照样本。']
    (HERE/'验收.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')


def run():
    prior=np.load(HERE/'previous-samples.npz',allow_pickle=False)
    metadata=json.loads((HERE/'previous-samples.json').read_text(encoding='utf-8'))
    result={};new={};failures=[]
    for fmt,total in TOTAL.items():
        for suffix in ('','-clean'):
            key=fmt+suffix;file=ROOT/'film'/(key+'.mp4')
            start_sha=checksum(file)
            header=info(file);v=next(s for s in header['streams'] if s['codec_type']=='video')
            a=next(s for s in header['streams'] if s['codec_type']=='audio')
            assert (v['width'],v['height'])==SIZE[fmt] and v['avg_frame_rate']=='24/1'
            assert a['codec_name']=='aac' and a['channels']==2 and a['sample_rate']=='48000'
            frames=rgb(file,GRID[fmt]);vm=video_metrics(file,v,frames,total)
            am=audio_metrics(file,ROOT/'sound'/(fmt+'-mix.wav'),a,v)
            new[key]=frames[SAMPLES[fmt]].copy()
            old=prior[key];assert sha256(old.tobytes()).hexdigest()==metadata[key]['rgbSampleSha256']
            samples=change(new[key],old,SAMPLES[fmt])
            if vm['flatFrameCount']:failures.append(key+' flat decoded frame')
            if min(am['alignedPearsonPerChannel'])<.97 or abs(am['presentationLagMS'])>3 or max(am['sampleLags'])-min(am['sampleLags'])>48:
                failures.append(key+' AAC mismatch, lag or drift')
            if min(min(m) for m in am['latestSoundCueCorrelations'].values())<.97:
                failures.append(key+' latest paper/button/receipt sound edit is unconfirmed')
            if any(x['tinyFrameExactMatch'] or x['centralMeanAbsoluteRGB']<=6 or x['centralGradientHashDifferences']<10 for x in samples):
                failures.append(key+' one or more comparison samples require visual review')
            result[key]=dict(file=file.name,sha256=start_sha,video=vm,audio=am,previous=metadata[key]['file'],matchedTimeComparisons=samples)
            print(key,'decoded',len(frames),'AAC lag',am['sampleLags'],'correlation',am['alignedPearsonPerChannel'],flush=True)
        d=np.abs(new[fmt].astype('int16')-new[fmt+'-clean'].astype('int16'))
        designed=np.mean(d,axis=(1,2,3))
        if np.min(designed)<.10:failures.append(fmt+' designed and clean editions virtually identical at a sampled frame')
        result[fmt]['titledVsCleanMeanAbsoluteRGBAtSampleFrames']=designed.tolist()
    (ROOT/'stills').mkdir(exist_ok=True)
    contact(ROOT/'film/wide.mp4')
    compare_board(new,prior)
    result['motionPreview']=preview(ROOT/'film/wide.mp4')
    result['storyContact']=dict(source='wide.mp4',frames=SAMPLES['wide'],sha256=checksum(ROOT/'stills/story-contact.jpg'))
    for key in ('wide','wide-clean','tall','tall-clean'):
        if checksum(ROOT/'film'/(key+'.mp4'))!=result[key]['sha256']:
            failures.append(key+' input movie changed during the audit')
        wav=ROOT/'sound'/result[key]['audio']['reference']
        if checksum(wav)!=result[key]['audio']['referenceSHA256']:
            failures.append(key+' reference music mix changed during the audit')
    result['failures']=failures
    result['comparisonScope']='24 matched-time RGB comparisons across four files; the clean comparisons exclude differences due to text overlays. This temporal sample cannot prove every scene or asset is new. Pixel values are 8-bit RGB. Numerical check: center-crop RGB MAE >6/255 and at least 10 of 544 directional-gradient hash bits differ.'
    (HERE/'final-audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    summary(result)
    if failures:raise SystemExit('; '.join(failures))


if __name__=='__main__':
    p=ArgumentParser();p.add_argument('--prepare-previous',type=Path);args=p.parse_args()
    if args.prepare_previous:old_reference(args.prepare_previous.resolve())
    else:run()
