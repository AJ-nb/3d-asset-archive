"""Measure cue presence on the delivered PCM stems independently of the composer."""
import json
from pathlib import Path
import subprocess

import numpy as np


ROOT = Path(__file__).resolve().parent
SR = 48000
SPF = 2000


def load(path):
    data=subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(path),'-f','f32le','pipe:1'])
    return np.frombuffer(data,'<f4').reshape(-1,2).astype(np.float64)


def rms_db(values):
    return float(10*np.log10(max(1e-14,np.mean(values**2))))


def summarize(window):
    mono=window.mean(axis=1);w=np.hanning(len(mono))
    power=abs(np.fft.rfft(mono*w))**2
    bins=np.fft.rfftfreq(len(w),1/SR)
    center=np.sum(power*bins)/max(1e-12,power.sum())
    return dict(rmsDBFS=round(rms_db(window),2),centroidHz=round(float(center),1))


def run(version,events):
    rec={}
    sfx,music,mix=[load(ROOT/(version+'-'+kind+'.wav')) for kind in ('sfx','music','mix')]
    assert np.max(np.abs(sfx+music-mix))<=2**-22
    for e in events:
        a=e['sample'];b=e.get('endSample',a+4800)
        assert a==e['frame']*SPF
        t=sfx[a:b];m=music[a:b]
        name=e['event']; stats=summarize(t)
        stats['sfxVsMusicRmsDB']=round(rms_db(t)-rms_db(m),2)
        if name.startswith('手指接触'):
            assert b-a==3*SR
            blocks=[round(rms_db(block),2) for block in t.reshape(12,SR//4,2)]
            assert min(blocks)>-37
            stats['quarterSecondRmsDBFS']=blocks
        if name.startswith('稳定余响'):
            # The final 100 ms decay is objectively below the first 100 ms of the hold.
            stats['first100msMixDBFS']=round(rms_db(mix[a:a+4800]),2)
            stats['last100msMixDBFS']=round(rms_db(mix[-4800:]),2)
            assert stats['last100msMixDBFS']<stats['first100msMixDBFS']-10
        else:
            assert stats['rmsDBFS']>-40
        rec[name]=stats
    # Frictional rail motion has much more upper-band energy than a padded hinge.
    assert rec['脚托拉轨']['centroidHz']>rec['脚托绕轴翻转']['centroidHz']*1.7
    return rec


if __name__=='__main__':
    cues=json.loads((ROOT/'cues.json').read_text(encoding='utf-8'))
    report={name:run(name,cues[name]['events']) for name in ('wide','tall')}
    report['method']='FFmpeg decode. Stereo unweighted RMS by annotated region; a 100 ms window for point events. Spectral centroid uses a Hann-windowed mono fold. Levels describe delivered audio, not hardware measurements or a listening-panel evaluation.'
    (ROOT/'event-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    for k in ('wide','tall'):
        print(k, 'rail/hinge spectral centroids (Hz)',report[k]['脚托拉轨']['centroidHz'],report[k]['脚托绕轴翻转']['centroidHz'])
