"""Original music, tactile foley and stereo mixes for 把工位切到主场.

Run with Python 3, NumPy, and ffmpeg on PATH. Every source is synthesized here.
Frame indices start at zero. No downloaded samples, voice or sample libraries.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import wave

import numpy as np


OUT = Path(__file__).resolve().parent
SR, FPS, TAU = 48000, 24, 2*np.pi
SPF = SR//FPS
TARGET = -16.0
FLOOR = 1e-10
pcm_scale = (1<<23)-1

PLAN = {
    'wide':dict(duration=24, seed=71204, notices=[9,33,57], press=72, lumbar=[152,198],
                rail=[248,294], pivot=[312,339], receipt=360, sonic=[456,466,480,504], stable=528,
                cuts=[0,72,144,240,360,456,576]),
    'tall':dict(duration=12, seed=71212, notices=[6,30], press=48, lumbar=[124,151],
                rail=[184,208], pivot=[218,231], receipt=240, sonic=[244,249,255,263], stable=267,
                cuts=[0,48,120,180,240,288]),
}


def timeline(sec):
    return np.arange(round(sec*SR))/SR


def smooth(x):
    u = np.clip(x,0,1)
    return u*u*(3-2*u)


def gate(t, attack, release):
    return smooth(t/max(attack,1/SR))*smooth((t[-1]-t)/max(release,1/SR))


def hz(midi):
    return 440*2**((midi-69)/12)


def air(rng,n,lo,hi):
    """Band-limited stochastic excitation, with a fresh realization per event."""
    if n<4:
        return np.zeros(n)
    f=np.fft.rfftfreq(n,1/SR)
    response=np.minimum(1,(f/max(lo,1))**2)*np.exp(-np.minimum(35,(f/hi)**4))
    result=np.fft.irfft(np.fft.rfft(rng.normal(size=n))*response,n=n)
    return result/max(.0001,np.std(result))


def add(bus,sig,start,level=1,pan=0):
    i=round(start*SR)
    if i>=len(bus):return
    if i<0:sig=sig[-i:];i=0
    length=min(len(sig),len(bus)-i)
    if not length:return
    p=(np.asarray(pan)+1)*np.pi/4
    if p.ndim:p=p[:length]
    bus[i:i+length,0]+=sig[:length]*level*np.cos(p)
    bus[i:i+length,1]+=sig[:length]*level*np.sin(p)


def mallet(rng,note,duration,soft=.7):
    """Three imperfectly tuned strings, felt attack and soundboard modes."""
    t=timeline(duration);f=hz(note);value=np.zeros(len(t))
    for det,weight in [(-.0012,.30),(0,.48),(.0016,.22)]:
        for h,w in enumerate([1,.60,.34,.21,.12,.085,.050,.031],1):
            b=.000065
            phase=TAU*f*(1+det)*h*np.sqrt(1+b*h*h)*t
            decay=.30+(.81+.66*soft)/(1+.27*h)
            value+=weight*w*np.sin(phase)*np.exp(-t/decay)
    strike=air(rng,len(t),400,2100+soft*1000)*.048*np.exp(-t/.011)
    return (value+strike)*gate(t,.0035,.075)


def string_pluck(rng,note,duration):
    """Filtered noise-loop string with progressive harmonic loss and pick position."""
    t=timeline(duration);f=hz(note)
    harmonics=min(31,int(7200/f))
    result=np.zeros(len(t));pos=rng.uniform(.18,.24);p=rng.uniform(-.10,.10,harmonics)
    for h in range(1,harmonics+1):
        a=np.sin(np.pi*h*pos)*np.sin(np.pi*h*.43)/h**1.33
        result+=a*np.cos(TAU*f*h*(1+.000015*h)*t+p[h-1])*np.exp(-t*(2.5+.44*h))
    return result*gate(t,.0028,.045)


def bowed(rng,note,duration):
    """An ensemble of quiet detuned reeds/strings with individual vibrato phases."""
    t=timeline(duration);f=hz(note);result=np.zeros(len(t))
    for det in [-.0028,.0021]:
        q=rng.uniform(0,TAU)
        phase=TAU*f*(1+det)*t+.056*np.sin(TAU*(4.2+det*68)*t+q)+q
        for h,w in enumerate([.62,.24,.13,.10,.038,.027,.018],1):
            result+=.50*w*np.sin(h*phase+q*.19*h)
    return result*gate(t,min(.43,duration*.29),min(.57,duration*.28))*(.91+.09*np.sin(TAU*.7*t))


def bass(note,duration):
    t=timeline(duration);f=hz(note)
    phase=TAU*f*t+.17*(1-np.exp(-t/.035))
    timbre=np.sin(phase)+.36*np.sin(phase*2)*np.exp(-1.3*t)+.14*np.sin(phase*3)*np.exp(-2.3*t)
    return np.tanh(timbre)*np.exp(-t*.75)*gate(t,.014,min(.16,duration*.29))


def modal(t,modes,attack=.002):
    v=np.zeros(len(t))
    for freq,amp,decay in modes:
        v+=amp*np.sin(TAU*freq*t)*np.exp(-t/decay)
    return v*gate(t,attack,.025)


def drum(rng,kind):
    sec={'kick':.41,'rim':.28,'hat':.19,'brush':.36}[kind];t=timeline(sec)
    if kind=='kick':
        ph=TAU*(51*t + 46*.045*(1-np.exp(-t/.045)))
        return (np.sin(ph)*np.exp(-t/.105)+.18*air(rng,len(t),450,2200)*np.exp(-t/.008))*gate(t,.0015,.035)
    if kind=='rim':
        head=modal(t,[(183,.52,.069),(271,.23,.045),(499,.18,.031),(1103,.12,.018)])
        return head+.32*air(rng,len(t),760,5000)*np.exp(-t/.034)*gate(t,.002,.04)
    if kind=='brush':
        return air(rng,len(t),770,3900)*(.36+.64*np.sin(TAU*14*t+.3)**2)*np.exp(-t/.12)*gate(t,.049,.07)
    return air(rng,len(t),3650,10300)*np.exp(-t/.034)*gate(t,.002,.025)


def room(bus,wet):
    # Early reflections in a small room, cross-fed at separate stereo timings.
    dry=bus.copy()
    for delay,gain,swap in [(0.018,.27,True),(.033,.20,False),(.051,.19,True),(.078,.14,True),
                             (.112,.12,False),(.157,.098,True),(.203,.071,False),(.269,.052,True),
                             (.347,.032,False),(.432,.020,True)]:
        n=round(delay*SR);ref=dry[:-n,::-1] if swap else dry[:-n]
        bus[n:]+=wet*gain*ref
    return bus


def music(rng,version,plan):
    dur=plan['duration'];bus=np.zeros((SR*dur,2))
    # Arrangements share the tonal pivot from D minor to D6/9. The short has its own phrasing.
    if version=='wide':
        harmony=[(0,3,38,[53,57,64]),(3,6,34,[53,57,60,64]),(6,8,43,[53,57,62,65]),
                 (8,10,36,[55,57,62,64]),(10,13,38,[53,57,62,64]),(13,15,33,[52,55,59,62]),
                 (15,17,43,[54,57,59,62]),(17,19,33,[52,57,59,64]),(19,24,38,[54,57,59,64])]
        lead=[(.12,69),(.77,64),(1.63,67),(2.62,65),(3.58,65),(4.78,60),(5.56,64),
              (6.19,69),(6.87,72),(7.61,74),(8.75,67),(9.39,69),(10.12,62),(11.63,69),
              (12.76,65),(14.35,64),(15.13,66),(15.75,71),(16.58,74),(17.75,71),(18.40,69)]
    else:
        harmony=[(0,2,38,[53,57,64]),(2,5,34,[53,57,60,64]),(5,7.5,43,[53,57,62,65]),
                 (7.5,9,38,[53,57,62,64]),(9,10,33,[52,55,59,62]),(10,12,38,[54,57,59,64])]
        lead=[(.10,69),(.85,64),(1.50,67),(2.39,65),(3.64,60),(4.49,64),
              (5.13,69),(5.81,72),(6.66,74),(7.62,62),(8.54,69),(9.45,64)]
    for idx,(start,end,root,chord) in enumerate(harmony):
        length=end-start
        for j,note in enumerate(chord):
            pos=[-.49,-.14,.30,.55][j]
            add(bus,bowed(rng,note,length+.16),start,.102 if idx>1 else .085,pos)
        if idx==len(harmony)-1:
            add(bus,bass(root,length),start,.22)
            # Slow low octave spread underneath the sonic signature; no later accent.
            add(bus,bowed(rng,root+12,length-.1),start+.04,.076,.16)
            continue
        add(bus,bass(root,min(length-.08,1.37)),start,.255)
        if length>=2:add(bus,bass(root+7,min(.47,length-.1)),end-.5,.109)
    for idx,(time,note) in enumerate(lead):
        add(bus,mallet(rng,note,1.20,.58),time,.105 if idx%3 else .131,[-.23,.15,.05][idx%3])
    end_beat=plan['sonic'][0]/FPS-.2
    for beat in range(int(end_beat*2)+1):
        t=beat*.5
        if t>=end_beat:break
        in_hold=plan['press']/FPS<=t<(plan['press']+72)/FPS
        heel=.20 if in_hold else .28
        if beat%4==0 or (beat%4==2 and not in_hold):
            add(bus,drum(rng,'kick'),t,heel,0)
        if beat%4 in [1,3] and not in_hold:
            add(bus,drum(rng,'rim'),t+.009,.095 if beat%4==1 else .135,-.15)
        if beat%2==0 or (not in_hold and beat%4==3):
            add(bus,drum(rng,'hat'),t+.245+rng.uniform(-.008,.008),.057 if beat%4==0 else .034,.36)
        if beat%4==3 and not in_hold and t+.28<end_beat:
            add(bus,drum(rng,'brush'),t+.24,.034,-.43)
        ch=next(c for c in harmony if c[0]<=t<c[1])
        if beat%4 in [0,1,3]:
            pitch=ch[3][[0,1,0,2][beat%4]]
            add(bus,string_pluck(rng,pitch,.46),t+.125,.115 if not in_hold else .063,
                [-.37,.20,.03,.36][beat%4])
    return room(bus,.53)


def glide(rng,duration,lo,hi,kind):
    """A rail rub or hinge rotation; grains follow the speed of the hand."""
    t=timeline(duration);u=t/duration
    travel=gate(t,min(.095,duration*.19),min(.13,duration*.26))*(.40+.60*np.sin(np.pi*u)**.65)
    noise=air(rng,len(t),lo,hi)
    wob=np.sin(TAU*(12*t+10*t*t/duration)+.5)**4
    if kind=='rail':
        rubbing=.43*noise*(.51+.49*wob)
        pitch=TAU*(98*t+22*t*t/duration)
        return travel*(rubbing+.13*np.sin(pitch)+.052*np.sin(pitch*2.08))
    return travel*(.30*noise*(.58+.42*wob)+.17*np.sin(TAU*(190*t+48*t*t/duration)))


def contact(rng,flavor):
    t=timeline(.36)
    if flavor=='pad':
        modes=[(105,.69,.071),(231,.34,.035),(690,.16,.020)];band=(160,1500)
    elif flavor=='latch':
        modes=[(187,.45,.056),(509,.47,.037),(899,.25,.025),(1760,.14,.023)];band=(540,4900)
    else:
        modes=[(132,.42,.066),(290,.32,.040),(534,.16,.029)];band=(210,2300)
    return modal(t,modes)+.24*air(rng,len(t),*band)*np.exp(-t/.018)*gate(t,.0015,.03)


def bell(rng,note,sec,weight=1):
    t=timeline(sec);f=hz(note)
    body=modal(t,[(f,.71,sec*.35),(f*2.006,.21,sec*.23),(f*2.734,.12,sec*.16),
                  (f*4.1,.065,sec*.10)],.0025)
    return weight*(body+.024*air(rng,len(t),1900,6200)*np.exp(-t/.021)*gate(t,.002,.03))


def foley(rng,p):
    bus=np.zeros((p['duration']*SR,2))
    paper_rng=np.random.default_rng(p['seed']+411)
    # The graphic stamp lands over the first message; paper flutters around its low impact.
    t=timeline(.24)
    impact=modal(t,[(91,.76,.068),(204,.35,.047),(457,.14,.023)],.0018)
    slap=air(paper_rng,len(t),720,4700)*(.26*np.exp(-t/.015)+.12*np.exp(-((t-.039)/.014)**2))
    add(bus,(impact+slap*gate(t,.001,.034)),p['notices'][0]/FPS,.34,-.20)
    for idx,frame in enumerate(p['notices']):
        # An invented two-part workstation notification, dry and left-of-center.
        add(bus,bell(rng,83+idx,.21),frame/FPS,.235,-.27+.10*idx)
        add(bus,bell(rng,76+idx,.16),frame/FPS+.085,.165,-.16+.10*idx)
    press=p['press']/FPS;t=timeline(3)
    finger=air(rng,len(t),75,670)*(.066+.012*np.sin(TAU*3.4*t))
    w=TAU*(73*t+6.5*t*t)
    hold=(finger+.21*np.sin(w)+.07*np.sin(w*2.016)+.032*np.sin(w*3.05))
    hold*=gate(t,.095,.11)*(.66+.34*(t/3))
    add(bus,hold,press,.94,0)
    add(bus,contact(rng,'pad'),press,.43,-.03)
    for i in (1,2):
        add(bus,bell(rng,69+i*3,.14),press+i,.185,.09)
    add(bus,bell(rng,78,.27),press+3,.29,.09)
    start,end=[v/FPS for v in p['lumbar']];t=timeline(end-start)
    u=t/(end-start);rub=air(rng,len(t),120,1200)
    push=(.22*rub*(.67+.33*np.cos(TAU*10*t))+.12*np.sin(TAU*(75*t+14*t*t/(end-start))))
    add(bus,push*gate(t,.12,.15)*(0.40+.60*np.sin(np.pi*u)),start,.75,-.16+.22*u)
    # Padded elastic settling: two low, damping contacts instead of a hard switch.
    t=timeline(.42)
    spring=(np.sin(TAU*(113*t+53*.055*(1-np.exp(-t/.055))))*np.exp(-t/.102)
            +.19*air(rng,len(t),120,970)*np.exp(-t/.055))*gate(t,.006,.06)
    add(bus,spring,end,.37,.075);add(bus,spring,end+.116,.113,.045)
    start,end=[v/FPS for v in p['rail']];rail=glide(rng,end-start,360,4100,'rail')
    add(bus,contact(rng,'rail'),start,.30,-.19)
    add(bus,rail,start,.53,np.linspace(-.19,.24,len(rail)))
    add(bus,contact(rng,'rail'),end,.44,.22)
    start,end=[v/FPS for v in p['pivot']];hinge=glide(rng,end-start,130,1420,'pivot')
    add(bus,hinge,start,.52,np.linspace(.17,.03,len(hinge)))
    add(bus,contact(rng,'latch'),end,.53,.06);add(bus,contact(rng,'pad'),end+.047,.23,.035)
    rec=p['receipt']/FPS
    # A desktop mouse has a small down/up tick. Printed receipt tears with irregular grains.
    sent=356 if p['duration']==24 else 237
    t=timeline(.10)
    click=modal(t,[(622,.35,.015),(1402,.39,.012),(2840,.16,.008)],.0011)
    click+=.19*air(paper_rng,len(t),1300,5800)*np.exp(-t/.007)*gate(t,.001,.014)
    add(bus,click,sent/FPS,.47,-.13);add(bus,click,sent/FPS+.044,.18,-.12)
    t=timeline(.23);grains=np.zeros(len(t))
    for origin in np.cumsum(paper_rng.uniform(.011,.027,14)):
        if origin>.20:break
        grains+=paper_rng.uniform(.4,1)*np.exp(-((t-origin)/paper_rng.uniform(.0017,.0055))**2)
    rip=air(paper_rng,len(t),1050,5900)*(.23+grains)*gate(t,.014,.063)
    add(bus,rip,rec,.165,np.linspace(-.18,.15,len(t)))
    for j,(delta,note) in enumerate([(0,76),(.093,83)]):
        add(bus,bell(rng,note,.32),rec+delta,.215+j*.045,.16)
    # D5-A4-B4-F#5. A warm plucked string, felt attack and ringing upper shell
    # form a compact brand cadence in D6/9. The vertical edit uses tighter note spacing.
    for j,(frame,note) in enumerate(zip(p['sonic'],[74,69,71,78])):
        ts=frame/FPS;sec=min(p['duration']-ts,2.42 if j==3 else 1.18)
        add(bus,mallet(rng,note,sec,.90),ts,[.35,.23,.28,.345][j],[-.17,-.065,.08,.15][j])
        add(bus,bell(rng,note+12,sec),ts,.075 if j<3 else .117,.19)
        add(bus,string_pluck(rng,note-12,min(sec,.86)),ts,.118,-.09)
    return room(bus,.31)


def meter(samples):
    cmd=['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(SR),'-ac','2','-i','pipe:0',
         '-af','loudnorm=I=-16:LRA=10:TP=-1.5:print_format=json','-f','null','-']
    proc=subprocess.run(cmd,input=np.asarray(samples,dtype='<f4').tobytes(),capture_output=True,check=True)
    record=json.loads(re.search(r'\{\s*"input_i".*?\}',proc.stderr.decode(),re.S)[0])
    return {k:float(record[v]) for k,v in [('integratedLUFS','input_i'),('truePeakDBTP','input_tp'),('rangeLU','input_lra')]}


def write24(name,ints):
    flat=ints.astype('<i4').reshape(-1)
    data=np.column_stack((flat&255,(flat>>8)&255,(flat>>16)&255)).astype('uint8').tobytes()
    with wave.open(str(OUT/name),'wb') as out:
        out.setparams((2,3,SR,0,'NONE','not compressed'));out.writeframes(data)


def read24(path):
    with wave.open(str(path),'rb') as w:
        assert (w.getsampwidth(),w.getframerate(),w.getnchannels())==(3,SR,2)
        b=np.frombuffer(w.readframes(w.getnframes()),'uint8').reshape(-1,3).astype('int32')
    a=b[:,0]+(b[:,1]<<8)+(b[:,2]<<16)
    return ((a ^ (1<<23)) - (1<<23)).reshape(-1,2)


def mix_tracks(version,p):
    rng=np.random.default_rng(p['seed'])
    mus=music(rng,version,p)
    sfx=foley(rng,p)
    t=timeline(p['duration'])
    music_gain=np.ones(len(t))
    # Modest, handwritten pockets in the rhythm arrangement make physical cues legible.
    for start,end,depth in [(p['press'],p['press']+72,.22),(*p['lumbar'],.18),
                            (*p['rail'],.31),(*p['pivot'],.24),(p['sonic'][0],p['stable'],.23)]:
        u=smooth((t-start/FPS+.05)/.12)*smooth((end/FPS+.25-t)/.28)
        music_gain*=1-depth*u
    mus*=music_gain[:,None]
    edge=gate(t,.003,.18)[:,None];mus*=edge;sfx*=edge
    peak=np.max(abs(mus+sfx),axis=1)
    shape=.77*np.tanh(peak/.77)/np.maximum(peak,FLOOR)
    mus*=shape[:,None];sfx*=shape[:,None]
    initial=meter(mus+sfx)
    gain=10**(min(TARGET-initial['integratedLUFS'],-1.55-initial['truePeakDBTP'])/20)
    mus=np.rint(mus*gain*pcm_scale).astype('int32')
    sfx=np.rint(sfx*gain*pcm_scale).astype('int32')
    mix=mus+sfx
    assert max(np.max(abs(a)) for a in (mus,sfx,mix))<pcm_scale
    rec={}
    for stem,source in [('music',mus),('sfx',sfx),('mix',mix)]:
        fname=version+'-'+stem+'.wav';write24(fname,source);readback=read24(OUT/fname)
        assert np.array_equal(source,readback)
        decoded=readback/pcm_scale;met=meter(decoded)
        assert met['truePeakDBTP']<=-1.0
        rec[stem]=dict(file=fname,sha256=sha256((OUT/fname).read_bytes()).hexdigest(),**met,
                        samplePeakDBFS=round(20*np.log10(np.max(np.abs(decoded))),3),
                        stereoCorrelation=round(float(np.corrcoef(decoded.T)[0,1]),4))
    err=int(np.max(abs(read24(OUT/rec['music']['file'])+read24(OUT/rec['sfx']['file'])-read24(OUT/rec['mix']['file']))))
    assert err==0 and abs(rec['mix']['integratedLUFS']-TARGET)<.45
    return dict(sampleFrames=len(mix),videoFrames=len(mix)//SPF,channels=2,sampledHz=SR,bitDepth=24,
                addedStemMaxErrorPCMUnits=err,firstLastSamples=mix[[0,-1]].tolist(),tracks=rec)


def cue_record(p):
    events=[]
    def cue(name,frame,end=None):
        item=dict(event=name,frame=frame,seconds=round(frame/FPS,5),sample=frame*SPF)
        if end is not None:item.update(endFrame=end,endSecond=round(end/FPS,5),endSample=end*SPF)
        events.append(item)
    for i,f in enumerate(p['notices'],1):cue('工位催办通知 '+str(i),f)
    cue('退回章落纸',p['notices'][0])
    cue('手指接触；持续按压',p['press'],p['press']+72)
    for i in (1,2):cue('长按第'+str(i)+'秒反馈',p['press']+24*i)
    cue('长按满三秒',p['press']+72)
    cue('腰托软性位移',*p['lumbar']);cue('腰托回弹落位',p['lumbar'][1])
    cue('脚托拉轨',*p['rail']);cue('拉轨终点',p['rail'][1])
    cue('脚托绕轴翻转',*p['pivot']);cue('脚托锁扣落位',p['pivot'][1])
    cue('点击发送终稿',356 if p['duration']==24 else 237)
    cue('任务完成回执与撕纸',p['receipt'])
    for note,f in zip(['D5','A4','B4','F♯5'],p['sonic']):cue('品牌音 '+note,f)
    cue('稳定余响',p['stable'],p['duration']*FPS)
    return dict(durationSeconds=p['duration'],sceneCutsFrames=p['cuts'],events=events)


if __name__=='__main__':
    report={k:mix_tracks(k,p) for k,p in PLAN.items()}
    gap=abs(report['wide']['tracks']['mix']['integratedLUFS']-report['tall']['tracks']['mix']['integratedLUFS'])
    assert gap<.4
    report['wideTallLoudnessDifferenceLU']=round(gap,2)
    report['meter']='FFmpeg loudnorm first-pass input_i, input_tp and input_lra, measured from decoded WAV samples.'
    (OUT/'audio-check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    cues=dict(fps=FPS,sampleRate=SR,zeroBased=True,samplesPerFrame=SPF,tempoBPM=120,
              wide=cue_record(PLAN['wide']),tall=cue_record(PLAN['tall']))
    (OUT/'cues.json').write_text(json.dumps(cues,indent=2,ensure_ascii=False),encoding='utf-8')
    for key in PLAN:print(key,report[key]['tracks']['mix'])
