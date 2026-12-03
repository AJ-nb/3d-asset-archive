"""Create the portrait stereo mix from the calibrated 48 kHz main master."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from sound import ROOT, load24, meter, pcm24

def build(directory):
    source=directory/"mix.wav"
    target=directory/"mix-mobile.wav"
    # Keep the centre fixed, reduce side level by 24%, and reserve low-end headroom.
    filters="highpass=f=38:p=2,lowshelf=f=150:t=q:w=0.707:g=-1.4,pan=stereo|c0=0.88*c0+0.12*c1|c1=0.12*c0+0.88*c1"
    with tempfile.TemporaryDirectory() as folder:
        pre=Path(folder)/"mobile-pregain.wav"
        subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y","-i",str(source),
                        "-af",filters,"-c:a","pcm_s24le",str(pre)],check=True)
        levels=meter(pre)
        gain_db=min(-16.4-levels["input_i"],-1.4-levels["input_tp"])
        audio=load24(pre).astype(np.float64)*10**(gain_db/20)
        assert np.abs(audio).max()<8388608
        pcm24(target,np.rint(audio).astype(np.int32))
    final=meter(target);assert final["input_tp"]<=-1.32
    mono=(audio[:,0]+audio[:,1])*.5
    corr=float(np.corrcoef(audio[:,0],audio[:,1])[0,1])
    report={"source":"mix.wav","master":"mix-mobile.wav","stereo_width":0.76,"highpass_hz":38,
            "bass_shelf_hz":150,"bass_shelf_db":-1.4,"gain_db":round(gain_db,3),
            "sample_rate_hz":48000,"duration_seconds":48,"pcm_bits":24,"channels":2,
            "ffmpeg_ebu_r128_input":final,"left_right_correlation":round(corr,5),
            "mono_vs_stereo_rms_db":round(float(10*np.log10(np.mean(mono**2)/np.mean(audio**2))),3)}
    for key,p in (("sha256",target),("source_sha256",source)):
        with p.open("rb") as stream:report[key]=hashlib.file_digest(stream,"sha256").hexdigest()
    (directory/"mix-mobile-report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(json.dumps(report))
if __name__=="__main__":build(ROOT/"audio")
