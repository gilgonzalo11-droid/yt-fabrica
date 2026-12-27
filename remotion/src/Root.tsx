import React from "react";
import { Composition } from "remotion";
import { EditedVideoComposition } from "./editing/EditedVideo";
import { ReiniciaMasterComposition } from "./ReiniciaMasterVideo";
import { ReiniciaThumbnailComposition } from "./ReiniciaThumbnail";
import { ReiniciaMotionDesignDemoComposition } from "./motion-system/MotionDesignDemo";
import { ReiniciaMotionCoverageCompositions } from "./motion-system/MotionCoverageShowcase";
import { INTRO } from "./Intro";
import { Video, VideoProps, sceneDurationFrames } from "./Video";
import defaultData from "../data.json";

const defaultProps = defaultData as unknown as VideoProps;

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="Video"
        component={Video as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={300}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={defaultProps as unknown as Record<string, unknown>}
        calculateMetadata={({ props }) => {
          const typed = props as unknown as VideoProps;
          const escenas = Array.isArray(typed.escenas) ? typed.escenas : [];
          const introFrames = typed.titulo ? INTRO : 0;
          const scenesFrames = escenas.reduce((acc, sc) => {
            return acc + sceneDurationFrames(sc);
          }, 0);
          return {
            durationInFrames: Math.max(1, introFrames + scenesFrames),
          };
        }}
      />
      <EditedVideoComposition />
      <ReiniciaMasterComposition />
      <ReiniciaThumbnailComposition />
      <ReiniciaMotionDesignDemoComposition />
      <ReiniciaMotionCoverageCompositions />
    </>
  );
};
