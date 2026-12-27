import {assertSemanticFidelity} from './semantic-fidelity';
import React from 'react';
import { AbsoluteFill, Img, Loop, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { resolveFontFamily } from './motion-system/presets';
import { MOTION_COMPONENTS } from './components/motion';
import {
  CHARACTER_META,
  SceneArtContext,
  DARK_BG,
  DarkGridCanvas,
  FONT_DISPLAY,
  FONT_MONO,
  FONT_SERIF,
  FONT_UI,
  MaskReveal,
  asNodes,
  clampStr,
  fitFontSize,
  resolveVisualStyleSpec,
  snappySpring,
  useSceneLifecycle,
  useThemeSpec,
} from './components/motion/shared';
import { VoiceReactiveWave, useVoiceEnergy } from './components/VoiceReactiveWave';
import { TrioRpgStatsHUD } from './components/TrioRpgStatsHUD';
import { DuotoneBrollLayer } from './components/DuotoneBrollLayer';
import { ImpactFlashOverlay, getCameraShakeStyle } from './components/ImpactFxOverlay';
import { LumaMatteTransition } from './components/LumaMatteTransition';
import {
  MatchCutOverlay,
  MovingSpotlightOverlay,
  RgbGlitchOverlay,
  TrioPeekAvatar,
} from './components/CinematicCodeFx';
import type { CallbackFlashbackSpec, CharacterId, SceneSegment, ThemeColor, WordTimestamp } from './types/master';

const isVideoMedia = (src?: string): boolean => Boolean(src && /\.(?:mp4|webm|mov|m4v)(?:\?|$)/i.test(src));

const resolveMediaSrc = (src?: string): string => {
  if (!src) return '';
  if (/^https?:\/\//i.test(src) || src.startsWith('/') || src.startsWith('data:')) return src;
  return staticFile(src);
};

const hashSceneSeed = (id?: string): number => {
  const s = String(id || 'sc_001');
  let h = 0;
  for (let i = 0; i < s.length; i++) {
    h = (h * 31 + s.charCodeAt(i)) >>> 0;
  }
  return h;
};

const KenBurns3DPanel: React.FC<{
  src?: string;
  accent: ThemeColor;
  flashback?: boolean;
  shotType?: string;
  cameraMotion?: string;
  visualIntensity?: string;
  sceneId?: string;
  isOpening?: boolean;
  wordTimestamps?: WordTimestamp[];
  segmentStartSec?: number;
  speedRamp?: 'fast_to_slow';
}> = ({
  src,
  accent,
  flashback,
  shotType,
  cameraMotion,
  visualIntensity,
  sceneId,
  isOpening,
  wordTimestamps,
  segmentStartSec = 0,
  speedRamp,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const rawProgress = Math.min(1, frame / Math.max(1, durationInFrames - 1));
  const progress = 0.5 - 0.5 * Math.cos(Math.PI * rawProgress);
  const camNorm = String(cameraMotion || '').trim().toLowerCase();
  const isCalmStatic = camNorm === 'static' || String(visualIntensity || '').toLowerCase() === 'static';

  // Automatic Audio-Punctuation Micro-Zooms: disabled on explicit static/calm scenes to honor visual restraint
  const punctZoom = React.useMemo(() => {
    if (isCalmStatic) return [];
    const words = Array.isArray(wordTimestamps) ? wordTimestamps : [];
    const cues: number[] = [];
    for (let k = 0; k < words.length; k++) {
      const w = words[k];
      const txt = String(w?.text || '').trim();
      const prevEnd = k > 0 ? Number(words[k - 1]?.end_sec || 0) : Number(w?.start_sec || 0);
      const isPause = k > 0 && Number(w?.start_sec || 0) - prevEnd >= 0.45;
      const isQuestion = txt.includes('?');
      const isCaps = txt.length >= 4 && txt === txt.toUpperCase() && /[A-ZÁÉÍÓÚÑ]/.test(txt);
      if (isPause || isQuestion || isCaps) {
        const cueF = Math.round((Number(w.start_sec || 0) - segmentStartSec) * fps);
        if (cueF >= 6 && cueF < durationInFrames - 8 && (cues.length === 0 || cueF - cues[cues.length - 1] >= 28)) {
          cues.push(cueF);
        }
      }
    }
    return cues;
  }, [isCalmStatic, wordTimestamps, segmentStartSec, fps, durationInFrames]);

  let microZoomBoost = 0;
  let microPanNudge = 0;
  for (let cIdx = 0; cIdx < punctZoom.length; cIdx++) {
    const dt = frame - punctZoom[cIdx];
    if (dt >= 0) {
      const bump = spring({ frame: dt, fps, config: { damping: 14, stiffness: 220, mass: 0.65 } });
      const settle = interpolate(dt, [16, 42], [1, 0.35], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
      microZoomBoost = Math.max(microZoomBoost, 0.068 * bump * settle);
      microPanNudge = (cIdx % 2 === 0 ? -0.65 : 0.65) * bump * settle;
    }
  }

  let s0 = 1.04;
  let s1 = 1.13;
  let x0 = -1.4;
  let x1 = 1.5;
  let y0 = 0.5;
  let y1 = -0.5;
  let driftX = Math.sin(frame / 32) * 0.16;
  let driftY = Math.cos(frame / 38) * 0.14;
  let pulseBoost = 0;

  if (camNorm === 'static' || isCalmStatic) {
    s0 = 1.0; s1 = 1.0; x0 = 0; x1 = 0; y0 = 0; y1 = 0;
    driftX = 0; driftY = 0;
  } else if (camNorm === 'push_in') {
    s0 = 1.02; s1 = 1.12; x0 = 0; x1 = 0; y0 = 0.35; y1 = -0.35;
    driftX = Math.sin(frame / 44) * 0.08; driftY = 0;
  } else if (camNorm === 'pull_out') {
    s0 = 1.13; s1 = 1.02; x0 = 0; x1 = 0; y0 = -0.35; y1 = 0.35;
    driftX = Math.sin(frame / 44) * 0.08; driftY = 0;
  } else if (camNorm === 'pan_left') {
    s0 = 1.08; s1 = 1.08; x0 = 2.2; x1 = -2.2; y0 = 0; y1 = 0;
    driftX = 0; driftY = Math.cos(frame / 46) * 0.08;
  } else if (camNorm === 'pan_right') {
    s0 = 1.08; s1 = 1.08; x0 = -2.2; x1 = 2.2; y0 = 0; y1 = 0;
    driftX = 0; driftY = Math.cos(frame / 46) * 0.08;
  } else if (camNorm === 'zoom_pulse') {
    s0 = 1.02; s1 = 1.07; x0 = 0; x1 = 0; y0 = 0.2; y1 = -0.2;
    const pulseSpring = spring({ frame, fps, config: { damping: 12, stiffness: 200, mass: 0.7 } });
    const pulseDecay = interpolate(frame, [10, 36], [1, 0.25], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
    pulseBoost = 0.085 * pulseSpring * pulseDecay;
    driftX = 0; driftY = 0;
  } else if (camNorm === 'handheld_subtle') {
    s0 = 1.05; s1 = 1.07; x0 = -0.35; x1 = 0.35; y0 = 0.2; y1 = -0.2;
    driftX = Math.sin(frame / 22) * 0.45 + Math.cos(frame / 37) * 0.2;
    driftY = Math.cos(frame / 26) * 0.35;
  } else {
    // Classic backwards-compatible fallback when camera_motion is omitted
    const seed = hashSceneSeed(sceneId);
    const lowShot = String(shotType || '').toLowerCase();
    const modeIdx = lowShot.includes('over-the-shoulder')
      ? 3
      : lowShot.includes('close-up')
        ? 2
        : lowShot.includes('wide')
          ? 0
          : seed % 6;

    if (modeIdx === 1) {
      s0 = 1.13; s1 = 1.04; x0 = 1.5; x1 = -1.4; y0 = -0.5; y1 = 0.6;
    } else if (modeIdx === 2) {
      s0 = 1.03; s1 = 1.12; x0 = 0.0; x1 = -0.9; y0 = 0.8; y1 = -0.8;
    } else if (modeIdx === 3) {
      s0 = 1.09; s1 = 1.12; x0 = -2.1; x1 = 2.1; y0 = 0.2; y1 = -0.4;
    } else if (modeIdx === 4) {
      s0 = 1.12; s1 = 1.08; x0 = 2.1; x1 = -2.1; y0 = -0.4; y1 = 0.4;
    } else if (modeIdx === 5) {
      s0 = 1.04; s1 = 1.12; x0 = -1.2; x1 = 1.2; y0 = 1.0; y1 = -0.9;
    }
  }

  const kbScale = interpolate(progress, [0, 1], [s0, s1]) + microZoomBoost + pulseBoost;
  const panX = interpolate(progress, [0, 1], [x0, x1]) + driftX + microPanNudge;
  const panY = interpolate(progress, [0, 1], [y0, y1]) + driftY;
  const entryOpacity = isOpening
    ? 1
    : interpolate(frame, [0, 5], [0.85, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  const mediaNode = (style: React.CSSProperties) => {
    if (!isVideoMedia(src)) {
      return <Img src={resolveMediaSrc(src)} style={style} />;
    }
    if (speedRamp === 'fast_to_slow' && durationInFrames > 40) {
      const splitF = Math.round(durationInFrames * 0.45);
      return (
        <>
          <Sequence from={0} durationInFrames={splitF}>
            <OffthreadVideo src={resolveMediaSrc(src)} muted playbackRate={2.5} style={style} />
          </Sequence>
          <Sequence from={splitF} durationInFrames={Math.max(1, durationInFrames - splitF)}>
            <OffthreadVideo src={resolveMediaSrc(src)} muted startFrom={Math.round(splitF * 2.5)} playbackRate={0.5} style={style} />
          </Sequence>
        </>
      );
    }
    return (
      <Loop durationInFrames={Math.max(30, durationInFrames)}>
        <OffthreadVideo src={resolveMediaSrc(src)} muted style={style} />
      </Loop>
    );
  };

  if (!src) {
    return (
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 45%, ${accent}22 0%, ${DARK_BG} 78%)`,
        }}
      />
    );
  }

  if (flashback) {
    return (
      <AbsoluteFill style={{ backgroundColor: DARK_BG, opacity: entryOpacity }}>
        <AbsoluteFill style={{ opacity: 0.22, transform: 'scale(1.12)' }}>
          <Img src={resolveMediaSrc(src)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
        </AbsoluteFill>
        <AbsoluteFill style={{ background: 'radial-gradient(circle at center, rgba(7,10,15,0.45) 0%, rgba(7,10,15,0.92) 85%)' }} />
        <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', paddingBottom: 140 }}>
          <div
            style={{
              width: 900,
              padding: '16px 16px 52px',
              background: '#E2E8F0',
              borderRadius: 6,
              transform: 'rotate(-2.2deg)',
              boxShadow: '0 28px 70px rgba(0,0,0,0.75)',
            }}
          >
            <div style={{ width: '100%', height: 500, overflow: 'hidden' }}>
              <Img
                src={resolveMediaSrc(src)}
                style={{ width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${kbScale}) translate(${panX.toFixed(2)}%, ${panY.toFixed(2)}%)` }}
              />
            </div>
          </div>
        </AbsoluteFill>
      </AbsoluteFill>
    );
  }

  return (
    <AbsoluteFill style={{ backgroundColor: DARK_BG, overflow: 'hidden', opacity: entryOpacity }}>
      {mediaNode({
        width: '100%',
        height: '100%',
        objectFit: 'cover',
        transform: `scale(${kbScale.toFixed(4)}) translate(${panX.toFixed(2)}%, ${panY.toFixed(2)}%)`,
      })}
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse at center, transparent 58%, rgba(7, 10, 15, 0.55) 100%)`,
          pointerEvents: 'none',
        }}
      />
    </AbsoluteFill>
  );
};

/**
 * 1.6-Second Fast-Rewind Visual Callback Mini-Screen ("Flashback de conexión narrativa"):
 * Pops a sleek VCR rewind mini-card in the top-right referencing an earlier key concept/timestamp
 * so minutes 9-12 feel tightly woven to minutes 1-3 like an authored documentary essay.
 */
const RewindCallbackPip: React.FC<{ cb: CallbackFlashbackSpec; accent: ThemeColor }> = ({ cb, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const showFrames = Math.round(fps * 1.75);
  if (frame > showFrames) return null;

  const enterP = snappySpring(frame, fps, 2);
  const exitOp = interpolate(frame, [showFrames - 10, showFrames], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const rewindGlitchX = frame < 8 ? Math.sin(frame * 5.2) * 5 : 0;

  return (
    <div
      style={{
        position: 'absolute',
        top: 94,
        right: 52,
        width: 400,
        borderRadius: 18,
        overflow: 'hidden',
        background: 'rgba(8, 12, 20, 0.94)',
        border: `2px solid ${accent}`,
        boxShadow: `0 22px 54px rgba(0,0,0,0.78), 0 0 26px ${accent}33`,
        zIndex: 1960,
        pointerEvents: 'none',
        opacity: enterP * exitOp,
        transform: `translateX(${((1 - enterP) * 90 + rewindGlitchX).toFixed(1)}px)`,
      }}
    >
      {/* Top VCR rewind header strip */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: '7px 14px',
          background: `${accent}24`,
          borderBottom: `1px solid ${accent}55`,
          fontFamily: FONT_MONO,
          fontSize: 12,
          fontWeight: 800,
          letterSpacing: '0.14em',
          color: accent,
        }}
      >
        <span>⏪ RECORDÁ · {cb.timestampLabel}</span>
        <span>{clampStr(cb.chapterLabel, 'ANTES', 14)}</span>
      </div>
      <div style={{ position: 'relative', padding: '14px 16px', display: 'flex', alignItems: 'center', gap: 14 }}>
        {cb.imageSrc ? (
          <div style={{ width: 92, height: 64, borderRadius: 10, overflow: 'hidden', flexShrink: 0, border: '1px solid rgba(255,255,255,0.18)' }}>
            <Img src={resolveMediaSrc(cb.imageSrc)} style={{ width: '100%', height: '100%', objectFit: 'cover', filter: 'contrast(1.1) saturate(0.85)' }} />
          </div>
        ) : null}
        <div style={{ fontSize: fitFontSize(cb.title, 18, cb.imageSrc ? 260 : 360, 3, 12), overflowWrap: 'anywhere', fontWeight: 800, color: '#FFFFFF', lineHeight: 1.25 }}>
          {clampStr(cb.title, 'CONEXIÓN CON EL INICIO', 44)}
        </div>
        {/* Subtle fast-rewind scanline pass */}
        <AbsoluteFill
          style={{
            backgroundImage: 'repeating-linear-gradient(to bottom, rgba(255,255,255,0.06) 0px, rgba(255,255,255,0.06) 1px, transparent 1px, transparent 4px)',
            pointerEvents: 'none',
          }}
        />
      </div>
    </div>
  );
};

/**
 * Dynamic 21:9 Cinema Letterbox Bars animated with spring() for stories & metaphors.
 */
const CinemaLetterboxBars: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const barSpring = spring({
    frame,
    fps,
    config: { damping: 18, stiffness: 85, mass: 1.0 },
  });
  const barH = Math.round(barSpring * 116);
  return (
    <>
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: barH,
          backgroundColor: '#020305',
          zIndex: 1700,
          pointerEvents: 'none',
          boxShadow: '0 8px 24px rgba(0,0,0,0.65)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          bottom: 0,
          left: 0,
          right: 0,
          height: barH,
          backgroundColor: '#020305',
          zIndex: 1700,
          pointerEvents: 'none',
          boxShadow: '0 -8px 24px rgba(0,0,0,0.65)',
        }}
      />
    </>
  );
};

/**
 * Floating Reaction Picture-in-Picture (PiP) Bubble with voice-reactive glow halo.
 * Positioned safely at bottom-right above subtitles so it never collides with HUD or cards.
 */
const ReactionPipBubble: React.FC<{
  src: string;
  charId: CharacterId;
  segmentStartSec: number;
  square?: boolean;
}> = ({ src, charId, segmentStartSec, square = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = snappySpring(frame, fps, 6);
  const meta = CHARACTER_META[charId] ?? CHARACTER_META.EL_HOY;
  const energy = useVoiceEnergy(Math.round(segmentStartSec * fps) + frame);
  const bobY = Math.sin(frame / 20) * 4;
  const haloPx = Math.round(14 + energy * 24);

  return (
    <div
      style={{
        position: 'absolute',
        right: 46,
        bottom: 222,
        zIndex: 1950,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: 8,
        opacity: pop,
        transform: `translateY(${((1 - pop) * 32 + bobY).toFixed(1)}px) scale(${(0.84 + 0.16 * pop).toFixed(3)})`,
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          width: 196,
          height: 196,
          borderRadius: square ? 28 : 999,
          overflow: 'hidden',
          border: `3.5px solid ${meta.color}`,
          boxShadow: `0 18px 42px rgba(0,0,0,0.75), 0 0 ${haloPx}px ${meta.color}88`,
          backgroundColor: '#0B0F19',
        }}
      >
        <Img
          src={resolveMediaSrc(src)}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            objectPosition: 'center 22%',
            transform: `scale(${(1.06 + energy * 0.04).toFixed(3)})`,
          }}
        />
      </div>
      <span
        style={{
          fontFamily: FONT_MONO,
          fontSize: 12,
          fontWeight: 700,
          letterSpacing: '0.14em',
          color: meta.color,
          padding: '4px 12px',
          borderRadius: 999,
          backgroundColor: 'rgba(7, 10, 15, 0.86)',
          border: `1px solid ${meta.color}66`,
          textTransform: 'uppercase',
        }}
      >
        {meta.name}
      </span>
    </div>
  );
};

/**
 * Editorial Split 60/40 Layout:
 * Left (~42%): clean themed editorial quote / ticking checklist + live voice wave.
 * Right (~58%): rounded elevated 3D character frame with soft shadow and subtle Ken Burns.
 */
const EditorialSplit6040: React.FC<{ segment: SceneSegment; isOpening: boolean }> = ({ segment, isOpening }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();
  const themeColor = segment.theme_color || '#00F5D4';
  const props = segment.component_props || {};
  const nodes = asNodes(props, [
    { step: 1, label: 'Observá el patrón real', sublabel: 'El cambio empieza cuando entendés qué dispara tu hábito.' },
    { step: 2, label: 'Bajá la fricción hoy', sublabel: 'Hacé fácil lo correcto en lugar de pelear con tu mente.' },
  ]).slice(0, 3);
  const headline = clampStr(segment.title || props.title, '', 34);
  const headP = snappySpring(frame, fps, 3);
  const frameP = snappySpring(frame, fps, 6);
  const pauseDelay = Math.min(12, Math.round(Number(segment.visual_pause_frames || 0) * 0.5));
  const absFrame = Math.round((segment.start_sec || 0) * fps) + frame;
  const titleFont = fitFontSize(headline, 54, 620, 2, 32);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: '88px 72px 210px',
          display: 'grid',
          gridTemplateColumns: '0.43fr 0.57fr',
          gap: 48,
          alignItems: 'center',
        }}
      >
        {/* Left 42%: Clean Editorial Text & Live Ticking Checklist */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 22 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', opacity: headP }}>
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 14,
                fontWeight: 700,
                letterSpacing: '0.16em',
                color: themeColor,
                textTransform: 'uppercase',
              }}
            >
              {clampStr(segment.chapter_label, '', 26)}
            </span>
            <VoiceReactiveWave color={themeColor} bars={12} height={24} absoluteFrame={absFrame} />
          </div>

          <MaskReveal delay={3}>
            <div
              style={{
                fontFamily: theme.id === 'stoic' ? FONT_SERIF : theme.displayFont,
                fontStyle: theme.id === 'stoic' ? 'italic' : 'normal',
                fontSize: titleFont,
                fontWeight: 700,
                lineHeight: 1.08,
                color: '#FFFFFF',
              }}
            >
              {headline}
            </div>
          </MaskReveal>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 16, marginTop: 4 }}>
            {nodes.map((n, i) => {
              const itemP = snappySpring(frame, fps, 10 + pauseDelay + i * 10);
              const checked = frame > 18 + pauseDelay + i * 14;
              return (
                <div
                  key={i}
                  style={{
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: 16,
                    padding: '16px 20px',
                    borderRadius: 18,
                    background: 'rgba(13, 19, 29, 0.84)',
                    border: `1.5px solid ${checked ? themeColor + '77' : 'rgba(255,255,255,0.1)'}`,
                    opacity: itemP,
                    transform: `translateX(${((1 - itemP) * -24).toFixed(1)}px)`,
                  }}
                >
                  <div
                    style={{
                      width: 30,
                      height: 30,
                      borderRadius: 9,
                      flexShrink: 0,
                      marginTop: 2,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      backgroundColor: checked ? themeColor : 'transparent',
                      border: `2px solid ${themeColor}`,
                      color: '#070A0F',
                      fontWeight: 900,
                      fontSize: 18,
                    }}
                  >
                    {checked ? '✓' : ''}
                  </div>
                  <div>
                    <div style={{ fontSize: 22, fontWeight: 700, color: '#FFFFFF', lineHeight: 1.25 }}>
                      {n.label}
                    </div>
                    {n.sublabel ? (
                      <div style={{ fontSize: 17, color: '#CBD5E1', lineHeight: 1.38, marginTop: 4 }}>
                        {n.sublabel}
                      </div>
                    ) : null}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right 58%: Ambilight Back-Glow + Rounded Framed 3D Scene Card */}
        <div style={{ position: 'relative', height: 690 }}>
          {/* Lightweight CSS radial aura replacing expensive 68px full-image blur */}
          {segment.image_src ? (
            <div
              style={{
                position: 'absolute',
                inset: -32,
                borderRadius: 48,
                background: `radial-gradient(circle at center, ${themeColor}38 0%, transparent 72%)`,
                opacity: 0.85 * frameP,
                pointerEvents: 'none',
                zIndex: 0,
              }}
            />
          ) : null}

          <div
            style={{
              position: 'relative',
              zIndex: 1,
              height: '100%',
              borderRadius: 30,
              overflow: 'hidden',
              border: `2px solid ${themeColor}55`,
              boxShadow: `0 34px 80px rgba(0, 0, 0, 0.72), 0 0 42px ${themeColor}22`,
              opacity: frameP,
              transform: `scale(${(0.93 + 0.07 * frameP).toFixed(4)})`,
            }}
          >
            <KenBurns3DPanel
              src={segment.image_src}
              accent={themeColor}
              flashback={false}
              shotType={segment.shot_type}
              cameraMotion={segment.camera_motion}
              visualIntensity={segment.visual_intensity}
              sceneId={segment.scene_id}
              isOpening={isOpening}
              wordTimestamps={segment.word_timestamps}
              segmentStartSec={segment.start_sec}
            />
          </div>
        </div>
      </div>
    </DarkGridCanvas>
  );
};

/**
 * Canonical Reinicia Trio identity & dynamic narrative role resolver for DualSplit5050.
 * Never assumes the right panel is always EL_HOY; preserves exact canonical brand hexes.
 */
export const resolveDualSplitBadge = (
  charId: CharacterId,
  explicitLabel?: unknown,
  explicitRole?: unknown
): { color: ThemeColor; name: string; text: string } => {
  const base = CHARACTER_META[charId] ?? CHARACTER_META.EL_HOY;
  const customFull = typeof explicitLabel === 'string' ? explicitLabel.trim() : '';
  if (customFull) {
    return { color: base.color, name: base.name, text: customFull.toUpperCase() };
  }
  const customRole = typeof explicitRole === 'string' ? explicitRole.trim() : '';
  const role = customRole || base.role;
  return { color: base.color, name: base.name, text: `${base.name.toUpperCase()} · ${role.toUpperCase()}` };
};

/**
 * Dual Parallel Split 50/50 Layout (P1.2.2 V4):
 * - Dynamic character-driven labels (no hardcoded "EL SISTEMA" on right panel).
 * - Dedicated top HUD clearance strip (y=0..128px) so ChapterProgressHUD & badges never invade faces.
 * - Preserves 50/50 split, luminous vertical beam, VS medallion, and camera_motion (e.g. pan_left).
 */
const DualSplit5050: React.FC<{ segment: SceneSegment; isOpening: boolean }> = ({ segment, isOpening }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const leftChar: CharacterId = segment.compare_character || segment.secondary_character || 'EL_AHORA';
  const rightChar: CharacterId = segment.character_active || 'EL_HOY';
  const props = segment.component_props || {};
  const leftMeta = resolveDualSplitBadge(leftChar, props.leftLabel, props.leftRole);
  const rightMeta = resolveDualSplitBadge(rightChar, props.rightLabel, props.rightRole);
  const beamP = snappySpring(frame, fps, 4);
  const pulse = 18 + Math.round(Math.sin(frame / 10) * 8);

  // Reserve clean top safe rail (0..74px for ChapterProgressHUD, 76..126px for dynamic character badges)
  const SPLIT_TOP = 128;
  const SPLIT_H = 1080 - SPLIT_TOP;

  return (
    <AbsoluteFill style={{ backgroundColor: DARK_BG, overflow: 'hidden' }}>
      {/* Dedicated Header Safe Rail below ChapterProgressHUD (zero face invasion) */}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 0,
          height: SPLIT_TOP,
          background: 'linear-gradient(180deg, #070A0F 0%, #0A101B 100%)',
          borderBottom: '1px solid rgba(255, 255, 255, 0.10)',
          zIndex: 1550,
          pointerEvents: 'none',
        }}
      >
        <div
          style={{
            position: 'absolute',
            top: 76,
            left: 48,
            padding: '7px 20px',
            borderRadius: 999,
            background: 'rgba(12, 16, 24, 0.92)',
            border: `2px solid ${leftMeta.color}`,
            boxShadow: `0 6px 20px rgba(0, 0, 0, 0.5), 0 0 18px ${leftMeta.color}2A`,
            fontFamily: FONT_MONO,
            fontSize: 15,
            fontWeight: 800,
            letterSpacing: '0.13em',
            color: leftMeta.color,
            textTransform: 'uppercase',
            whiteSpace: 'nowrap',
          }}
        >
          {leftMeta.text}
        </div>
        <div
          style={{
            position: 'absolute',
            top: 76,
            right: 48,
            padding: '7px 20px',
            borderRadius: 999,
            background: 'rgba(12, 16, 24, 0.92)',
            border: `2px solid ${rightMeta.color}`,
            boxShadow: `0 6px 20px rgba(0, 0, 0, 0.5), 0 0 18px ${rightMeta.color}2A`,
            fontFamily: FONT_MONO,
            fontSize: 15,
            fontWeight: 800,
            letterSpacing: '0.13em',
            color: rightMeta.color,
            textTransform: 'uppercase',
            whiteSpace: 'nowrap',
          }}
        >
          {rightMeta.text}
        </div>
      </div>

      {/* Left 50% Panel */}
      <div style={{ position: 'absolute', left: 0, top: SPLIT_TOP, width: 960, height: SPLIT_H, overflow: 'hidden' }}>
        <KenBurns3DPanel
          src={segment.compare_image_src && (segment.compare_image_src !== segment.image_src || segment.semantic_direction?.intentional_duplicate) ? segment.compare_image_src : undefined}
          accent={leftMeta.color}
          flashback={false}
          shotType="medium shot"
          cameraMotion={segment.camera_motion}
          visualIntensity={segment.visual_intensity}
          sceneId={`${segment.scene_id}_L`}
          isOpening={isOpening}
        />
        <AbsoluteFill
          style={{
            background: `linear-gradient(180deg, ${leftMeta.color}1C 0%, transparent 26%, rgba(7,10,15,0.65) 100%)`,
            pointerEvents: 'none',
          }}
        />
      </div>

      {/* Right 50% Panel */}
      <div style={{ position: 'absolute', left: 960, top: SPLIT_TOP, width: 960, height: SPLIT_H, overflow: 'hidden' }}>
        <KenBurns3DPanel
          src={segment.image_src}
          accent={rightMeta.color}
          flashback={false}
          shotType={segment.shot_type}
          cameraMotion={segment.camera_motion}
          visualIntensity={segment.visual_intensity}
          sceneId={`${segment.scene_id}_R`}
          isOpening={isOpening}
        />
        <AbsoluteFill
          style={{
            background: `linear-gradient(180deg, ${rightMeta.color}20 0%, transparent 26%, rgba(7,10,15,0.65) 100%)`,
            pointerEvents: 'none',
          }}
        />
      </div>

      {/* Center Vertical Luminous Beam */}
      <div
        style={{
          position: 'absolute',
          left: 957,
          top: SPLIT_TOP,
          width: 6,
          height: `${Math.round(beamP * SPLIT_H)}px`,
          background: `linear-gradient(to bottom, ${leftMeta.color}, #FFFFFF, ${rightMeta.color})`,
          boxShadow: `0 0 ${pulse}px #FFFFFF, 0 0 ${pulse * 2}px ${rightMeta.color}`,
          zIndex: 1600,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: 924,
          top: SPLIT_TOP + Math.round(SPLIT_H * 0.44),
          width: 72,
          height: 72,
          borderRadius: 999,
          background: '#070A0F',
          border: '3px solid #FFFFFF',
          boxShadow: `0 0 28px ${rightMeta.color}88`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontFamily: FONT_DISPLAY,
          fontSize: 28,
          color: '#FFFFFF',
          zIndex: 1610,
          transform: `scale(${beamP.toFixed(3)})`,
        }}
      >
        VS
      </div>
    </AbsoluteFill>
  );
};

const InlineTitleOverlay: React.FC<{ title: string; chapter?: string; accent: ThemeColor }> = ({
  title,
  chapter,
  accent,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = snappySpring(frame, fps, 4);
  return (
    <AbsoluteFill
      style={{
        background: 'radial-gradient(ellipse at center, rgba(9, 13, 22, 0.88) 0%, rgba(5, 8, 14, 0.94) 100%)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '0 140px 180px',
        textAlign: 'center',
        opacity: p,
      }}
    >
      {chapter ? (
        <span
          style={{
            fontFamily: FONT_UI,
            fontSize: 20,
            fontWeight: 800,
            letterSpacing: '0.16em',
            color: accent,
            marginBottom: 14,
            textTransform: 'uppercase',
          }}
        >
          {chapter}
        </span>
      ) : null}
      <div
        style={{
          fontFamily: FONT_DISPLAY,
          fontSize: title.length > 48 ? 66 : title.length > 34 ? 78 : 92,
          color: '#FFFFFF',
          lineHeight: 1.06,
          maxWidth: 1520,
          textShadow: '0 10px 40px rgba(0,0,0,0.8)',
          transform: `translateY(${(1 - p) * 28}px)`,
        }}
      >
        {title}
      </div>
      <div
        style={{
          width: Math.round(280 * p),
          height: 6,
          borderRadius: 4,
          backgroundColor: accent,
          marginTop: 22,
          boxShadow: `0 0 24px ${accent}`,
        }}
      />
    </AbsoluteFill>
  );
};

const ChapterWipeOverlay: React.FC<{ accent: ThemeColor }> = ({ accent }) => {
  const frame = useCurrentFrame();
  if (frame > 7) return null;
  const opacity = interpolate(frame, [0, 2, 7], [0.82, 0.55, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const sweepX = interpolate(frame, [0, 7], [-110, 120], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 1800, overflow: 'hidden' }}>
      <AbsoluteFill style={{ backgroundColor: '#05070B', opacity: opacity * 0.65 }} />
      <div
        style={{
          position: 'absolute',
          top: 0,
          bottom: 0,
          left: `${sweepX}%`,
          width: '34%',
          background: `linear-gradient(90deg, transparent, ${accent}55, transparent)`,
          opacity,
          transform: 'skewX(-16deg)',
        }}
      />
    </AbsoluteFill>
  );
};

/**
 * Narrative Skin — Retro Analog CRT Monitor / Flashback Overlay ("El Ayer / Piloto automático"):
 * Applies subtle CRT scanlines, faint RGB chromatic shadow fringe, and a flickering REC 23:45 VCR stamp.
 */
const RetroCrtOverlay: React.FC = () => {
  const frame = useCurrentFrame();
  const blink = Math.floor(frame / 14) % 2 === 0;
  const secs = String(45 + (Math.floor(frame / 30) % 14)).padStart(2, '0');
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 1750 }}>
      {/* Horizontal CRT Scanlines */}
      <AbsoluteFill
        style={{
          backgroundImage:
            'repeating-linear-gradient(to bottom, rgba(0,0,0,0.34) 0px, rgba(0,0,0,0.34) 2px, transparent 2px, transparent 5px)',
          opacity: 0.62,
        }}
      />
      {/* Subtle VHS warm-cyan phosphor vignette */}
      <AbsoluteFill
        style={{
          boxShadow: 'inset 0 0 110px rgba(0,0,0,0.82), inset 4px 0 16px rgba(255,0,70,0.16), inset -4px 0 16px rgba(0,245,212,0.16)',
        }}
      />
      {/* VCR REC 23:45 corner badge with RGB chromatic split */}
      <div
        style={{
          position: 'absolute',
          top: 92,
          right: 54,
          display: 'inline-flex',
          alignItems: 'center',
          gap: 10,
          padding: '6px 16px',
          borderRadius: 8,
          background: 'rgba(8, 10, 14, 0.72)',
          border: '1px solid rgba(255, 59, 92, 0.55)',
          fontFamily: FONT_MONO,
          fontSize: 18,
          fontWeight: 800,
          letterSpacing: '0.16em',
          color: '#F8FAFC',
          textShadow: '-2px 0 rgba(255, 59, 92, 0.85), 2px 0 rgba(0, 245, 212, 0.85)',
        }}
      >
        <span
          style={{
            width: 11,
            height: 11,
            borderRadius: 99,
            backgroundColor: '#FF3B5C',
            opacity: blink ? 1 : 0.2,
            boxShadow: '0 0 10px #FF3B5C',
          }}
        />
        REC 23:{secs} · PILOTO AUTOMÁTICO
      </div>
    </AbsoluteFill>
  );
};

const computeComponentCameraStyle = (
  cameraMotion: string | undefined,
  visualIntensity: string | undefined,
  frame: number,
  fps: number,
  durationInFrames: number
): React.CSSProperties | undefined => {
  const cam = String(cameraMotion || '').trim().toLowerCase();
  if (!cam || cam === 'static' || String(visualIntensity || '').toLowerCase() === 'static') {
    return undefined;
  }
  const p = Math.min(1, frame / Math.max(1, durationInFrames - 1));
  const eased = 0.5 - 0.5 * Math.cos(Math.PI * p);
  if (cam === 'push_in') {
    return { transform: `scale(${interpolate(eased, [0, 1], [1.0, 1.032]).toFixed(4)})` };
  }
  if (cam === 'pull_out') {
    return { transform: `scale(${interpolate(eased, [0, 1], [1.035, 1.0]).toFixed(4)})` };
  }
  if (cam === 'pan_left') {
    return { transform: `scale(1.02) translateX(${interpolate(eased, [0, 1], [0.7, -0.7]).toFixed(2)}%)` };
  }
  if (cam === 'pan_right') {
    return { transform: `scale(1.02) translateX(${interpolate(eased, [0, 1], [-0.7, 0.7]).toFixed(2)}%)` };
  }
  if (cam === 'zoom_pulse') {
    const sp = spring({ frame, fps, config: { damping: 14, stiffness: 210, mass: 0.7 } });
    const decay = interpolate(frame, [10, 32], [1, 0.2], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
    return { transform: `scale(${(1 + 0.036 * sp * decay).toFixed(4)})` };
  }
  if (cam === 'handheld_subtle') {
    const dx = Math.sin(frame / 26) * 0.25;
    const dy = Math.cos(frame / 32) * 0.2;
    return { transform: `scale(1.012) translate(${dx.toFixed(2)}%, ${dy.toFixed(2)}%)` };
  }
  return undefined;
};

const SceneRouterContent: React.FC<{ segment: SceneSegment }> = ({ segment }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const themeColor = segment.theme_color || '#00F5D4';
  const charId = segment.character_active || 'EL_HOY';
  assertSemanticFidelity(segment);
  const CompName = segment.remotion_component || 'SceneNarrative';
  if (segment.visual_decision && (
    segment.visual_decision.status === 'blocked' || segment.visual_decision.component !== CompName ||
    (segment.visual_mode !== 'REMOTION_COMPONENT' && segment.visual_mode !== 'HYBRID_40_60')
  )) {
    throw new Error(`Decisión visual inválida: ${segment.scene_id}`);
  }
  const MotionComp = Object.hasOwn(MOTION_COMPONENTS, CompName) ? MOTION_COMPONENTS[CompName] : undefined;
  if ((segment.visual_mode === 'REMOTION_COMPONENT' || segment.visual_mode === 'HYBRID_40_60') && !MotionComp) {
    throw new Error(`Componente Remotion desconocido (${segment.scene_id}): ${CompName}`);
  }
  const shakeStyle = segment.camera_shake ? getCameraShakeStyle(frame, 0, 6, 4.5) : undefined;
  const compCamStyle = computeComponentCameraStyle(
    segment.camera_motion,
    segment.visual_intensity,
    frame,
    fps,
    segment.duration_frames || durationInFrames
  );

  const mergedProps: Record<string, unknown> = {
    ...(segment.component_props || {}),
    directed: Boolean(segment.visual_decision || (segment as unknown as Record<string, unknown>).source_directed),
    strictContent: true,
    ...(segment.image_src && !(segment.visual_mode === 'HYBRID_40_60' && /\.(mp4|webm|mov)$/i.test(segment.image_src)) ? { imageSrc: segment.image_src } : {}),
    ...(segment.compare_image_src ? { compareImageSrc: segment.compare_image_src } : {}),
    ...(segment.cutout_image_src ? { cutoutSrc: segment.cutout_image_src } : {}),
    wordTimestamps: segment.word_timestamps || [],
    segmentStartSec: segment.start_sec || 0,
    segmentDurationFrames: segment.duration_frames || durationInFrames,
    spokenText: segment.spoken_text || '',
    cameraMotion: segment.camera_motion || 'static',
    visualIntensity: segment.visual_intensity || 'medium',
    visualPreset: segment.visual_preset || '',
    typographyStyle: segment.typography_style || undefined,
    textAnimation: segment.text_animation || '',
    visualPauseFrames: Number(segment.visual_pause_frames || 0),
    compareCharacter: segment.compare_character || segment.secondary_character || undefined,
    composition: segment.composition || '',
    narrativeUnit: segment.narrative_unit || '',
    ...(segment.scene_seed ? { sceneSeed: segment.scene_seed } : {}),
    ...(segment.data_mode ? { dataMode: segment.data_mode } : {}),
    ...(segment.visual_style_id ? { styleId: segment.visual_style_id } : {}),
    ...(segment.callback_motif ? { callbackMotif: segment.callback_motif } : {}),
    ...(segment.media_type ? { mediaType: segment.media_type } : {}),
  };

  const palette = mergedProps.palette as { bg?: string; surface?: string; text?: string; muted?: string; primary?: ThemeColor; is_light?: boolean } | undefined;
  const directed = Boolean(segment.visual_decision || (segment as unknown as Record<string, unknown>).source_directed);
  const styleSpec = resolveVisualStyleSpec(segment.visual_style_id || (mergedProps.styleId as string | undefined));
  const hasExplicitStyle = Boolean(segment.visual_style_id || mergedProps.styleId || palette?.bg);
  const isLightStyle = Boolean(palette?.is_light ?? styleSpec.isLight);
  const styledAccent = (directed || hasExplicitStyle) && CompName !== 'SceneCharacterDialogue' && !segment.secondary_character
    ? palette?.primary ?? themeColor : themeColor;
  const art = {
    styleId: styleSpec.id,
    background: hasExplicitStyle
      ? (palette?.bg
          ? isLightStyle && !segment.visual_style_id
            ? `color-mix(in srgb, ${palette.bg} 18%, #090e17)`
            : palette.bg
          : styleSpec.bg)
      : undefined,
    surface: hasExplicitStyle ? (palette?.surface || styleSpec.surface) : undefined,
    text: hasExplicitStyle ? (palette?.text || styleSpec.text) : undefined,
    muted: hasExplicitStyle ? (palette?.muted || styleSpec.muted) : undefined,
    border: styleSpec.border,
    isLight: hasExplicitStyle ? isLightStyle : false,
    displayFont: segment.typography_style?.display_font
      ? resolveFontFamily(segment.typography_style.display_font)
      : (hasExplicitStyle ? styleSpec.displayFont : undefined),
    bodyFont: segment.typography_style?.body_font
      ? resolveFontFamily(segment.typography_style.body_font)
      : (hasExplicitStyle ? styleSpec.bodyFont : undefined),
    gridStyle: hasExplicitStyle ? styleSpec.gridStyle : undefined,
    gridSize: hasExplicitStyle ? styleSpec.gridSize : undefined,
    cardRadius: styleSpec.cardRadius,
    lighting: hasExplicitStyle ? styleSpec.lighting : undefined,
    motionCurve: styleSpec.motionCurve,
    static: (directed || hasExplicitStyle) && (segment.camera_motion === 'static' || segment.visual_intensity === 'static'),
  };
  const stepNumber = mergedProps.stepNumber as string | number | undefined;
  const localDuration = segment.duration_frames || durationInFrames;
  const lifecycle = useSceneLifecycle(localDuration);
  const entrance = Math.min(1, frame / Math.max(1, Math.min(18, Math.floor(localDuration * 0.28))));
  const exitFade = CompName === 'OutroEndScreen' ? 1 : lifecycle.exit;
  const elementStyle: React.CSSProperties = segment.element_animation === 'mask'
    ? { clipPath: `inset(0 0 ${((1 - entrance) * 100).toFixed(1)}% 0)`, opacity: exitFade }
    : segment.element_animation === 'raise'
      ? {
          opacity: Math.min(entrance, exitFade),
          transform: `translateY(${((1 - entrance) * 24 + (1 - exitFade) * -10).toFixed(1)}px)`,
        }
      : segment.element_animation === 'fade'
        ? { opacity: Math.min(entrance, exitFade) }
        : {
            opacity: exitFade,
            ...(exitFade < 0.995 ? { transform: `translateY(${((1 - exitFade) * -8).toFixed(1)}px)` } : {}),
          };
  const motionContent = MotionComp ? (
    <SceneArtContext.Provider value={art}>
      <AbsoluteFill style={elementStyle}>
        <MotionComp themeColor={styledAccent} character={charId} chapterLabel={segment.chapter_label}
          title={segment.title || undefined} stepNumber={stepNumber} props={mergedProps} />
      </AbsoluteFill>
    </SceneArtContext.Provider>
  ) : null;
  const isOpening = Number(segment.start_sec || 0) < 0.1;
  const showChapterWipe = Boolean(segment.is_chapter_start) && !isOpening && !segment.transition_in;
  const pipEligible =
    Boolean(segment.pip_image_src) &&
    segment.visual_mode === 'REMOTION_COMPONENT' &&
    CompName !== 'CoverDepthTitle' &&
    CompName !== 'FreezeFrameAnnotation' &&
    CompName !== 'KineticPunchline' &&
    CompName !== 'OutroEndScreen';

  if (segment.visual_mode === 'EDITORIAL_60_40') {
    return (
      <AbsoluteFill style={{ backgroundColor: DARK_BG, overflow: 'hidden' }}>
        <EditorialSplit6040 segment={segment} isOpening={isOpening} />
        {showChapterWipe ? <ChapterWipeOverlay accent={themeColor} /> : null}
      </AbsoluteFill>
    );
  }

  if (segment.visual_mode === 'DUAL_SPLIT_50_50') {
    return (
      <AbsoluteFill style={{ backgroundColor: DARK_BG, overflow: 'hidden' }}>
        <DualSplit5050 segment={segment} isOpening={isOpening} />
        {showChapterWipe ? <ChapterWipeOverlay accent={themeColor} /> : null}
      </AbsoluteFill>
    );
  }

  if (segment.visual_mode === 'HYBRID_40_60') {
    // P1.5: Render full-width 1920x1080 MotionComp inside a proportionally scaled 16:9 viewport
    // positioned strictly between the top HUD (y=84px) and bottom subtitle rail (y=830px) so wide
    // SVG diagrams (1440-1520px) and cards NEVER clip horizontally or overlap subtitles.
    const hybridStageScale = 1104 / 1920; // 0.575 -> 1104x621px clean 16:9 bezel inside 1160px pane
    const hybridStageW = Math.round(1920 * hybridStageScale);
    const hybridStageH = Math.round(1080 * hybridStageScale);
    return (
      <AbsoluteFill style={{ backgroundColor: DARK_BG, overflow: 'hidden' }}>
        <div style={{ position: 'absolute', left: 0, top: 0, width: 760, height: 1080, overflow: 'hidden' }}>
          <KenBurns3DPanel
            src={segment.image_src}
            accent={themeColor}
            flashback={false}
            shotType={segment.shot_type}
            cameraMotion={segment.camera_motion}
            visualIntensity={segment.visual_intensity}
            sceneId={segment.scene_id}
            isOpening={isOpening}
          />
          <div
            style={{
              position: 'absolute',
              right: 0,
              top: 0,
              width: 96,
              height: '100%',
              background: 'linear-gradient(to right, transparent, #080B10)',
            }}
          />
        </div>

        <div
          style={{
            position: 'absolute',
            left: 760,
            top: 0,
            width: 1160,
            height: 1080,
            overflow: 'hidden',
            background: `radial-gradient(circle at 62% 38%, ${themeColor}1C 0%, #080B10 68%)`,
          }}
        >
          {/* Editorial top context label aligned cleanly below ChapterProgressHUD */}
          <div
            style={{
              position: 'absolute',
              top: 94,
              left: 28,
              right: 28,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              zIndex: 4,
            }}
          >
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 13.5,
                fontWeight: 800,
                letterSpacing: '0.16em',
                color: themeColor,
                textTransform: 'uppercase',
              }}
            >
              {clampStr(segment.chapter_label, '', 32)}
            </span>
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 12.5,
                fontWeight: 700,
                letterSpacing: '0.14em',
                color: '#94A3B8',
                textTransform: 'uppercase',
              }}
            >
              {clampStr(mergedProps.eyebrow, '', 26)}
            </span>
          </div>

          {/* Scaled 16:9 Motion Stage guaranteeing zero clipped SVGs or out-of-frame text */}
          <div
            style={{
              position: 'absolute',
              left: 28,
              top: 132,
              width: hybridStageW,
              height: hybridStageH,
              borderRadius: 24,
              overflow: 'hidden',
              border: `1.5px solid ${themeColor}55`,
              boxShadow: `0 28px 72px rgba(0, 0, 0, 0.72), 0 0 36px ${themeColor}1E`,
              backgroundColor: DARK_BG,
            }}
          >
            <div
              style={{
                width: 1920,
                height: 1080,
                transform: `scale(${hybridStageScale.toFixed(5)})`,
                transformOrigin: 'top left',
                ...(compCamStyle ? { willChange: 'transform' } : {}),
              }}
            >
              <AbsoluteFill style={compCamStyle}>
                {motionContent}
              </AbsoluteFill>
            </div>
          </div>
        </div>
        {segment.callback_flashback ? <RewindCallbackPip cb={segment.callback_flashback} accent={themeColor} /> : null}
        {showChapterWipe ? <ChapterWipeOverlay accent={themeColor} /> : null}
      </AbsoluteFill>
    );
  }

  if (segment.visual_mode === 'REMOTION_COMPONENT') {
    const paletteBg =
      mergedProps.palette && typeof mergedProps.palette === 'object' && typeof (mergedProps.palette as Record<string, unknown>).bg === 'string'
        ? String((mergedProps.palette as Record<string, unknown>).bg)
        : DARK_BG;
    return (
      <AbsoluteFill style={{ backgroundColor: paletteBg, overflow: 'hidden', ...shakeStyle }}>
        <AbsoluteFill style={compCamStyle}>
          {motionContent}
        </AbsoluteFill>
        {segment.broll_src ? <DuotoneBrollLayer src={segment.broll_src} opacity={0.22} /> : null}
        {segment.callback_flashback ? (
          <RewindCallbackPip cb={segment.callback_flashback} accent={themeColor} />
        ) : null}
        {pipEligible && segment.pip_image_src && !segment.peek_avatar ? (
          <ReactionPipBubble
            src={segment.pip_image_src}
            charId={segment.pip_character || charId}
            segmentStartSec={segment.start_sec || 0}
            square={hashSceneSeed(segment.scene_id) % 2 === 1}
          />
        ) : null}
        {segment.peek_avatar ? <TrioPeekAvatar spec={segment.peek_avatar} /> : null}
        {segment.rgb_glitch ? <RgbGlitchOverlay triggerFrame={2} /> : null}
        {segment.impact_flash ? <ImpactFlashOverlay triggerFrame={0} peakOpacity={0.13} /> : null}
        {segment.match_cut_in ? <MatchCutOverlay kind={segment.match_cut_in} accent={themeColor} /> : null}
        {segment.luma_matte_in ? <LumaMatteTransition accent={themeColor} /> : showChapterWipe ? <ChapterWipeOverlay accent={themeColor} /> : null}
      </AbsoluteFill>
    );
  }

  // CINEMATIC_3D full 16:9 3D scene (+ Duotone B-roll, Audio-punctuation micro-zooms, Speed Ramps, Moving Spotlight, RGB Glitch, Retro CRT, Rewind Callback, 21:9 letterbox, RPG stats)
  return (
    <AbsoluteFill style={{ backgroundColor: DARK_BG, ...shakeStyle }}>
      {segment.broll_src && !segment.image_src ? (
        <DuotoneBrollLayer src={segment.broll_src} opacity={0.82} />
      ) : (
        <KenBurns3DPanel
          src={segment.image_src}
          accent={themeColor}
          flashback={Boolean(segment.flashback)}
          shotType={segment.shot_type}
          cameraMotion={segment.camera_motion}
          visualIntensity={segment.visual_intensity}
          sceneId={segment.scene_id}
          isOpening={isOpening}
          wordTimestamps={segment.word_timestamps}
          segmentStartSec={segment.start_sec}
          speedRamp={segment.speed_ramp}
        />
      )}
      {segment.spotlight ? <MovingSpotlightOverlay /> : null}
      {segment.retro_crt ? <RetroCrtOverlay /> : null}
      {segment.callback_flashback ? (
        <RewindCallbackPip cb={segment.callback_flashback} accent={themeColor} />
      ) : null}
      {segment.rpg_stats && !segment.is_title_card && !segment.letterbox ? (
        <TrioRpgStatsHUD charId={charId} stats={segment.rpg_stats} />
      ) : null}
      {segment.letterbox ? <CinemaLetterboxBars /> : null}
      {segment.is_title_card && segment.title ? (
        <InlineTitleOverlay title={segment.title} chapter={segment.chapter_label} accent={themeColor} />
      ) : null}
      {segment.rgb_glitch ? <RgbGlitchOverlay triggerFrame={2} /> : null}
      {segment.impact_flash ? <ImpactFlashOverlay triggerFrame={0} peakOpacity={0.13} /> : null}
      {segment.match_cut_in ? <MatchCutOverlay kind={segment.match_cut_in} accent={themeColor} /> : null}
      {segment.luma_matte_in ? <LumaMatteTransition accent={themeColor} /> : showChapterWipe ? <ChapterWipeOverlay accent={themeColor} /> : null}
    </AbsoluteFill>
  );
};

// Bounded operations are validated by the director, Python preflight and the
// TypeScript plan validator. Captions live outside this transform layer.
export const SceneRouter: React.FC<{ segment: SceneSegment }> = ({segment}) => {
  const frame = useCurrentFrame();
  const values: Record<string, number> = {scale: 1, translateX: 0, translateY: 0, rotate: 0, opacity: 1};
  for (const op of segment.visual_operations || []) {
    const raw = Math.max(0, Math.min(1, (frame - op.start_frame) / (op.end_frame - op.start_frame)));
    const progress = op.easing === 'ease_in_out' ? .5 - .5 * Math.cos(Math.PI * raw) : op.easing === 'ease_out' ? 1 - Math.pow(1 - raw, 3) : raw;
    values[op.property] = op.from + (op.to - op.from) * progress;
  }
  return <AbsoluteFill data-f13-scene={segment.scene_id} style={{opacity: values.opacity, transform: `translate(${values.translateX}%, ${values.translateY}%) scale(${values.scale}) rotate(${values.rotate}deg)`}}>
    <SceneRouterContent segment={segment}/>
  </AbsoluteFill>;
};
