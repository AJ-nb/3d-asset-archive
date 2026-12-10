import React from "react";
import { Composition } from "remotion";
import { Film } from "./Film";
export const FPS = 60;
export const TOTAL = 2700;
export const Root: React.FC = () => (
  <Composition id="Film" component={Film} durationInFrames={TOTAL} fps={FPS} width={1080} height={1920} />
);
