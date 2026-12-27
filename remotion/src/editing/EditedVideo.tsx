import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Composition,
  Sequence,
  getStaticFiles,
  staticFile,
} from 'remotion';
import { INTRO, Intro } from '../Intro';
import { Subs } from '../Video';
import { Scene } from './Scene';
import type { EditPlan } from './types';

// Color grade ÚNICO para todos los videos (consistencia de canal). Cambialo acá y cambia en todos.
export const GRADE = 'contrast(1.06) saturate(1.08) brightness(1.02)';
const MUSIC = 0.079; // -22 dB bajo la voz
const TAIL = 10;

const GradeOverlay: React.FC = () => (
  <AbsoluteFill
    style={{
      zIndex: 2000,
      pointerEvents: 'none',
      background: 'radial-gradient(ellipse at center, transparent 62%, rgba(0,0,0,.38) 100%)',
    }}
  />
);

export interface EditedVideoProps {
  plan: EditPlan;
}

export const EditedVideo: React.FC<EditedVideoProps> = ({ plan }) => {
  const fps = plan.fps > 0 ? plan.fps : 30;
  const scenes = Array.isArray(plan.scenes) ? plan.scenes : [];
  const introFrames = plan.title ? INTRO : 0;
  const subtitles = Array.isArray(plan.subtitles) ? plan.subtitles : [];
  const hasGlobalSubs = subtitles.length > 0;

  const wins = scenes
    .filter((s) => s.silenceBefore && s.punchAt?.length)
    .map((s) => {
      const end = introFrames + Math.round((s.start + s.punchAt![0]) * fps);
      return [end - Math.round(s.silenceBefore! * fps), end] as const;
    });
  const duck = (f: number) => (wins.some(([a, b]) => f >= a && f <= b) ? 0 : 1);

  return (
    <AbsoluteFill style={{ background: '#000', filter: GRADE }}>
      {introFrames > 0 && plan.title ? (
        <Sequence from={0} durationInFrames={introFrames} style={{ zIndex: 1500 }}>
          <Intro titulo={plan.title} sub={plan.subtitle} />
        </Sequence>
      ) : null}

      {scenes.map((s, i) => {
        const tail = s.techniques.includes('transition') && s.transitionOut ? TAIL : 0;
        const durationInFrames = Math.max(1, Math.round(s.dur * fps) + tail);
        return (
          <Sequence
            key={s.id}
            from={introFrames + Math.max(0, Math.round(s.start * fps))}
            durationInFrames={durationInFrames}
            style={{ zIndex: 1000 - i }}
          >
            <Scene s={s} />
          </Sequence>
        );
      })}

      <GradeOverlay />

      {hasGlobalSubs
        ? subtitles.map((cue, idx) => {
            const cueDur = Math.max(1, Math.round(Number(cue.durationInFrames) || 1));
            const cueFrom = introFrames + Math.max(0, Math.round(Number(cue.from) || 0));
            return cue.texto ? (
              <Sequence key={`sub-${idx}`} from={cueFrom} durationInFrames={cueDur} style={{ zIndex: 2100 }}>
                <Subs texto={cue.texto} totalFrames={cueDur} />
              </Sequence>
            ) : null;
          })
        : null}

      {plan.voiceSrc && (
        <Sequence from={introFrames}>
          <Audio src={staticFile(plan.voiceSrc)} />
        </Sequence>
      )}
      {plan.musicSrc && <Audio src={staticFile(plan.musicSrc)} loop volume={(f) => MUSIC * duck(f)} />}
    </AbsoluteFill>
  );
};

const EMPTY_PLAN: EditPlan = { fps: 30, scenes: [] };

export const EditedVideoComposition: React.FC = () => (
  <Composition
    id="EditedVideo"
    component={EditedVideo as unknown as React.FC<Record<string, unknown>>}
    width={1920}
    height={1080}
    fps={30}
    durationInFrames={900}
    defaultProps={{ plan: EMPTY_PLAN } as unknown as Record<string, unknown>}
    calculateMetadata={async ({ props }) => {
      const incoming = (props as unknown as Partial<EditedVideoProps>)?.plan;
      let plan: EditPlan = incoming && Array.isArray(incoming.scenes) ? incoming : EMPTY_PLAN;

      if (plan.scenes.length === 0 && getStaticFiles().some((f) => f.name === 'edit-plan.json')) {
        try {
          const res = await fetch(staticFile('edit-plan.json'));
          if (res.ok) {
            const loaded = (await res.json()) as EditPlan;
            if (loaded && Array.isArray(loaded.scenes)) {
              plan = loaded;
            }
          }
        } catch {
          // edit-plan.json es opcional hasta que el director de edición lo genere
        }
      }

      const fps = Number(plan.fps) > 0 ? Number(plan.fps) : 30;
      const introFrames = plan.title ? INTRO : 0;
      const end =
        plan.scenes.length > 0 ? Math.max(...plan.scenes.map((s) => Number(s.start) + Number(s.dur))) : 30;

      return {
        durationInFrames: Math.max(1, introFrames + Math.ceil(end * fps) + 15),
        fps,
        props: { plan: { ...plan, fps } } as unknown as Record<string, unknown>,
      };
    }}
  />
);
