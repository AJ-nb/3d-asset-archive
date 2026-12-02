"""Deterministic original 18 s electronic score, Foley and room-tone stems."""
from pathlib import Path
import math
import re
import subprocess
import wave
import numpy as np

RATE = 48000
DURATION = 18
N = RATE * DURATION
RNG_SEED = 240123


def timebase(duration):
    return np.arange(round(duration * RATE)) / RATE


def ease(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)


def envelope(t, onset=.01, release=.08):
    return ease(t / onset) * ease((t[-1] - t) / release)


def add(track, when, sound, pan=0.):
    start = int(round(when*RATE))
    stop = min(N, start+len(sound))
    if stop <= start:
        return
    sound = sound[:stop-start]
    angle = (1+pan)*np.pi/4
    track[start:stop] += sound[:, None]*np.array([np.cos(angle), np.sin(angle)])


def low_noise(rng, t, spacing):
    knots = np.arange(0, len(t) + spacing, spacing)
    return np.interp(np.arange(len(t)), knots, rng.standard_normal(len(knots)))


def freq(midi):
    return 440.*2**((midi-69.)/12)


def pluck(hz, duration, decay, color=1.):
    t=timebase(duration)
    p=2*np.pi*hz*t
    return (np.sin(p + .50*np.exp(-t*19)*np.sin(2*p)) +
            .26*color*np.exp(-t*8)*np.sin(2*p) +
            .09*color*np.exp(-t*14)*np.sin(3*p))*np.exp(-t*decay)*envelope(t,.006,.06)


def save_pcm24(path, sound):
    q = np.round(np.clip(sound,-1,1)*8388607).astype(np.int32)
    raw = np.stack((q & 255,(q>>8)&255,(q>>16)&255),axis=-1).astype(np.uint8)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(3)
        f.setframerate(RATE)
        f.writeframes(raw.tobytes())


def meter(path, ffmpeg):
    p=subprocess.run([ffmpeg,"-hide_banner","-nostats","-i",str(path),"-af",
                      "ebur128=peak=true","-f","null","-"],capture_output=True,text=True,
                     encoding="utf-8",errors="replace",check=True)
    matches=re.findall(r"I:\s+([-\d.]+) LUFS",p.stderr)
    peak=re.findall(r"Peak:\s+([-\d.]+) dBFS",p.stderr)
    return float(matches[-1]), float(peak[-1])


def build(directory, ffmpeg):
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(RNG_SEED)
    music=np.zeros((N,2),dtype=np.float64)
    foley=np.zeros_like(music)
    room=np.zeros_like(music)
    # Suspended D minor add9 motif. The quiet opening blooms into one 120 BPM groove.
    chords=[(50,57,64,65),(46,53,60,62),(48,55,62,64),(45,52,59,62),(50,57,64,65)]
    for when, length, chord in zip([0,3.50,8.,12.,15.],[3.65,4.62,4.14,3.2,3.0],chords):
        t=timebase(length)
        for j, pitch in enumerate(chord):
            hz=freq(pitch+12)
            for d,pan in [(-.0014,-.65),(.0014,.65)]:
                p=2*np.pi*hz*(1+d)*t+.7*j
                add(music,when,.020*(np.sin(p)+.15*np.sin(2*p))*envelope(t,.42,.56),pan)
    for i in range(35):
        when=.5*i
        if i in (0,1,2,3,15,23,29,33,34):
            continue
        t=timebase(.34)
        kphase=2*np.pi*(46*t + 5.5*(1.-np.exp(-t*28)))
        add(music,when,.19*np.sin(kphase)*np.exp(-t*16)*envelope(t,.002,.05))
        if i%2:
            t=timebase(.085)
            tick=np.diff(rng.standard_normal(len(t)+1))*np.exp(-t*75)*envelope(t,.002,.015)
            add(music,when+.25,.011*tick,(-1)**(i//2)*.32)
    for when, root in [(2.5,38),(3.5,34),(5,34),(6.5,41),(8,36),(9.5,36),(11,43),
                       (12,33),(13.5,40),(15,38),(16.5,38)]:
        add(music,when, .145*pluck(freq(root),.84,3.2,.35))
    notes=[(.48,74),(1.05,81),(2.02,76),(3.55,70),(4.26,77),(5.51,74),(6.26,72),
           (7.03,77),(8.04,72),(8.78,79),(9.5,76),(10.26,74),(11.03,79),
           (12.04,69),(12.8,76),(13.5,71),(14.28,74),(15.,74),(15.52,81),(16.52,76),(17.02,74)]
    for j,(when,pitch) in enumerate(notes):
        sound=.068*pluck(freq(pitch),.86,4.7,1.)
        side=(-1)**j*.36
        add(music,when,sound,side)
        add(music,when+.1875,.21*sound,-side)
        add(music,when+.375,.08*sound,side)

    # Product sounds are designed, not recordings of the device.
    def glide(at,duration,hz0,hz1,amp,pan):
        t=timebase(duration)
        moving=hz0+(hz1-hz0)*ease(t/duration)
        phase=2*np.pi*np.cumsum(moving)/RATE
        mechanical=(np.sin(phase)+.16*np.sin(2*phase)+.07*np.sin(4*phase))
        add(foley,at,amp*mechanical*envelope(t,.08,.16),pan)

    for at, length, hz0, hz1, amp, pan in [
            (.19,1.05,96,151,.036,-.18),(3.52,.72,175,298,.10,.50),
            (4.13,2.42,101,109,.034,.49),(7.24,.55,266,141,.059,.31),
            (9.48,2.10,165,113,.046,-.16),(12.02,1.56,118,76,.077,.1)]:
        glide(at,length,hz0,hz1,amp,pan)
    for at,pan in [(4.20,.53),(7.75,.34),(13.56,-.04),(13.64,.15)]:
        t=timebase(.11)
        contact=(low_noise(rng,t,13)*.45+np.sin(2*np.pi*285*t))
        add(foley,at,.116*contact*np.exp(-t*48)*envelope(t,.002,.025),pan)
    for at,duration,pan in [(4.28,2.8,.48),(9.36,2.21,-.12)]:
        t=timebase(duration)
        friction=(low_noise(rng,t,7)-low_noise(rng,t,26)) * (.65+.15*np.cos(34*t))
        add(foley,at,.023*friction*envelope(t,.22,.35),pan)
    for j in range(23):
        at=9.68+j*.067+rng.uniform(-.018,.018)
        t=timebase(.045)
        grains=(np.sin(2*np.pi*rng.uniform(1350,3800)*t)+.5*rng.standard_normal(len(t)))
        add(foley,at,.020*grains*np.exp(-t*120)*envelope(t,.001,.01),.44-j*.031)
    t=timebase(1.18)
    water=(.45*low_noise(rng,t,7)+.23*low_noise(rng,t,21)+.18*rng.standard_normal(len(t)))
    add(foley,13.75,.112*water*envelope(t,.045,.17),-.18)
    for at,pan in [(13.75,-.40),(13.82,.36),(13.90,-.22),(13.99,.44),(14.56,.04),(14.83,-.12)]:
        t=timebase(.145); hz=rng.uniform(870,1810)
        drop=np.sin(2*np.pi*(hz*t+21*(1-np.exp(-t*24)))) * np.exp(-t*37)
        add(foley,at,.044*drop*envelope(t,.002,.025),pan)
    for at, duration, pan in [(2.98,.48,-.36),(7.64,.36,.22),(11.66,.33,.32),(14.60,.40,-.24)]:
        t=timebase(duration)
        rise=(.7*low_noise(rng,t,15)+.3*low_noise(rng,t,4))
        add(foley,at,.040*rise*ease(t/duration)**2*envelope(t,.06,.04),pan)
    for j,pan in enumerate([-.83,.83]):
        t=timebase(DURATION)
        air=.005*low_noise(rng,t,19)+.004*low_noise(rng,t,110)+.003*np.sin(2*np.pi*(62+j*.27)*t)
        add(room,0,air*(.80+.2*np.sin(t*.53+j))*envelope(t,.55,.95),pan)
    end=timebase(DURATION)
    fade=(ease(end/.06)*ease((DURATION-end)/.52))[:,None]
    tracks=[music*fade,foley*fade,room*fade]
    mix=sum(tracks)
    master=directory/"mix.wav"
    save_pcm24(master,mix)
    loudness,peak=meter(master,ffmpeg)
    gain=10**(min(-16.5-loudness,-1.4-peak)/20.)
    for label,track in zip(["music","foley","ambience"],tracks):
        save_pcm24(directory/(label+".wav"),gain*track)
    save_pcm24(master,mix*gain)
    return {"duration_seconds":DURATION,"sample_rate":RATE,"channels":2,"pcm_bits":24,
            "loudness_lufs":meter(master,ffmpeg)[0], "true_peak_dbtp":meter(master,ffmpeg)[1],
            "tempo_bpm":120,"noise_seed":RNG_SEED,"stems":["music.wav","foley.wav","ambience.wav"]}
