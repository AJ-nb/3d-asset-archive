import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, Audio } from "remotion";
import { World } from "./three/world";
import { Overlay } from "./Overlay";

const fontsReady = (async () => {
  const faces = [new FontFace("NotoBold", `url(${staticFile("fonts/NotoSansSC-Bold.otf")})`), new FontFace("ImpactX", `url(${staticFile("fonts/impact.ttf")})`)];
  await Promise.all(faces.map((f) => f.load().then((l) => document.fonts.add(l))));
})();

export const Film: React.FC<{ audio?: boolean }> = ({ audio }) => {
  const frame = useCurrentFrame();
  const ref = useRef<HTMLCanvasElement>(null);
  const [world, setWorld] = useState<World | null>(null);
  const [handle] = useState(() => delayRender("world"));
  useEffect(() => {
    const w = new World(ref.current!);
    Promise.all([fontsReady, w.init({ latin: staticFile("fonts/latin.json"), cjk: staticFile("fonts/cjk.json"), bin: staticFile("phys/bake.bin"), json: staticFile("phys/bake.json") })])
      .then(() => setWorld(w))
      .catch((e) => { console.error("init failed", e?.stack || e); });
  }, []);
  if (world) world.update(frame);
  useLayoutEffect(() => {
    if (!world) return;
    world.render();
    continueRender(handle);
  }, [frame, world]);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <canvas ref={ref} width={1080} height={1920} style={{ width: 1080, height: 1920, position: "absolute" }} />
      <AbsoluteFill><Overlay frame={frame} world={world} /></AbsoluteFill>
      {audio ? <Audio src={staticFile("audio/mix.wav")} /> : null}
    </AbsoluteFill>
  );
};
