import React from 'react';
import { AbsoluteFill, Composition, Sequence, useCurrentFrame, useVideoConfig } from 'remotion';
import { TransitionSeries, linearTiming } from '@remotion/transitions';
import { DarkGridCanvas } from '../components/motion/shared';
import {
  ALL_MOTION_TRANSITIONS,
  AnimatedProgressBar,
  AscendingCounter,
  CAPTION_PRESET_DEFAULTS,
  CaptionLayer,
  CauseConsequenceMap,
  CountdownTimerGraphic,
  DecisionTreeGraphic,
  DrawnUnderline,
  EmphasisLayer,
  HandDrawnCircle,
  HorizontalTimeline,
  MarkerHighlighter,
  REINICIA_BRAND_PALETTE,
  SceneBeforeAfter,
  SceneComparison,
  SceneExplanation,
  SceneMetaphor,
  SceneQuote,
  SceneTimeline,
  SimpleBarChart,
  TwoWayComparison,
  VISUAL_PRESETS,
  buildMotionTransition,
  computeTextAnimation,
  normalizeWordTimestamps,
  resolveFontFamily,
} from './index';
import type {
  CaptionConfig,
  CaptionPosition,
  CaptionPresetId,
  ExtendedTransitionKind,
  TextAnimationKind,
  VisualPresetId,
} from './types';

export const ALL_CAPTION_PRESETS: readonly CaptionPresetId[] = [
  'clean',
  'karaoke',
  'word_pop',
  'kinetic',
  'impact',
  'color_emphasis',
  'letter_by_letter',
  'stacked',
  'character_dialogue',
  'minimal_cinematic',
  'highlight_box',
  'dynamic_phrase',
] as const;

export const ALL_TEXT_ANIMATIONS: readonly TextAnimationKind[] = [
  'pop',
  'bounce',
  'scale_in',
  'slide_in',
  'slide_up',
  'slide_down',
  'fade',
  'blur_in',
  'reveal',
  'mask_reveal',
  'typewriter',
  'letter_stagger',
  'word_stagger',
  'tracking_expansion',
  'rotation',
  'spring',
  'punch',
  'focus_reveal',
  'highlight_sweep',
  'underline_draw',
  'stroke_reveal',
] as const;

export const ALL_VISUAL_PRESETS: readonly VisualPresetId[] = [
  'REINICIA_CINEMATIC',
  'REINICIA_MINIMAL',
  'REINICIA_KINETIC',
  'REINICIA_DOCUMENTARY',
  'REINICIA_EXPLAINER',
  'REINICIA_CHARACTER',
  'REINICIA_IMPACT',
] as const;

interface CaptionCase {
  preset: CaptionPresetId;
  visualPreset: VisualPresetId;
  label: string;
  position: CaptionPosition;
  fontSize: number;
  speaker: 'EL_HOY' | 'EL_AHORA' | 'EL_MANANA';
  words: Array<{ text: string; startMs: number; endMs: number; is_keyword?: boolean }>;
  highlightedWords?: string[];
  emphasis?: boolean;
}

const CAPTION_TEST_CASES: CaptionCase[] = [
  {
    preset: 'clean',
    visualPreset: 'REINICIA_DOCUMENTARY',
    label: '01 · clean · frase larga con tildes, ñ y ¿¡',
    position: 'bottom',
    fontSize: 42,
    speaker: 'EL_HOY',
    words: [
      { text: '¿Por', startMs: 0, endMs: 180 },
      { text: 'qué', startMs: 180, endMs: 360 },
      { text: 'mañana', startMs: 360, endMs: 620, is_keyword: true },
      { text: 'volvés', startMs: 620, endMs: 880 },
      { text: 'al', startMs: 880, endMs: 1020 },
      { text: 'mismo', startMs: 1020, endMs: 1260 },
      { text: 'engaño?', startMs: 1260, endMs: 1600 },
    ],
  },
  {
    preset: 'karaoke',
    visualPreset: 'REINICIA_CINEMATIC',
    label: '02 · karaoke · sincronizado palabra a palabra',
    position: 'bottom',
    fontSize: 48,
    speaker: 'EL_AHORA',
    words: [
      { text: '¡Basta', startMs: 0, endMs: 260, is_keyword: true },
      { text: 'de', startMs: 260, endMs: 420 },
      { text: 'negociar', startMs: 420, endMs: 760 },
      { text: 'con', startMs: 760, endMs: 940 },
      { text: 'la', startMs: 940, endMs: 1080 },
      { text: 'fricción!', startMs: 1080, endMs: 1600, is_keyword: true },
    ],
  },
  {
    preset: 'word_pop',
    visualPreset: 'REINICIA_KINETIC',
    label: '03 · word_pop · posición center · tamaño 54px',
    position: 'center',
    fontSize: 54,
    speaker: 'EL_HOY',
    words: [
      { text: 'Pequeños', startMs: 0, endMs: 260 },
      { text: 'diseños', startMs: 260, endMs: 540, is_keyword: true },
      { text: 'vencen', startMs: 540, endMs: 840 },
      { text: 'excusas.', startMs: 840, endMs: 1500 },
    ],
  },
  {
    preset: 'kinetic',
    visualPreset: 'REINICIA_KINETIC',
    label: '04 · kinetic · palabra destacada + escala mixta',
    position: 'lower_third',
    fontSize: 50,
    speaker: 'EL_HOY',
    highlightedWords: ['disciplina'],
    words: [
      { text: 'No', startMs: 0, endMs: 180 },
      { text: 'es', startMs: 180, endMs: 320 },
      { text: 'suerte,', startMs: 320, endMs: 600 },
      { text: 'es', startMs: 600, endMs: 740 },
      { text: 'DISCIPLINA', startMs: 740, endMs: 1200, is_keyword: true },
      { text: 'diaria.', startMs: 1200, endMs: 1600 },
    ],
  },
  {
    preset: 'impact',
    visualPreset: 'REINICIA_IMPACT',
    label: '05 · impact · palabra larga anti-overflow (92px)',
    position: 'lower_third',
    fontSize: 92,
    speaker: 'EL_AHORA',
    emphasis: true,
    words: [{ text: 'Electroencefalografía', startMs: 0, endMs: 1600, is_keyword: true }],
  },
  {
    preset: 'color_emphasis',
    visualPreset: 'REINICIA_CINEMATIC',
    label: '06 · color_emphasis · palabras clave y signos',
    position: 'bottom',
    fontSize: 46,
    speaker: 'EL_MANANA',
    words: [
      { text: 'Tu', startMs: 0, endMs: 180 },
      { text: 'cerebro', startMs: 180, endMs: 460, is_keyword: true },
      { text: 'busca', startMs: 460, endMs: 700 },
      { text: 'dopamina:', startMs: 700, endMs: 1050, is_keyword: true },
      { text: '¡rediseñá', startMs: 1050, endMs: 1350 },
      { text: 'hoy!', startMs: 1350, endMs: 1600 },
    ],
  },
  {
    preset: 'letter_by_letter',
    visualPreset: 'REINICIA_EXPLAINER',
    label: '07 · letter_by_letter · tildes, diéresis y ñ',
    position: 'bottom',
    fontSize: 48,
    speaker: 'EL_HOY',
    words: [
      { text: 'Pingüino,', startMs: 0, endMs: 420 },
      { text: 'ñandú', startMs: 420, endMs: 820, is_keyword: true },
      { text: 'y', startMs: 820, endMs: 960 },
      { text: 'acción.', startMs: 960, endMs: 1600, is_keyword: true },
    ],
  },
  {
    preset: 'stacked',
    visualPreset: 'REINICIA_CINEMATIC',
    label: '08 · stacked · palabra clave gigante + apoyo',
    position: 'bottom',
    fontSize: 48,
    speaker: 'EL_MANANA',
    words: [
      { text: 'CORTÁ', startMs: 0, endMs: 450, is_keyword: true },
      { text: 'la', startMs: 450, endMs: 620 },
      { text: 'negociación', startMs: 620, endMs: 1080 },
      { text: 'nocturna', startMs: 1080, endMs: 1400 },
      { text: 'ahora.', startMs: 1400, endMs: 1600 },
    ],
  },
  {
    preset: 'character_dialogue',
    visualPreset: 'REINICIA_CHARACTER',
    label: '09 · character_dialogue · El Ahora vs El Hoy',
    position: 'lower_third',
    fontSize: 42,
    speaker: 'EL_AHORA',
    words: [
      { text: '“Solo', startMs: 0, endMs: 260 },
      { text: 'cinco', startMs: 260, endMs: 520 },
      { text: 'minutos', startMs: 520, endMs: 860 },
      { text: 'más', startMs: 860, endMs: 1080 },
      { text: 'de', startMs: 1080, endMs: 1220 },
      { text: 'scroll…”', startMs: 1220, endMs: 1600 },
    ],
  },
  {
    preset: 'minimal_cinematic',
    visualPreset: 'REINICIA_MINIMAL',
    label: '10 · minimal_cinematic · posición top · texto corto',
    position: 'top',
    fontSize: 34,
    speaker: 'EL_HOY',
    words: [{ text: 'Silencio.', startMs: 0, endMs: 1600 }],
  },
  {
    preset: 'highlight_box',
    visualPreset: 'REINICIA_EXPLAINER',
    label: '11 · highlight_box · caja activa alto contraste',
    position: 'bottom',
    fontSize: 46,
    speaker: 'EL_HOY',
    words: [
      { text: 'Regla', startMs: 0, endMs: 260 },
      { text: 'de', startMs: 260, endMs: 400 },
      { text: 'dos', startMs: 400, endMs: 660, is_keyword: true },
      { text: 'minutos:', startMs: 660, endMs: 1050, is_keyword: true },
      { text: 'arrancá', startMs: 1050, endMs: 1360 },
      { text: 'ya.', startMs: 1360, endMs: 1600 },
    ],
  },
  {
    preset: 'dynamic_phrase',
    visualPreset: 'REINICIA_EXPLAINER',
    label: '12 · dynamic_phrase · subrayado progresivo real',
    position: 'bottom',
    fontSize: 44,
    speaker: 'EL_HOY',
    words: [
      { text: 'Cada', startMs: 0, endMs: 240 },
      { text: 'hábito', startMs: 240, endMs: 580, is_keyword: true },
      { text: 'se', startMs: 580, endMs: 740 },
      { text: 'construye', startMs: 740, endMs: 1120 },
      { text: 'sin', startMs: 1120, endMs: 1300 },
      { text: 'ruido.', startMs: 1300, endMs: 1600 },
    ],
  },
];

const CaptionPresetSlide: React.FC<{ item: CaptionCase }> = ({ item }) => {
  const vp = VISUAL_PRESETS[item.visualPreset];
  const words = normalizeWordTimestamps(item.words, {
    speaker: item.speaker,
    highlightedWords: item.highlightedWords,
    timingSource: 'word_aligned',
  });
  const cfg: Partial<CaptionConfig> = {
    ...CAPTION_PRESET_DEFAULTS[item.preset],
    preset: item.preset,
    position: item.position,
    fontSize: item.fontSize,
    accentColor: vp.palette.primary,
    highlightedWords: item.highlightedWords,
  };
  return (
    <DarkGridCanvas accent={vp.palette.primary as '#00F5D4'} background={vp.palette.bg}>
      <div style={{ position: 'absolute', top: 32, left: 48, right: 48, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 18, color: vp.palette.primary, padding: '6px 14px', borderRadius: 999, border: `1px solid ${vp.palette.primary}66`, background: 'rgba(7,10,15,0.85)' }}>
          COBERTURA SUBTÍTULOS · {item.label}
        </div>
        <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 16, color: '#94A3B8' }}>
          PRESET VISUAL: {vp.id} · POS: {item.position} · {item.fontSize}px
        </div>
      </div>
      <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', pointerEvents: 'none', paddingBottom: 140 }}>
        <div style={{ fontFamily: resolveFontFamily(vp.displayFont), fontSize: 54, fontWeight: 800, color: 'rgba(255,255,255,0.12)', letterSpacing: '0.08em', textTransform: 'uppercase' }}>
          {item.preset} · {vp.label}
        </div>
      </div>
      <CaptionLayer words={words} config={cfg} />
      {item.emphasis ? (
        <EmphasisLayer
          cues={[
            {
              id: 'cov-emph',
              text: 'ÉNFASIS',
              subtext: 'CAPA INDEPENDIENTE ACTIVA',
              startMs: 0,
              endMs: 1600,
              color: REINICIA_BRAND_PALETTE.EL_AHORA,
              secondaryColor: REINICIA_BRAND_PALETTE.EL_HOY,
              layout: 'corner_stamp',
              animation: 'punch',
            },
          ]}
        />
      ) : null}
    </DarkGridCanvas>
  );
};

/** Slide 12: Visual matrix proving all 21 deterministic text animations render cleanly. */
const All21AnimationsBoard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <DarkGridCanvas accent="#00F5D4">
      <div style={{ padding: '36px 48px', display: 'flex', flexDirection: 'column', height: '100%', gap: 20 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ fontFamily: resolveFontFamily('space_grotesk'), fontSize: 32, fontWeight: 800, color: '#FFFFFF' }}>
            MATRIZ DE 21 ANIMACIONES DETERMINÍSTICAS DE TEXTO
          </div>
          <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 18, color: '#00F5D4' }}>
            FRAME {frame} / {fps} FPS · ESPAÑOL (ÁÉÍÓÚÑ¿¡)
          </div>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gridTemplateRows: 'repeat(3, 1fr)', gap: 14, flex: 1 }}>
          {ALL_TEXT_ANIMATIONS.map((kind, idx) => {
            const anim = computeTextAnimation(kind, frame, fps, { intensity: 1.0, seed: idx, durationFrames: 18 });
            const sample = '¡Acción Ñ!';
            const visibleText =
              kind === 'typewriter'
                ? Array.from(sample).slice(0, Math.max(1, Math.round(Array.from(sample).length * anim.revealProgress))).join('')
                : sample;
            return (
              <div
                key={kind}
                style={{
                  background: '#0D131D',
                  border: '1px solid rgba(0,245,212,0.28)',
                  borderRadius: 14,
                  padding: '14px 12px',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  overflow: 'hidden',
                }}
              >
                <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 13, color: '#94A3B8' }}>
                  {String(idx + 1).padStart(2, '0')} · {kind}
                </div>
                <div
                  style={{
                    fontFamily: resolveFontFamily('poppins'),
                    fontSize: 28,
                    fontWeight: 800,
                    color: idx % 3 === 0 ? '#00F5D4' : idx % 3 === 1 ? '#FFD400' : '#FFFFFF',
                    textAlign: 'center',
                    ...anim.style,
                  }}
                >
                  {visibleText}
                </div>
                <div style={{ height: 4, borderRadius: 4, background: 'rgba(255,255,255,0.08)', overflow: 'hidden' }}>
                  <div style={{ width: `${Math.round(Math.min(1, Math.max(0, anim.revealProgress)) * 100)}%`, height: '100%', background: '#00F5D4' }} />
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </DarkGridCanvas>
  );
};

/** Slides 13-15: All 11 infographic components rendered in 3 clean full-HD boards. */
const InfographicsBoardA: React.FC = () => (
  <DarkGridCanvas accent="#00F5D4">
    <div style={{ padding: '44px 72px', display: 'flex', flexDirection: 'column', gap: 26 }}>
      <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 18, color: '#00F5D4' }}>
        INFOGRAFÍAS (1–5 / 11): DrawnUnderline · HandDrawnCircle · MarkerHighlighter · AnimatedProgressBar · AscendingCounter
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 48, flexWrap: 'wrap' }}>
        <div>
          <div style={{ fontFamily: resolveFontFamily('space_grotesk'), fontSize: 40, fontWeight: 800, color: '#FFFFFF' }}>
            Diseño conductual
          </div>
          <DrawnUnderline width={340} color="#FFD400" delayFrames={0} />
        </div>
        <div style={{ fontFamily: resolveFontFamily('space_grotesk'), fontSize: 34, fontWeight: 800, color: '#FFFFFF' }}>
          Clave: <HandDrawnCircle color="#00F5D4" delayFrames={0}>2 minutos</HandDrawnCircle>
        </div>
        <div style={{ fontFamily: resolveFontFamily('space_grotesk'), fontSize: 30 }}>
          <MarkerHighlighter text="SIN FRICCIÓN INICIAL" color="#FFD400" delayFrames={0} />
        </div>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1.3fr 1fr', gap: 36, alignItems: 'center' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <AnimatedProgressBar label="Claridad del paso inicial" valuePct={88} color="#00F5D4" delayFrames={0} />
          <AnimatedProgressBar label="Fricción del entorno" valuePct={22} color="#FFD400" delayFrames={2} />
        </div>
        <AscendingCounter target={14} suffix=" días" label="Constancia conceptual" dataTag="ILUSTRACIÓN CONCEPTUAL" color="#00F5D4" />
      </div>
    </div>
  </DarkGridCanvas>
);

const InfographicsBoardB: React.FC = () => (
  <DarkGridCanvas accent="#FFD60A">
    <div style={{ padding: '36px 64px', display: 'flex', flexDirection: 'column', gap: 24, alignItems: 'center' }}>
      <div style={{ width: '100%', fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 18, color: '#FFD400' }}>
        INFOGRAFÍAS (6–8 / 11): TwoWayComparison · HorizontalTimeline · CauseConsequenceMap
      </div>
      <TwoWayComparison
        leftTag="IMPULSO"
        leftTitle="Negociar a las 22:00"
        leftPoints={['Scroll automático', 'Culpa al despertar']}
        rightTag="SISTEMA"
        rightTitle="Entorno diseñado"
        rightPoints={['Teléfono fuera del cuarto', 'Inicio en 2 minutos']}
      />
      <HorizontalTimeline
        steps={[
          { time: '22:00', title: 'Disparador', detail: 'Cansancio acumulado' },
          { time: '22:01', title: 'Pausa 5s', detail: 'Cortá el impulso' },
          { time: '22:02', title: 'Acción', detail: 'Cerrá pantallas' },
          { time: '07:00', title: 'Claridad', detail: 'Energía intacta' },
        ]}
      />
      <CauseConsequenceMap
        nodes={[
          { tag: 'CAUSA', title: 'Fricción alta', detail: 'Exige voluntad pura', color: '#FFD400' },
          { tag: 'MECANISMO', title: 'Escape rápido', detail: 'Dopamina barata', color: '#9D4EDD' },
          { tag: 'CONSECUENCIA', title: 'Bucle repetido', detail: 'Mismo bloqueo mañana', color: '#00F5D4' },
        ]}
      />
    </div>
  </DarkGridCanvas>
);

const InfographicsBoardC: React.FC = () => (
  <DarkGridCanvas accent="#9D4EDD">
    <div style={{ padding: '40px 72px', display: 'flex', flexDirection: 'column', gap: 24, alignItems: 'center' }}>
      <div style={{ width: '100%', fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 18, color: '#D69EFF' }}>
        INFOGRAFÍAS (9–11 / 11): SimpleBarChart · DecisionTreeGraphic · CountdownTimerGraphic
      </div>
      <SimpleBarChart
        title="COSTE COGNITIVO POR DECISIÓN"
        sourceLabel="Ilustración conceptual · Valores no clínicos"
        bars={[
          { label: 'Sin regla previa', value: 85, unit: ' pts', color: '#FFD400' },
          { label: 'Regla de 2 minutos', value: 24, unit: ' pts', color: '#00F5D4' },
        ]}
      />
      <div style={{ display: 'flex', gap: 28, width: '100%', maxWidth: 1460, alignItems: 'center' }}>
        <div style={{ flex: 1 }}>
          <DecisionTreeGraphic
            rootQuestion="¿Aparece la tentación nocturna?"
            leftBranch={{ condition: 'SI NEGOCIÁS', outcome: 'Perdés 90 min de sueño' }}
            rightBranch={{ condition: 'SI APLICÁS LA REGLA', outcome: 'Cortás el bucle en 5s' }}
          />
        </div>
        <CountdownTimerGraphic secondsTotal={120} label="Regla de arranque" accentColor="#00F5D4" />
      </div>
    </div>
  </DarkGridCanvas>
);

/** Slide 16: All 7 Visual Direction Presets side by side. */
const All7VisualPresetsBoard: React.FC = () => (
  <DarkGridCanvas accent="#00F5D4">
    <div style={{ padding: '40px 56px', display: 'flex', flexDirection: 'column', gap: 22, height: '100%' }}>
      <div style={{ fontFamily: resolveFontFamily('space_grotesk'), fontSize: 32, fontWeight: 800, color: '#FFFFFF' }}>
        COBERTURA DE LOS 7 PRESETS VISUALES DE DIRECCIÓN
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 18, flex: 1 }}>
        {ALL_VISUAL_PRESETS.map((id) => {
          const vp = VISUAL_PRESETS[id];
          return (
            <div
              key={id}
              style={{
                background: vp.palette.bg,
                border: `2px solid ${vp.palette.primary}`,
                borderRadius: 18,
                padding: '22px 24px',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
              }}
            >
              <div>
                <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 13, color: vp.palette.primary }}>
                  {vp.id}
                </div>
                <div style={{ fontFamily: resolveFontFamily(vp.displayFont), fontSize: 34, fontWeight: 800, color: vp.palette.text, marginTop: 8 }}>
                  {vp.label}
                </div>
                <div style={{ fontFamily: resolveFontFamily(vp.bodyFont), fontSize: 17, color: vp.palette.muted, marginTop: 8 }}>
                  {vp.description}
                </div>
              </div>
              <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 13, color: '#CBD5E1', borderTop: '1px solid rgba(255,255,255,0.12)', paddingTop: 10 }}>
                Caption: {vp.captionPreset} · Anim: {vp.defaultTextAnimation} · Int: {vp.motionIntensity}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  </DarkGridCanvas>
);

export const SLIDE_FRAMES = 30;
export const COVERAGE_TOTAL_FRAMES = 22 * SLIDE_FRAMES; // 660 frames

export const MotionCoverageShowcase: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: '#070A0F' }}>
      {CAPTION_TEST_CASES.map((item, idx) => (
        <Sequence key={item.preset} from={idx * SLIDE_FRAMES} durationInFrames={SLIDE_FRAMES}>
          <CaptionPresetSlide item={item} />
        </Sequence>
      ))}
      <Sequence from={12 * SLIDE_FRAMES} durationInFrames={SLIDE_FRAMES}>
        <All21AnimationsBoard />
      </Sequence>
      <Sequence from={13 * SLIDE_FRAMES} durationInFrames={SLIDE_FRAMES}>
        <InfographicsBoardA />
      </Sequence>
      <Sequence from={14 * SLIDE_FRAMES} durationInFrames={SLIDE_FRAMES}>
        <InfographicsBoardB />
      </Sequence>
      <Sequence from={15 * SLIDE_FRAMES} durationInFrames={SLIDE_FRAMES}>
        <InfographicsBoardC />
      </Sequence>
      <Sequence from={16 * SLIDE_FRAMES} durationInFrames={SLIDE_FRAMES}>
        <All7VisualPresetsBoard />
      </Sequence>
      <Sequence from={17 * SLIDE_FRAMES} durationInFrames={SLIDE_FRAMES}>
        <SceneMetaphor themeColor="#FFD60A" character="EL_AHORA" title="LA TRAMPA DEL SCROLL" props={{ spokenText: 'Cada noche prometés dormir temprano y caés otra vez.' }} />
      </Sequence>
      <Sequence from={18 * SLIDE_FRAMES} durationInFrames={SLIDE_FRAMES}>
        <SceneComparison themeColor="#00F5D4" character="EL_HOY" title="IMPULSO VS SISTEMA" />
      </Sequence>
      <Sequence from={19 * SLIDE_FRAMES} durationInFrames={SLIDE_FRAMES}>
        <SceneBeforeAfter themeColor="#00F5D4" character="EL_HOY" title="ANTES Y DESPUÉS" />
      </Sequence>
      <Sequence from={20 * SLIDE_FRAMES} durationInFrames={SLIDE_FRAMES}>
        <SceneTimeline themeColor="#9D4EDD" character="EL_MANANA" title="LÍNEA DE CAMBIO" />
      </Sequence>
      <Sequence from={21 * SLIDE_FRAMES} durationInFrames={SLIDE_FRAMES}>
        <SceneQuote themeColor="#00F5D4" character="EL_HOY" title="No necesitás motivación: necesitás menos fricción." />
      </Sequence>
    </AbsoluteFill>
  );
};

/** Separate composition chaining all 16 transitions via TransitionSeries for real render validation. */
const TRANS_SEG_FRAMES = 24;
const TRANS_DUR_FRAMES = 10;

export const TransitionCoverageShowcase: React.FC = () => {
  const colors = ['#00F5D4', '#FFD60A', '#9D4EDD', '#38BDF8'];
  return (
    <AbsoluteFill style={{ backgroundColor: '#070A0F' }}>
      <TransitionSeries>
        {ALL_MOTION_TRANSITIONS.map((kind, idx) => {
          const pres = buildMotionTransition(kind as ExtendedTransitionKind);
          const col = colors[idx % colors.length];
          return (
            <React.Fragment key={kind}>
              <TransitionSeries.Sequence durationInFrames={TRANS_SEG_FRAMES}>
                <DarkGridCanvas accent={col as '#00F5D4'}>
                  <div style={{ position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 14 }}>
                    <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 22, color: col }}>
                      TRANSICIÓN {String(idx + 1).padStart(2, '0')} / {ALL_MOTION_TRANSITIONS.length}
                    </div>
                    <div style={{ fontFamily: resolveFontFamily('anton'), fontSize: 112, color: '#FFFFFF', letterSpacing: '0.04em' }}>
                      {kind.toUpperCase()}
                    </div>
                  </div>
                </DarkGridCanvas>
              </TransitionSeries.Sequence>
              {pres ? (
                <TransitionSeries.Transition
                  // eslint-disable-next-line @typescript-eslint/no-explicit-any
                  presentation={pres as any}
                  timing={linearTiming({ durationInFrames: TRANS_DUR_FRAMES })}
                />
              ) : null}
            </React.Fragment>
          );
        })}
        <TransitionSeries.Sequence durationInFrames={TRANS_SEG_FRAMES}>
          <SceneExplanation themeColor="#00F5D4" character="EL_HOY" title="16 TRANSICIONES VERIFICADAS" />
        </TransitionSeries.Sequence>
      </TransitionSeries>
    </AbsoluteFill>
  );
};

export const ReiniciaMotionCoverageCompositions: React.FC = () => (
  <>
    <Composition
      id="ReiniciaMotionCoverage"
      component={MotionCoverageShowcase}
      width={1920}
      height={1080}
      fps={30}
      durationInFrames={COVERAGE_TOTAL_FRAMES}
    />
    <Composition
      id="ReiniciaTransitionCoverage"
      component={TransitionCoverageShowcase}
      width={1920}
      height={1080}
      fps={30}
      durationInFrames={ALL_MOTION_TRANSITIONS.length * (TRANS_SEG_FRAMES - TRANS_DUR_FRAMES) + TRANS_SEG_FRAMES}
    />
  </>
);
