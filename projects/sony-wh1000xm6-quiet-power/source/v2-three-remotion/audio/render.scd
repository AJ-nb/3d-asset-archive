// Build the NRT score from synths.scd + events.scd and write score.osc next to this file.
// Then: scsynth -N score.osc _ score.wav 48000 WAV int24 -o 2
(
var dir = thisProcess.nowExecutingPath.dirname;
var score = Score.new;
(dir +/+ "synths.scd").load;
(dir +/+ "events.scd").load;
~defs.do { |d| score.add([0.0, ['/d_recv', d.asBytes]]) };
score.add([0.001, ['/s_new', \verb, 1001, 1, 0]]);
score.add([0.001, ['/s_new', \master, 1002, 1, 0]]);
~ev.do { |e| score.add([e[0] + 0.01, ['/s_new', e[1], -1, 0, 0] ++ e[2]]) };
// true digital silence before the post-chorus drop: the master is gated
~gate.do { |g| score.add([g[0], ['/n_set', 1002, \gain, g[1]]]) };
score.add([~dur, ['/c_set', 0, 0]]);
score.sort;
score.writeOSCFile(dir +/+ "score.osc");
("WROTE " ++ (dir +/+ "score.osc")).postln;
0.exit;
)
