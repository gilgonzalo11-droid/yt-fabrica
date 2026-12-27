import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Composition,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { useAudioData } from '@remotion/media-utils';
import { TransitionSeries, linearTiming } from '@remotion/transitions';
import { SFXTrigger, dbToLinear } from '../components/SFXTrigger';
import { VoiceAudioDataContext } from '../components/motion/shared';
import { CaptionLayer, EmphasisLayer } from './KineticCaptionSystem';
import { normalizeWordTimestamps, type RawWordLike } from './captionEngine';
import { REINICIA_BRAND_PALETTE } from './presets';
import {
  SceneCharacterDialogue,
  SceneImpact,
  SceneInfographic,
  SceneKineticTitle,
  SceneNarrative,
  SceneResolution,
} from './SceneTemplates';
import { buildMotionTransition } from './Transitions';
import type { CaptionPresetId, EmphasisCue, ExtendedTransitionKind } from './types';

export interface MotionDesignDemoProps {
  voiceSrc?: string;
  words?: RawWordLike[];
  captionScale?: number;
}

const DEFAULT_DEMO_WORDS: RawWordLike[] = [
  { text: 'Son', start_sec: 0.08, end_sec: 0.35 },
  { text: 'las', start_sec: 0.35, end_sec: 0.6 },
  { text: 'diez', start_sec: 0.6, end_sec: 0.95 },
  { text: 'de', start_sec: 0.95, end_sec: 1.15 },
  { text: 'la', start_sec: 1.15, end_sec: 1.35 },
  { text: 'noche', start_sec: 1.35, end_sec: 1.85 },
  { text: 'y', start_sec: 1.85, end_sec: 2.05 },
  { text: 'volvés', start_sec: 2.05, end_sec: 2.45 },
  { text: 'a', start_sec: 2.45, end_sec: 2.6 },
  { text: 'postergar.', start_sec: 2.6, end_sec: 3.1, is_keyword: true },
  { text: 'No', start_sec: 3.2, end_sec: 3.48 },
  { text: 'es', start_sec: 3.48, end_sec: 3.72 },
  { text: 'falta', start_sec: 3.72, end_sec: 4.12 },
  { text: 'de', start_sec: 4.12, end_sec: 4.32 },
  { text: 'voluntad,', start_sec: 4.32, end_sec: 4.95, is_keyword: true },
  { text: 'es', start_sec: 4.95, end_sec: 5.2 },
  { text: 'fricción', start_sec: 5.2, end_sec: 5.75, is_keyword: true },
  { text: 'pura.', start_sec: 5.75, end_sec: 6.15 },
  { text: 'CORTÁ', start_sec: 6.3, end_sec: 6.95, is_keyword: true },
  { text: 'EL', start_sec: 6.95, end_sec: 7.25 },
  { text: 'BUCLE', start_sec: 7.25, end_sec: 7.95, is_keyword: true },
  { text: 'ANTES', start_sec: 7.95, end_sec: 8.45 },
  { text: 'DE', start_sec: 8.45, end_sec: 8.65 },
  { text: 'NEGOCIAR.', start_sec: 8.65, end_sec: 9.2, is_keyword: true },
  { text: 'Cada', start_sec: 9.3, end_sec: 9.65 },
  { text: 'letra', start_sec: 9.65, end_sec: 10.08 },
  { text: 'construye', start_sec: 10.08, end_sec: 10.72, is_keyword: true },
  { text: 'tu', start_sec: 10.72, end_sec: 10.95 },
  { text: 'disciplina', start_sec: 10.95, end_sec: 11.65, is_keyword: true },
  { text: 'diaria.', start_sec: 11.65, end_sec: 12.1 },
  { text: 'Dos', start_sec: 12.25, end_sec: 12.6, is_keyword: true },
  { text: 'minutos', start_sec: 12.6, end_sec: 13.15, is_keyword: true },
  { text: 'reducen', start_sec: 13.15, end_sec: 13.68 },
  { text: 'la', start_sec: 13.68, end_sec: 13.88 },
  { text: 'resistencia', start_sec: 13.88, end_sec: 14.6, is_keyword: true },
  { text: 'inicial.', start_sec: 14.6, end_sec: 15.1 },
  { text: 'Elegí', start_sec: 15.25, end_sec: 15.65 },
  { text: 'una', start_sec: 15.65, end_sec: 15.92 },
  { text: 'acción', start_sec: 15.92, end_sec: 16.45, is_keyword: true },
  { text: 'hoy', start_sec: 16.45, end_sec: 16.9, is_keyword: true },
  { text: 'y', start_sec: 16.9, end_sec: 17.1 },
  { text: 'REINICIA.', start_sec: 17.1, end_sec: 17.9, is_keyword: true },
];

const DEMO_EMPHASIS: EmphasisCue[] = [
  {
    id: 'emp-1',
    text: 'FRICCIÓN',
    subtext: 'NO ES FLOJERA · ES DISEÑO',
    startMs: 6200,
    endMs: 8800,
    color: REINICIA_BRAND_PALETTE.EL_AHORA,
    secondaryColor: REINICIA_BRAND_PALETTE.EL_HOY,
    highlightLetterIndex: 0,
    animation: 'punch',
    layout: 'corner_stamp',
  },
];

const DemoVoiceProvider: React.FC<{ src?: string; children: React.ReactNode }> = ({ src, children }) => {
  if (!src) {
    return <VoiceAudioDataContext.Provider value={null}>{children}</VoiceAudioDataContext.Provider>;
  }
  return <DemoVoiceLoader src={staticFile(src)}>{children}</DemoVoiceLoader>;
};

const DemoVoiceLoader: React.FC<{ src: string; children: React.ReactNode }> = ({ src, children }) => {
  const data = useAudioData(src);
  return <VoiceAudioDataContext.Provider value={data}>{children}</VoiceAudioDataContext.Provider>;
};

const DEMO_PRESET_SCHEDULE: Array<{ startSec: number; endSec: number; preset: CaptionPresetId; label: string; accent: string }> = [
  { startSec: 0, endSec: 3.15, preset: 'clean', label: '01 · PRESET CLEAN', accent: REINICIA_BRAND_PALETTE.EL_HOY },
  { startSec: 3.15, endSec: 6.2, preset: 'karaoke', label: '02 · PRESET KARAOKE', accent: REINICIA_BRAND_PALETTE.EL_AHORA },
  { startSec: 6.2, endSec: 9.25, preset: 'impact', label: '03 · PRESET IMPACT', accent: REINICIA_BRAND_PALETTE.EL_AHORA },
  { startSec: 9.25, endSec: 12.2, preset: 'letter_by_letter', label: '04 · LETTER BY LETTER', accent: REINICIA_BRAND_PALETTE.EL_HOY },
  { startSec: 12.2, endSec: 15.2, preset: 'stacked', label: '05 · STACKED + INFOGRAFÍA', accent: REINICIA_BRAND_PALETTE.EL_MANANA },
  { startSec: 15.2, endSec: 18.2, preset: 'highlight_box', label: '06 · HIGHLIGHT BOX + RESOLUCIÓN', accent: REINICIA_BRAND_PALETTE.EL_HOY },
];

export const MotionDesignDemo: React.FC<MotionDesignDemoProps> = ({
  voiceSrc,
  words,
  captionScale = 1,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowSec = frame / Math.max(1, fps);

  const normalizedWords = React.useMemo(
    () => normalizeWordTimestamps(words && words.length > 0 ? words : DEFAULT_DEMO_WORDS, { speaker: 'EL_HOY' }),
    [words]
  );

  const activeSchedule =
    DEMO_PRESET_SCHEDULE.find((s) => nowSec >= s.startSec && nowSec < s.endSec) ||
    DEMO_PRESET_SCHEDULE[DEMO_PRESET_SCHEDULE.length - 1];

  const TRANS_F = 10;
  const scenes: Array<{
    id: string;
    dur: number;
    outTrans: ExtendedTransitionKind;
    node: React.ReactNode;
  }> = [
    {
      id: 'demo-1',
      dur: 90 + TRANS_F,
      outTrans: 'light_leak',
      node: (
        <SceneNarrative
          character="EL_AHORA"
          themeColor="#FFD60A"
          title="EL BLOQUEO DE LAS DIEZ"
          props={{
            badge: '01 · CLEAN CAPTIONS + CAMERA PUSH',
            spokenText: 'Subtítulos limpios sincronizados con precisión de milisegundos sobre el audio real.',
          }}
        />
      ),
    },
    {
      id: 'demo-2',
      dur: 90 + TRANS_F,
      outTrans: 'whip_pan',
      node: (
        <SceneCharacterDialogue
          character="EL_AHORA"
          themeColor="#FFD60A"
          props={{
            spokenText: 'No es falta de voluntad: es fricción acumulada cada vez que negociás con vos mismo.',
          }}
        />
      ),
    },
    {
      id: 'demo-3',
      dur: 90 + TRANS_F,
      outTrans: 'zoom_blur',
      node: (
        <SceneImpact
          character="EL_HOY"
          themeColor="#00F5D4"
          title="CORTÁ EL BUCLE"
          props={{ eyebrow: '03 · IMPACT WORD + SHAKE + SFX HIT', impactWord: 'CORTÁ EL BUCLE' }}
        />
      ),
    },
    {
      id: 'demo-4',
      dur: 90 + TRANS_F,
      outTrans: 'mask_reveal',
      node: (
        <SceneKineticTitle
          character="EL_HOY"
          themeColor="#00F5D4"
          title="DISCIPLINA"
          props={{
            eyebrow: '04 · LETTER BY LETTER',
            leftSmall: 'NO ES SUERTE',
            centerWord: 'DISCIPLINA',
            rightSmall: 'ES SISTEMA',
            subtitle: 'Tipografía mixta grande y pequeña con revelados direccionales.',
          }}
        />
      ),
    },
    {
      id: 'demo-5',
      dur: 90 + TRANS_F,
      outTrans: 'dissolve',
      node: (
        <SceneInfographic
          character="EL_MANANA"
          themeColor="#9D4EDD"
          title="REDUCCIÓN DE FRICCIÓN INICIAL"
          props={{
            highlightTag: '05 · INFOGRAFÍA CONCEPTUAL',
            sourceLabel: 'Ilustración conceptual · Valores no clínicos',
            metric1: 2,
            metric2: 1,
            metric3: 3,
          }}
        />
      ),
    },
    {
      id: 'demo-6',
      dur: 90,
      outTrans: 'none',
      node: (
        <SceneResolution
          character="EL_HOY"
          themeColor="#00F5D4"
          title="REINICIA"
          props={{ heroWord: 'REINICIA' }}
        />
      ),
    },
  ];

  // Smooth Act 1 -> Act 3 music crossfade with speech ducking (-18 dB under voice)
  const act1Vol = (f: number) =>
    dbToLinear(-18.5, 0.118) * interpolate(f, [240, 300], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const act3Vol = (f: number) =>
    dbToLinear(-18.0, 0.125) * interpolate(f, [240, 300], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <DemoVoiceProvider src={voiceSrc}>
      <AbsoluteFill style={{ backgroundColor: '#070A0F' }}>
        <TransitionSeries>
          {scenes.map((sc) => {
            const pres = sc.outTrans !== 'none' ? buildMotionTransition(sc.outTrans) : null;
            return (
              <React.Fragment key={sc.id}>
                <TransitionSeries.Sequence durationInFrames={sc.dur}>{sc.node}</TransitionSeries.Sequence>
                {pres ? (
                  <TransitionSeries.Transition
                    // eslint-disable-next-line @typescript-eslint/no-explicit-any
                    presentation={pres as any}
                    timing={linearTiming({ durationInFrames: TRANS_F })}
                  />
                ) : null}
              </React.Fragment>
            );
          })}
        </TransitionSeries>

        {/* Subtle Top-Left Demo Preset Indicator */}
        <div
          style={{
            position: 'absolute',
            top: 28,
            left: 38,
            padding: '6px 14px',
            borderRadius: 999,
            background: 'rgba(7, 10, 15, 0.78)',
            border: `1px solid ${activeSchedule.accent}77`,
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: 15,
            fontWeight: 700,
            color: activeSchedule.accent,
            letterSpacing: '0.1em',
            zIndex: 2600,
          }}
        >
          MOTION SYSTEM · {activeSchedule.label}
        </div>

        {/* Dual Layer Subtitles: EmphasisLayer + CaptionLayer synced to real word timestamps */}
        <EmphasisLayer cues={DEMO_EMPHASIS} enabled />
        <CaptionLayer
          words={normalizedWords}
          config={{
            preset: activeSchedule.preset,
            accentColor: activeSchedule.accent,
            scale: captionScale,
            offsetY: 82,
          }}
        />

        {/* Real Voice Audio + Reused Music Acts + Synchronized SFX */}
        {voiceSrc ? <Audio src={staticFile(voiceSrc)} /> : null}
        <Audio src={staticFile('music_acts/act1_tension.mp3')} loop volume={act1Vol} />
        <Audio src={staticFile('music_acts/act3_resolution.mp3')} loop volume={act3Vol} />
        <SFXTrigger atFrame={88} sound="sfx/whoosh.wav" volume={-14} />
        <SFXTrigger atFrame={178} sound="sfx/hit.wav" volume={-12} />
        <SFXTrigger atFrame={268} sound="sfx/pop_reveal.wav" volume={-14} />
        <SFXTrigger atFrame={358} sound="sfx/sub_drop.wav" volume={-14} />
      </AbsoluteFill>
    </DemoVoiceProvider>
  );
};

export const ReiniciaMotionDesignDemoComposition: React.FC = () => (
  <Composition
    id="ReiniciaMotionDesignDemo"
    component={MotionDesignDemo as unknown as React.FC<Record<string, unknown>>}
    width={1920}
    height={1080}
    fps={30}
    durationInFrames={540}
    defaultProps={{ words: DEFAULT_DEMO_WORDS } as unknown as Record<string, unknown>}
  />
);
