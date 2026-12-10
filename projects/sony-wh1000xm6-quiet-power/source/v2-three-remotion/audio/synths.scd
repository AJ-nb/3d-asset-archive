// SynthDefs for the XM6 v2 score. Every source writes to bus 16 (dry) and bus 18 (reverb send).
// \verb reads 18 and adds to 16, \master reads 16 and writes the limited mix to the hardware out.
~defs = [
  SynthDef(\master, { |gain = 1.0|
    var sig = In.ar(16, 2) * gain;
    sig = (sig * 1.15).tanh;
    sig = Limiter.ar(sig, 0.92, 0.008);
    Out.ar(0, sig);
  }),
  SynthDef(\verb, {
    var sig = In.ar(18, 2);
    sig = FreeVerb2.ar(sig[0], sig[1], 1.0, 0.82, 0.4);
    Out.ar(16, sig * 0.9);
  }),
  SynthDef(\kick, { |amp = 0.9, punch = 1, dec = 0.42|
    var env = EnvGen.ar(Env.perc(0.001, dec, 1, -6), doneAction: 2);
    var f = EnvGen.ar(Env([190, 54, 44], [0.03, 0.3], -5));
    var sig = SinOsc.ar(f) * env;
    sig = sig + (HPF.ar(WhiteNoise.ar, 2500) * EnvGen.ar(Env.perc(0.0005, 0.01)) * 0.35 * punch);
    sig = (sig * 1.7).tanh * amp;
    Out.ar(16, sig ! 2);
  }),
  SynthDef(\snare, { |amp = 0.5, pan = 0, dec = 0.2, tone = 190|
    var n = BPF.ar(WhiteNoise.ar, 2600, 1.1) * EnvGen.ar(Env.perc(0.001, dec, 1, -5));
    var t = SinOsc.ar(EnvGen.ar(Env([tone * 1.8, tone], [0.04]))) * EnvGen.ar(Env.perc(0.001, 0.08)) * 0.6;
    var sig = (n * 2.2 + t) * amp;
    Line.kr(0, 0, dec + 0.1, doneAction: 2);
    Out.ar(16, Pan2.ar(sig, pan)); Out.ar(18, Pan2.ar(sig * 0.15, pan));
  }),
  SynthDef(\clap, { |amp = 0.5, pan = 0|
    var e = EnvGen.ar(Env([0, 1, 0.2, 1, 0.2, 1, 0], [0.001, 0.008, 0.001, 0.008, 0.001, 0.16], -4), doneAction: 2);
    var sig = BPF.ar(WhiteNoise.ar, 1400, 0.7) * e * 3 * amp;
    Out.ar(16, Pan2.ar(sig, pan)); Out.ar(18, Pan2.ar(sig * 0.25, pan));
  }),
  SynthDef(\hat, { |amp = 0.25, dec = 0.05, pan = 0|
    var sig = HPF.ar(WhiteNoise.ar, 7500) * EnvGen.ar(Env.perc(0.001, dec, 1, -6), doneAction: 2) * amp;
    Out.ar(16, Pan2.ar(sig, pan));
  }),
  SynthDef(\bass, { |freq = 55, amp = 0.5, dur = 0.2, wob = 0, rate = 4, cut = 700|
    var env = EnvGen.ar(Env([0, 1, 1, 0], [0.004, dur, 0.04]), doneAction: 2);
    var sig = Mix(Saw.ar(freq * [1, 1.006, 0.497])) * 0.4 + (SinOsc.ar(freq * 0.5) * 0.6);
    var lfo = SinOsc.kr(rate, 1.5pi).range(cut * 0.25, cut * 3.2);
    var c = (cut * (1 - wob)) + (lfo * wob);
    sig = RLPF.ar(sig, c.clip(40, 12000), 0.22);
    sig = (sig * 2.2).tanh * env * amp;
    Out.ar(16, sig ! 2);
  }),
  SynthDef(\vox, { |freq = 440, amp = 0.3, dur = 0.2, vowel = 0, pan = 0, glide = 0|
    var f = freq * (1 + (SinOsc.kr(6.2) * 0.012)) * EnvGen.kr(Env([1 + glide, 1], [0.07], -3));
    var src = Saw.ar(f) + (Pulse.ar(f * 1.003, 0.35) * 0.5);
    var tbl = [[800, 400, 350, 450, 325], [1150, 1700, 2100, 800, 700], [2900, 2600, 2900, 2830, 2530]];
    var fs = tbl.collect { |row| Select.kr(vowel, row) };
    var sig = Mix(BBandPass.ar(src, fs, [0.14, 0.11, 0.09]) * [1.0, 0.7, 0.35]) * 3.2;
    var env = EnvGen.ar(Env([0, 1, 0.85, 0], [0.012, dur, 0.07]), doneAction: 2);
    sig = sig * env * amp;
    Out.ar(16, Pan2.ar(sig, pan)); Out.ar(18, Pan2.ar(sig * 0.22, pan));
  }),
  SynthDef(\pad, { |freq = 220, amp = 0.15, dur = 2, cut = 1400|
    var env = EnvGen.ar(Env([0, 1, 1, 0], [dur * 0.25, dur * 0.5, dur * 0.5], \sin), doneAction: 2);
    var sig = Mix(Saw.ar(freq * [1, 1.004, 0.996, 2.002])) * 0.25;
    sig = LPF.ar(sig, cut) * env * amp;
    Out.ar(16, [sig, DelayN.ar(sig, 0.02, 0.013)]); Out.ar(18, (sig * 0.4) ! 2);
  }),
  SynthDef(\bell, { |freq = 880, amp = 0.2, pan = 0, dec = 1.6|
    var m = SinOsc.ar(freq * 3.5) * freq * 1.2 * EnvGen.ar(Env.perc(0.001, dec * 0.4));
    var sig = SinOsc.ar(freq + m) * EnvGen.ar(Env.perc(0.002, dec, 1, -4), doneAction: 2) * amp;
    Out.ar(16, Pan2.ar(sig, pan)); Out.ar(18, Pan2.ar(sig * 0.35, pan));
  }),
  SynthDef(\pluck, { |freq = 440, amp = 0.2, pan = 0, cut = 3000|
    var sig = Pulse.ar(freq, 0.3) * EnvGen.ar(Env.perc(0.001, 0.14, 1, -6), doneAction: 2);
    sig = RLPF.ar(sig, cut, 0.3) * amp;
    Out.ar(16, Pan2.ar(sig, pan)); Out.ar(18, Pan2.ar(sig * 0.2, pan));
  }),
  // ---- the noise villains
  SynthDef(\horn, { |amp = 0.4, freq = 392, dur = 0.32, pan = 0|
    var env = EnvGen.ar(Env([0, 1, 1, 0], [0.01, dur, 0.05]), doneAction: 2);
    var sig = Mix(Pulse.ar([freq, freq * 1.26, freq * 1.005], 0.45)) * 0.4;
    sig = LPF.ar(sig, 2600) * env * amp;
    Out.ar(16, Pan2.ar(sig, pan)); Out.ar(18, Pan2.ar(sig * 0.2, pan));
  }),
  SynthDef(\buzz, { |amp = 0.35, freq = 98, dur = 0.4, pan = 0|
    var env = EnvGen.ar(Env([0, 1, 1, 0], [0.01, dur, 0.06]), doneAction: 2);
    var sig = Saw.ar(freq * [1, 1.01]).sum * LFPulse.ar(37).range(0.35, 1);
    sig = LPF.ar(sig, 2200) * env * amp;
    Out.ar(16, Pan2.ar(sig, pan));
  }),
  SynthDef(\beep, { |amp = 0.25, freq = 1975, dur = 0.1, pan = 0|
    var env = EnvGen.ar(Env([0, 1, 1, 0], [0.002, dur, 0.01]), doneAction: 2);
    var sig = SinOsc.ar(freq) * env * amp;
    Out.ar(16, Pan2.ar(sig, pan)); Out.ar(18, Pan2.ar(sig * 0.3, pan));
  }),
  SynthDef(\clang, { |amp = 0.35, pan = 0, base = 523|
    var exc = WhiteNoise.ar * EnvGen.ar(Env.perc(0.0005, 0.01));
    var sig = Klank.ar(`[[1, 2.506, 4.01, 6.44, 8.2] * base, [1, 0.7, 0.5, 0.35, 0.2], [0.9, 0.7, 0.5, 0.35, 0.25]], exc) * amp;
    Line.kr(0, 0, 1.0, doneAction: 2);
    Out.ar(16, Pan2.ar(sig, pan)); Out.ar(18, Pan2.ar(sig * 0.3, pan));
  }),
  SynthDef(\sizzle, { |amp = 0.3, dur = 0.4, pan = 0|
    var env = EnvGen.ar(Env([0, 1, 1, 0], [0.005, dur, 0.05]), doneAction: 2);
    var sig = (Dust2.ar(900) * 0.8 + HPF.ar(WhiteNoise.ar, 4000) * LFPulse.ar(60).range(0, 0.6)) * env * amp;
    Out.ar(16, Pan2.ar(sig, pan));
  }),
  SynthDef(\whirr, { |amp = 0.3, dur = 0.45, pan = 0|
    var env = EnvGen.ar(Env([0, 1, 1, 0], [0.02, dur, 0.06]), doneAction: 2);
    var f = 280 + (SinOsc.kr(32) * 90) + EnvGen.kr(Env([0, 160], [dur]));
    var sig = BPF.ar(Saw.ar(f), f * 2, 0.6) * 2 * env * amp;
    Out.ar(16, Pan2.ar(sig, pan));
  }),
  SynthDef(\boom, { |amp = 0.6, dec = 0.8, pan = 0|
    var f = EnvGen.ar(Env([110, 34], [dec * 0.6], -4));
    var sig = SinOsc.ar(f) * EnvGen.ar(Env.perc(0.002, dec, 1, -4), doneAction: 2);
    sig = sig + (LPF.ar(BrownNoise.ar, 500) * EnvGen.ar(Env.perc(0.005, dec * 0.7)) * 0.6);
    sig = (sig * 1.5).tanh * amp;
    Out.ar(16, Pan2.ar(sig, pan)); Out.ar(18, Pan2.ar(sig * 0.15, pan));
  }),
  // ---- mechanics and transitions
  SynthDef(\click, { |amp = 0.4, pan = 0, base = 2200|
    var exc = WhiteNoise.ar * EnvGen.ar(Env.perc(0.0003, 0.004));
    var sig = Klank.ar(`[[1, 1.47, 2.31] * base, [1, 0.6, 0.4], [0.05, 0.04, 0.03]], exc) * 3;
    sig = sig + (SinOsc.ar(EnvGen.ar(Env([160, 60], [0.05]))) * EnvGen.ar(Env.perc(0.001, 0.07)) * 0.7);
    Line.kr(0, 0, 0.3, doneAction: 2);
    Out.ar(16, Pan2.ar(sig * amp, pan)); Out.ar(18, Pan2.ar(sig * amp * 0.25, pan));
  }),
  SynthDef(\riser, { |amp = 0.3, dur = 2.0, f0 = 300, f1 = 7000|
    var env = EnvGen.ar(Env([0, 1, 0], [dur * 0.97, dur * 0.03], [3, -4]), doneAction: 2);
    var c = EnvGen.ar(Env([f0, f1], [dur], \exp));
    var sig = BPF.ar(WhiteNoise.ar, c, 0.35) * 2 + (Saw.ar(c * 0.25) * 0.15);
    sig = sig * env * amp;
    Out.ar(16, [sig, DelayN.ar(sig, 0.02, 0.011)]); Out.ar(18, (sig * 0.3) ! 2);
  }),
  SynthDef(\whoosh, { |amp = 0.3, dur = 0.6, f0 = 400, f1 = 4000, pan = 0|
    var env = EnvGen.ar(Env([0, 1, 0], [dur * 0.5, dur * 0.5], \sin), doneAction: 2);
    var sig = BPF.ar(WhiteNoise.ar, EnvGen.ar(Env([f0, f1], [dur], \exp)), 0.5) * 2.5 * env * amp;
    Out.ar(16, Pan2.ar(sig, pan)); Out.ar(18, Pan2.ar(sig * 0.3, pan));
  }),
  SynthDef(\impact, { |amp = 0.8, dec = 1.6|
    var sub = SinOsc.ar(EnvGen.ar(Env([90, 28], [dec * 0.5], -3))) * EnvGen.ar(Env.perc(0.002, dec, 1, -4));
    var nz = LPF.ar(WhiteNoise.ar, EnvGen.ar(Env([9000, 300], [dec * 0.4], \exp))) * EnvGen.ar(Env.perc(0.001, dec * 0.5, 1, -5));
    var sig = ((sub * 1.2 + nz * 0.7) * 1.4).tanh * amp;
    Line.kr(0, 0, dec + 0.2, doneAction: 2);
    Out.ar(16, sig ! 2); Out.ar(18, (sig * 0.35) ! 2);
  }),
  SynthDef(\ping, { |amp = 0.25, freq = 1760, pan = 0|
    var sig = SinOsc.ar(freq * EnvGen.ar(Env([1, 1.02], [0.6]))) * EnvGen.ar(Env.perc(0.002, 0.9, 1, -5), doneAction: 2) * amp;
    Out.ar(16, Pan2.ar(sig, pan)); Out.ar(18, Pan2.ar(sig * 0.5, pan));
  }),
  // anti-phase gag: a noise chord plus its exact inverse that fades in, so the sum dies to silence
  SynthDef(\cancel, { |amp = 0.4, dur = 0.9|
    var n = LPF.ar(Saw.ar([98, 123.5, 146.8]).sum * 0.3 + (PinkNoise.ar * 0.5), 2500);
    var inv = n.neg * EnvGen.ar(Env([0, 1], [dur * 0.7], 2));
    var sig = (n + inv) * EnvGen.ar(Env([0, 1, 1, 0], [0.005, dur, 0.02]), doneAction: 2) * amp;
    Out.ar(16, sig ! 2);
  }),
  SynthDef(\tape, { |amp = 0.3, dur = 1.2|
    var f = EnvGen.ar(Env([900, 60], [dur], \exp));
    var sig = (Saw.ar(f) * 0.3 + BPF.ar(WhiteNoise.ar, f * 3, 0.5)) * EnvGen.ar(Env([0, 1, 0], [0.05, dur], -2), doneAction: 2) * amp;
    Out.ar(16, sig ! 2);
  }),
];
