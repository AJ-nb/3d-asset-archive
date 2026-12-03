"""Compose The Last Fold. Requires Python 3.11+, NumPy, FFmpeg and FFprobe."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile
import wave

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
SR, FPS, DURATION = 48000, 24, 48
N = SR * DURATION
STEMS = ('music', 'paper', 'machine', 'spaces')
SHOT = [(0,'H1'),(4,'H2'),(7,'P1'),(10,'V1'),(14,'P2'),(17,'V2'),
        (21,'H3'),(24,'V3'),(28,'P3'),(31,'P4'),(35,'V4'),(40,'H4'),(44,'P5')]
STRING = {'D2':38,'G2':43,'A2':45,'C3':48,'D3':50,'E3':52,'F3':53,'G3':55,'A3':57,
          'B3':59,'C4':60,'D4':62,'E4':64,'F4':65,'G4':67,'A4':69,'B4':71,'C5':72,
          'D5':74,'E5':76,'F5':77,'G5':79,'A5':81}


def clock(seconds):
    return np.arange(round(seconds * SR), dtype='float64') / SR


def smooth(t, start, end):
    x = np.clip((t - start) / max(1e-6,end-start),0.,1.)
    return x*x*(3.-2.*x)


def envelope(t, attack, release):
    return smooth(t,0,attack) * (1.-smooth(t,max(0,t[-1]-release),t[-1]))


def band(rng, seconds, f1, f2):
    """Fresh, phase-continuous shaped noise with smooth six/octave filter skirts."""
    count = round(seconds*SR)
    f = np.fft.rfftfreq(count, 1/SR)
    spectrum = np.fft.rfft(rng.standard_normal(count))
    hz = np.maximum(f,1.)
    spectrum *= (1+(f1/hz)**6)**-.5 * (1+(hz/f2)**8)**-.5
    spectrum[0] = 0
    x = np.fft.irfft(spectrum,n=count)
    return x/max(1e-10,math.sqrt(np.mean(x*x)))


def string_voice(rng, name, sec, velocity, bowed=False):
    t = clock(sec)
    f = 440 * 2**((STRING[name]-69)/12)
    phase = rng.uniform(-.15,.15)
    bend = np.sin(2*np.pi*4.2*t + phase)*(.026 if bowed else .008)
    out = np.zeros_like(t)
    for h in range(1,9):
        pick = abs(math.sin(math.pi*.212*h))
        k = h * (1.+.000045*h*h)
        decay = np.exp(-t*(.42+.42*h)/max(.8,sec/2)) if not bowed else 1.
        out += pick/h**(1.62 if bowed else 1.28) * decay * np.sin(2*np.pi*f*k*t+h*bend+.08*h)
    if bowed:
        out *= envelope(t,min(.65,sec*.33),min(.85,sec*.35))*(.85+.15*np.sin(2*np.pi*.76*t+.1))
    else:
        out += .092*band(rng,sec,1700,6800)*np.exp(-t/.008)
        out *= envelope(t,.003,min(.38,sec*.27))
    return (out*velocity).astype('float32')


def paper_voice(rng, sec, kind):
    t = clock(sec)
    if kind=='touch':
        x = .57*np.sin(2*np.pi*(136*t+34*t*t))*np.exp(-t/.056)
        x += .52*band(rng,sec,780,4300)*np.exp(-t/.019)
        return (x*envelope(t,.002,.025)).astype('float32')
    friction = band(rng,sec,1100 if kind=='crease' else 630,6900 if kind=='crease' else 4500)
    slow = band(rng,sec,3,21)
    activity = .24+.30*np.minimum(2.0,np.abs(slow))
    texture = .20*friction*activity
    for center in rng.uniform(.015,sec-.015,max(2,int(sec*(43 if kind=='crease' else 21)))):
        start = round(center*SR)
        length = min(len(t)-start,round(rng.uniform(.009,.031)*SR))
        if length<2:continue
        u = np.arange(length)/SR
        tone = rng.uniform(1550,5100)
        texture[start:start+length] += rng.uniform(.08,.29)*np.exp(-u/rng.uniform(.001,.0045))*np.sin(2*np.pi*tone*u)
    texture += .12*band(rng,sec,85,510)*np.sin(np.pi*t/sec)**2
    return (texture*envelope(t,min(.13,sec*.25),min(.22,sec*.32))).astype('float32')


def mechanical_voice(rng, sec, kind):
    t=clock(sec)
    if kind=='key':
        x=.68*np.sin(2*np.pi*547*t)*np.exp(-t/.011)
        x+=.26*np.sin(2*np.pi*1123*t)*np.exp(-t/.005)+.21*band(rng,sec,1200,5300)*np.exp(-t/.006)
        return (x*envelope(t,.001,.010)).astype('float32')
    if kind=='wipe':
        x=.26*band(rng,sec,340,2500)*(.66+.28*np.sin(2*np.pi*2.2*t)+.12*np.sin(2*np.pi*5.4*t+.3))
        x+=.09*band(rng,sec,92,410)
        return (x*envelope(t,.30,.53)).astype('float32')
    if kind=='arm':
        speed = 126.+31*np.sin(np.pi*t/sec)**1.3
        phase=2*np.pi*np.cumsum(speed)/SR
        x=.22*np.sin(phase)+.21*np.sin(3*phase)+.075*np.sin(7*phase)+.12*band(rng,sec,400,1950)
        return (x*envelope(t,.12,.21)).astype('float32')
    speed=94.+27*smooth(t,0,min(1.2,sec*.29))+1.8*np.sin(2*np.pi*.48*t)
    phase=2*np.pi*np.cumsum(speed)/SR
    x=.19*np.sin(phase)+.12*np.sin(2*phase+.2)+.054*np.sin(4*phase)
    x+=.22*band(rng,sec,160,1850)+.047*band(rng,sec,2100,6000)
    return (x*envelope(t,min(.7,sec*.29),min(.77,sec*.29))).astype('float32')


class Soundstage:
    def __init__(self):
        self.rng=np.random.default_rng(672004)
        self.stems={s:np.zeros((N,2),dtype='float32') for s in STEMS}
        self.cues=[]

    def cue(self, sec, stem, label, job):
        frame=round(sec*FPS)
        shot=next(name for start,name in reversed(SHOT) if frame/FPS>=start)
        self.cues.append((frame, f'00:00:{frame//FPS:02d}:{frame%FPS:02d}', shot, stem, label, job))
        return frame*SR//FPS

    def emit(self,stem,x,sample,pan,scale=1.):
        if sample>=N:return
        x=x[:N-sample]
        angle=(1+np.clip(pan,-1,1))*np.pi/4
        bus=self.stems[stem][sample:sample+len(x)]
        bus[:,0]+=math.cos(angle)*scale*x
        bus[:,1]+=math.sin(angle)*scale*x

    def place(self,stem,x,sample,pan=0,space=.1,width=1.):
        self.emit(stem,x,sample,pan)
        for delay,gain,bias in ((.012,.42,-.43),(.024,.32,.57),(.037,.21,-.58),(.058,.16,.43),(.097,.10,-.32),(.153,.07,.62),(.239,.045,-.6),(.331,.025,.3)):
            self.emit(stem,x,sample+round(delay*width*SR),bias,gain*space)

    def note(self,sec,name,velocity,duration,pan,halo=.28,bowed=False):
        i=self.cue(sec,'music',name, '连弓共鸣' if bowed else '指拨琴弦')
        self.place('music',string_voice(self.rng,name,duration,velocity,bowed),i,pan,halo,2.1 if halo>.4 else 1.)

    def foley(self,sec,stem,kind,duration,velocity,pan,label):
        i=self.cue(sec,stem,label,kind)
        x=(paper_voice(self.rng,duration,kind) if stem=='paper' else mechanical_voice(self.rng,duration,kind))
        self.place(stem,x*velocity,i,pan,.25 if stem=='paper' else .13)

    def spaces(self):
        t=clock(DURATION)
        sea=np.zeros_like(t)
        for start,end in ((9.72,14.30),(16.80,21.34),(23.72,28.18),(34.62,40.40)):
            sea=np.maximum(sea,smooth(t,start,start+.74)*(1.-smooth(t,end-.72,end)))
        end=envelope(t,.45,1.40)
        room_motion=.87+.08*np.sin(.83*t)+.05*np.cos(1.7*t+.7)
        for ch in range(2):
            room=.0049*band(self.rng,DURATION,105,730)+.0017*band(self.rng,DURATION,1200,3100)
            room+=.0018*np.sin(2*np.pi*66*t+.4*ch)
            swell=.60+.23*np.sin(2*np.pi*.22*t+.26*ch)+.17*np.sin(2*np.pi*.37*t+.2)
            sea_sound=(.014*band(self.rng,DURATION,44,285)+.007*band(self.rng,DURATION,350,1580))*swell
            self.stems['spaces'][:,ch]=(room*room_motion*(1.-.64*sea)+sea*sea_sound)*end
        for s,msg in ((0,'室内远场'),(9.72,'折页海展开'),(16.8,'铜岸回声'),(23.72,'断岸气流'),(34.62,'纸海全景'),(40,'室内空间返回')):
            self.cue(s,'spaces',msg,'空间转场')


def compose():
    stage=Soundstage()
    stage.spaces()
    # The D–A–G cell moves between the dry print table and the wider paper sea.
    phrases=[
        (.72,'D4',.105,2.25,-.27),(2.04,'A4',.089,1.95,.13),(3.08,'G4',.077,1.65,-.08),
        (4.38,'D3',.082,2.65,-.17),(5.70,'E4',.060,1.70,.19),
        (8.71,'D5',.068,1.72,.06),(9.17,'A4',.088,2.04,-.23),(9.64,'G4',.093,2.13,.20),
        (10.08,'D3',.131,3.08,-.20),(10.86,'A3',.085,2.26,-.11),(11.46,'D4',.114,2.37,.22),
        (12.20,'F4',.091,2.30,-.03),(12.89,'A4',.102,2.37,.21),(13.58,'G4',.083,1.85,-.20),
        (14.48,'F3',.094,2.06,-.22),(15.35,'C4',.076,1.63,.14),(16.14,'D4',.068,1.47,.06),
        (17.06,'G3',.111,2.88,-.23),(17.72,'D4',.092,2.10,.09),(18.39,'A4',.103,2.22,.25),
        (19.08,'G4',.091,2.19,-.13),(19.78,'E4',.078,1.74,.10),(20.42,'D4',.067,1.38,-.14),
        (21.29,'C3',.080,2.50,-.24),(22.21,'G3',.071,1.96,.12),(23.03,'E4',.066,1.61,-.13),
        (24.09,'A3',.095,2.28,-.22),(24.74,'E4',.081,1.94,.05),(25.38,'B4',.067,1.45,.27),
        (26.04,'A4',.051,1.34,.12),
        (28.22,'D3',.083,2.30,-.16),(29.18,'A3',.067,1.90,.05),(30.02,'D4',.076,2.28,.13),
        (31.02,'F3',.098,2.27,-.20),(31.89,'C4',.094,2.40,.10),(32.58,'F4',.082,2.22,-.12),
        (33.25,'G4',.086,2.34,.24),(33.94,'A4',.089,2.24,.07),(34.58,'C5',.095,2.25,-.13),
        (35.13,'D3',.134,3.02,-.22),(35.23,'A3',.103,2.90,.06),(35.43,'D5',.128,3.02,.23),
        (36.13,'A4',.111,2.52,-.10),(36.84,'G4',.103,2.64,.19),(37.52,'F4',.094,2.39,-.23),
        (38.20,'A4',.093,2.52,.15),(38.86,'E5',.085,2.33,.30),(39.48,'D5',.075,2.10,-.05),
        (40.34,'D3',.080,2.81,-.22),(41.28,'A3',.070,2.40,.09),(42.80,'D4',.060,1.78,-.14),
        (44.16,'D3',.092,3.57,-.18),(44.31,'A3',.076,3.38,.12),(44.90,'D4',.086,2.92,-.14),
        (45.57,'A4',.073,2.22,.21),(46.15,'G4',.052,1.73,-.07),(46.93,'D4',.046,.98,.06),
    ]
    for sec,pitch,level,dec,pan in phrases:
        is_sea=any(s<=sec<e for s,e in ((9.6,14),(17,21),(24,28),(34.6,40)))
        stage.note(sec,pitch,level,dec,pan,.68 if is_sea else .23)
    for s,n,v,d,p in ((2.6,'D3',.018,3.75,-.22),(9.67,'D2',.055,4.85,-.16),(10.25,'A3',.037,3.68,.17),
                      (13.55,'F3',.033,3.78,-.12),(16.70,'G2',.051,4.89,-.19),(17.52,'D4',.025,3.85,.21),
                      (21.43,'E3',.027,2.66,.08),(23.74,'A2',.037,3.30,-.13),(28.47,'D3',.033,2.90,-.16),
                      (30.63,'F3',.040,4.60,.08),(33.47,'A3',.039,3.04,-.14),(34.54,'D2',.071,5.90,-.16),
                      (35.18,'A3',.050,4.85,.22),(36.02,'D4',.034,3.92,-.03),(40.05,'D3',.023,3.50,-.20),
                      (43.69,'D3',.033,4.16,-.14),(44.55,'A3',.024,3.18,.12)):
        stage.note(s,n,v,d,p,.58,True)
    foley=[
        (.34,'paper','fold',.78,.122,-.40,'指间小船'),(1.12,'paper','fold',1.18,.206,-.20,'母亲翻开第一幅海'),
        (2.39,'paper','crease',.76,.200,.07,'掌心压过折痕'),(3.31,'paper','touch',.16,.150,.21,'纸角落桌'),
        (4.40,'paper','fold',.93,.110,.27,'最后一折被提起'),(5.58,'paper','crease',.24,.078,.31,'折角悬停'),
        (8.0833,'paper','fold',.18,.036,-.21,'指腹与袖口首次接触'),(197/24,'machine','key',.10,.216,.08,'按键下压'),
        (202/24,'machine','key',.07,.073,.08,'按键回弹'),(8.55,'machine','drive',1.95,.103,.03,'电机启动与起步'),
        (10.13,'paper','crease',.94,.122,-.40,'纸峡展开'),(11.63,'paper','fold',.69,.077,.37,'船沿翻起'),
        (13.78,'machine','drive',3.35,.108,-.04,'双目镜头中的底盘行进'),(17.35,'paper','crease',.61,.085,-.27,'铜线掠过折痕'),
        (18.83,'paper','fold',.64,.073,.34,'纸船转向'),(20.75,'machine','drive',3.34,.084,.18,'底盘接近柜边'),
        (21.35,'paper','fold',.97,.164,.28,'母亲抬开纸角'),(22.46,'paper','crease',.33,.081,.32,'指尖稳住折边'),
        (24.33,'paper','crease',1.01,.100,-.30,'展开的纸峡尽头'),(25.84,'paper','touch',.17,.086,.31,'断岸纸边轻弹'),
        (28.14,'machine','arm',1.26,.128,-.09,'拖布臂起摆'),(29.6667,'machine','arm',1.125,.073,.09,'外摆接近工作位'),
        (30.78,'machine','drive',4.38,.092,-.13,'沿柜边持续行进'),(31.05,'machine','wipe',3.67,.201,.19,'湿布沿地面擦拭'),
        (34.98,'paper','crease',1.30,.188,-.36,'扇形纸海展开'),(35.61,'paper','fold',1.26,.166,.20,'第二道折边连起'),
        (36.38,'paper','crease',1.20,.121,.40,'最外层纸岸张开'),(38.05,'paper','fold',.83,.071,-.12,'铜色纸岸舒展'),
        (40.25,'paper','fold',1.02,.159,-.20,'母亲铺下最后一折'),(41.28,'paper','crease',.53,.085,-.1,'纸角被抚平'),
        (42.04,'paper','touch',.18,.163,.13,'孩子把小船落在纸海'),(42.28,'paper','fold',.37,.068,.19,'手指离开小船'),
    ]
    for event in foley:stage.foley(*event)
    stage.cue(739/24,'machine','拖布臂到达全伸位置','工作位，无提示音')
    return stage


def pcm24(path, audio):
    v=audio.astype('<i4',copy=False).reshape(-1)
    with wave.open(str(path),'wb') as writer:
        writer.setparams((2,3,SR,0,'NONE','not compressed'))
        writer.writeframes(v.view(np.uint8).reshape(-1,4)[:,:3].tobytes())


def load24(path):
    with wave.open(str(path),'rb') as reader:
        assert (reader.getnchannels(),reader.getsampwidth(),reader.getframerate(),reader.getnframes())==(2,3,SR,N)
        d=np.frombuffer(reader.readframes(N),np.uint8).reshape(-1,3).astype('int32')
    v=d[:,0]+(d[:,1]<<8)+(d[:,2]<<16)
    return ((v^0x800000)-0x800000).reshape(-1,2)


def meter(path):
    args=['ffmpeg','-nostdin','-hide_banner','-i',str(path),'-af',
          'loudnorm=I=-17.0:TP=-1.5:LRA=10:print_format=json','-f','null','-']
    out=subprocess.run(args,check=True,capture_output=True,text=True,encoding='utf8',errors='replace').stderr
    stats=json.loads(out[out.rfind('{'):out.rfind('}')+1])
    return {name:float(stats[name]) for name in ('input_i','input_tp','input_lra','input_thresh')}


def write_mix(stage, destination):
    destination.mkdir(parents=True,exist_ok=True)
    master=sum(stage.stems.values())
    t=clock(DURATION)
    tail=1-smooth(t,47.55,47.98)
    for stem in stage.stems.values():stem*=tail[:,None]
    master*=tail[:,None]
    with tempfile.TemporaryDirectory() as temp:
        original=Path(temp)/'premix.wav'
        pcm24(original,np.rint(master*8388607))
        first=meter(original)
    gain_db=min(-17.-first['input_i'],-1.7-first['input_tp'])
    gain=10**(gain_db/20)
    accumulator=np.zeros((N,2),np.int32)
    for name in STEMS:
        quant=np.rint(stage.stems[name]*gain*8388607).astype(np.int32)
        assert np.abs(quant).max()<8388608
        pcm24(destination/(name+'.wav'),quant)
        accumulator+=quant
    assert np.abs(accumulator).max()<8388608
    pcm24(destination/'mix.wav',accumulator)
    del master,accumulator,stage.stems
    verify=sum((load24(destination/(name+'.wav')) for name in STEMS),start=np.zeros((N,2),'int64'))
    mix=load24(destination/'mix.wav')
    difference=int(np.max(np.abs(verify-mix)))
    assert difference==0
    cues=sorted(stage.cues,key=lambda x:(x[0],x[3],x[4]))
    with (destination/'cues.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['start_frame_0_based','timecode_24fps','shot','stem','cue','sound'])
        writer.writerows(cues)
    final=meter(destination/'mix.wav')
    assert final['input_tp']<=-1.4,final
    seconds={}
    for n,(start,shot) in enumerate(SHOT):
        end=SHOT[n+1][0] if n+1<len(SHOT) else DURATION
        seg=mix[start*SR:end*SR].astype('float64')/8388608
        seconds[shot]={'in_s':start,'out_s_exclusive':end,'rms_dbfs':round(float(20*np.log10(np.sqrt(np.mean(seg**2)))),2)}
    report={'project':'把海铺到墙边 / The Last Fold','timebase':'24 fps, zero-based frame starts',
            'duration_seconds':DURATION,'frames':FPS*DURATION,'sample_rate_hz':SR,'samples_per_channel':N,
            'pcm_bits':24,'channels':2,'stems':list(STEMS),'peak_stem_sum_error_pcm_codes':difference,
            'original_synthesis':'All recorded samples are generated analytically from the included source. The button, robot and printing foley are designed sounds. No external recordings, samples or music libraries. The D-A-G motif bridges paper and product.',
            'gain_db':round(gain_db,3),'ffmpeg_ebu_r128_input':final,'shot_rms':seconds,'cue_count':len(cues),
            'sha256':{p.name:hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in [*(destination/(k+'.wav') for k in (*STEMS,'mix')),destination/'cues.csv']}}
    (destination/'mix-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'audio')
    result=write_mix(compose(),parser.parse_args().out)
    print(json.dumps(result['ffmpeg_ebu_r128_input']),result['cue_count'],'cues;',result['peak_stem_sum_error_pcm_codes'],'PCM sum error')
