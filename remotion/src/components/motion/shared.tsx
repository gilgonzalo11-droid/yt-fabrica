import React from 'react';
import { AbsoluteFill, Easing, Img, Loop, OffthreadVideo, interpolate, random, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { noise2D } from '@remotion/noise';
import type { AudioData } from '@remotion/media-utils';
import '@fontsource/anton/400.css';
import '@fontsource/bebas-neue/400.css';
import '@fontsource-variable/inter';
import '@fontsource/inter/400.css';
import '@fontsource/inter/600.css';
import '@fontsource/inter/700.css';
import '@fontsource/jetbrains-mono/500.css';
import '@fontsource/jetbrains-mono/700.css';
import '@fontsource/playfair-display/600-italic.css';
import '@fontsource/playfair-display/700.css';
import '@fontsource/poppins/600.css';
import '@fontsource/poppins/800.css';
import '@fontsource/space-grotesk/600.css';
import '@fontsource/space-grotesk/700.css';
import type { CharacterId, PacingPreset, ThemeColor, VideoThemeId } from '../../types/master';

export const FONT_DISPLAY = "'Anton', 'Bebas Neue', Impact, 'Arial Narrow', sans-serif";
export const FONT_BEBAS = "'Bebas Neue', 'Anton', Impact, sans-serif";
export const FONT_GROTESK = "'Space Grotesk', 'Inter', 'Poppins', system-ui, sans-serif";
export const FONT_UI = "'Inter Variable', 'Inter', 'Poppins', 'Segoe UI', system-ui, sans-serif";
export const FONT_INTER_VAR = "'Inter Variable', 'Inter', system-ui, sans-serif";
export const FONT_SERIF = "'Playfair Display', Georgia, 'Times New Roman', serif";
export const FONT_MONO = "'JetBrains Mono', 'Consolas', monospace";

/**
 * Editorial Mask Reveal: slides typography cleanly out from behind an invisible horizontal or vertical mask edge.
 */
export const MaskReveal: React.FC<{
  delay?: number;
  direction?: 'up' | 'left';
  children: React.ReactNode;
  style?: React.CSSProperties;
}> = ({ delay = 2, direction = 'up', children, style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({
    frame: Math.max(0, frame - delay),
    fps,
    config: { damping: 16, stiffness: 135, mass: 0.9 },
  });
  const tr =
    direction === 'left'
      ? `translateX(${((1 - p) * -102).toFixed(1)}%)`
      : `translateY(${((1 - p) * 105).toFixed(1)}%)`;
  return (
    <div style={{ overflow: 'hidden', display: 'inline-block', ...style }}>
      <div style={{ transform: tr }}>{children}</div>
    </div>
  );
};

/**
 * Variable Font Weight Animator (`font-variation-settings: "wght" 240 -> 900`):
 * Physically fattens emphasized words frame-by-frame as the narrator stresses them.
 */
export const VariableWeightText: React.FC<{
  text: string;
  startFrame?: number;
  durationFrames?: number;
  minWeight?: number;
  maxWeight?: number;
  style?: React.CSSProperties;
}> = ({
  text,
  startFrame = 6,
  durationFrames = 22,
  minWeight = 240,
  maxWeight = 900,
  style,
}) => {
  const frame = useCurrentFrame();
  const wght = Math.round(
    interpolate(frame, [startFrame, startFrame + durationFrames], [minWeight, maxWeight], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.out(Easing.cubic),
    })
  );
  return (
    <span
      style={{
        fontFamily: FONT_INTER_VAR,
        fontWeight: wght,
        fontVariationSettings: `'wght' ${wght}`,
        ...style,
      }}
    >
      {text}
    </span>
  );
};

export const DARK_BG = '#070A0F';
export const DARK_CARD = '#0D131D';

/** Mandatory safe-zone margins guaranteeing >=60px clear air gap above 2-line bottom subtitles @ 1080p */
export const TOP_SAFE = 84;
export const BOTTOM_SAFE = 268;
export const SIDE_SAFE = 84;

export const SafeAreaFrame: React.FC<{
  children: React.ReactNode;
  style?: React.CSSProperties;
}> = ({ children, style }) => {
  const {width, height} = useVideoConfig();
  return (
  <div
    style={{
      position: 'relative',
      width: '100%',
      height: '100%',
      boxSizing: 'border-box',
      paddingTop: TOP_SAFE,
      paddingBottom: height > width ? Math.max(BOTTOM_SAFE, height * .32) : BOTTOM_SAFE,
      paddingLeft: SIDE_SAFE,
      paddingRight: SIDE_SAFE,
      ...style,
    }}
  >
    {children}
  </div>
  );
};

export interface VideoThemeSpec {
  id: VideoThemeId;
  bg: string;
  secondaryGlow: string;
  gridStyle: 'dots' | 'grain' | 'lines';
  displayFont: string;
  bodyFont: string;
  monoFont: string;
  quoteFont: string;
}

export const VIDEO_THEMES: Record<VideoThemeId, VideoThemeSpec> = {
  focus: {
    id: 'focus',
    bg: '#0B0F19',
    secondaryGlow: '#00F5D4',
    gridStyle: 'dots',
    displayFont: FONT_GROTESK,
    bodyFont: FONT_UI,
    monoFont: FONT_MONO,
    quoteFont: FONT_GROTESK,
  },
  stoic: {
    id: 'stoic',
    bg: '#121110',
    secondaryGlow: '#F59E0B',
    gridStyle: 'grain',
    displayFont: FONT_SERIF,
    bodyFont: FONT_UI,
    monoFont: FONT_MONO,
    quoteFont: FONT_SERIF,
  },
  dopamine: {
    id: 'dopamine',
    bg: '#130B1E',
    secondaryGlow: '#FF4D6D',
    gridStyle: 'lines',
    displayFont: FONT_BEBAS,
    bodyFont: "'Poppins', 'Inter', sans-serif",
    monoFont: FONT_MONO,
    quoteFont: FONT_DISPLAY,
  },
  blueprint: {
    id: 'blueprint',
    bg: '#0A2540',
    secondaryGlow: '#38BDF8',
    gridStyle: 'lines',
    displayFont: FONT_MONO,
    bodyFont: FONT_UI,
    monoFont: FONT_MONO,
    quoteFont: FONT_MONO,
  },
  chalkboard: {
    id: 'chalkboard',
    bg: '#161B1A',
    secondaryGlow: '#F8FAFC',
    gridStyle: 'grain',
    displayFont: FONT_SERIF,
    bodyFont: FONT_UI,
    monoFont: FONT_MONO,
    quoteFont: FONT_SERIF,
  },
};

export const VideoThemeContext = React.createContext<VideoThemeId>('focus');
export const VoiceAudioDataContext = React.createContext<AudioData | null>(null);
export const VideoPacingContext = React.createContext<PacingPreset>('dinamico');
export const VideoSeedContext = React.createContext<string>('reinicia-default');
export const BgLoopContext = React.createContext<string>('');

export const PACING_SPRING_CONFIG: Record<PacingPreset, { damping: number; stiffness: number; mass: number }> = {
  dinamico: { damping: 12, stiffness: 205, mass: 0.72 },
  pausado: { damping: 20, stiffness: 95, mass: 1.15 },
  documental: { damping: 16, stiffness: 145, mass: 0.9 },
};

export const useThemeSpec = (): VideoThemeSpec => {
  const id = React.useContext(VideoThemeContext);
  return VIDEO_THEMES[id] ?? VIDEO_THEMES.focus;
};

export const usePacingConfig = () => {
  const pacing = React.useContext(VideoPacingContext);
  return { pacing, springConfig: PACING_SPRING_CONFIG[pacing] ?? PACING_SPRING_CONFIG.dinamico };
};

export const useVideoSeed = (): string => React.useContext(VideoSeedContext);

/**
 * Deterministic per-video variation powered by Remotion's native random(seed):
 * Returns a stable float in [-maxMag, +maxMag] unique to this video & slot, zero flicker across frames.
 */
export const seededSpread = (seed: string, key: string, maxMag = 2.5): number =>
  (random(`${seed}::${key}`) * 2 - 1) * maxMag;

export const usePacingSpring = (delay = 0): number => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { springConfig } = usePacingConfig();
  return spring({
    frame: Math.max(0, frame - delay),
    fps,
    config: springConfig,
  });
};

export { CHARACTER_META } from '../../trio';

export interface StructuredNode {
  step?: string | number;
  label: string;
  sublabel?: string;
}

export interface MotionSceneProps {
  themeColor: ThemeColor;
  character: CharacterId;
  chapterLabel?: string;
  title?: string;
  stepNumber?: number | string;
  nodes?: StructuredNode[];
  props?: Record<string, unknown>;
}

export const snappySpring = (frame: number, fps: number, delay = 0): number =>
  spring({
    frame: Math.max(0, frame - delay),
    fps,
    config: { damping: 14, stiffness: 160, mass: 0.8 },
  });

export const smoothCamera = (frame: number, fps: number, delay = 0): number =>
  spring({
    frame: Math.max(0, frame - delay),
    fps,
    config: { damping: 18, stiffness: 65, mass: 1.2 },
  });

export const wordEnterStyle = (
  frame: number,
  fps: number,
  index: number,
  baseDelay = 4
): React.CSSProperties => {
  const p = smoothCamera(frame, fps, baseDelay + index * 3);
  const ty = interpolate(p, [0, 1], [14, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const sc = interpolate(p, [0, 1], [0.96, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return {
    display: 'inline-block',
    transform: `translateY(${ty.toFixed(2)}px) scale(${sc.toFixed(4)})`,
    opacity: p,
  };
};

export interface VisualStyleTreatment {
  id: string;
  bg: string;
  surface: string;
  text: string;
  muted: string;
  border: string;
  isLight: boolean;
  displayFont: string;
  bodyFont: string;
  monoFont: string;
  gridStyle: 'dots' | 'grain' | 'lines' | 'editorial_rules' | 'blueprint';
  gridSize: number;
  cardRadius: number;
  lighting:
    | 'overhead_cyan'
    | 'cinematic_warm_cool'
    | 'soft_daylight'
    | 'technical_rim'
    | 'dramatic_split'
    | 'violet_ambient'
    | 'warm_archival'
    | 'reinicia_signature';
  motionCurve: { damping: number; stiffness: number; mass: number };
}

export const VISUAL_STYLE_SPECS: Record<string, VisualStyleTreatment> = {
  '01_dark_motion_graphics': {
    id: '01_dark_motion_graphics',
    bg: '#070B12',
    surface: '#101827',
    text: '#F8FAFC',
    muted: '#94A3B8',
    border: 'rgba(0, 245, 212, 0.24)',
    isLight: false,
    displayFont: FONT_GROTESK,
    bodyFont: FONT_UI,
    monoFont: FONT_MONO,
    gridStyle: 'dots',
    gridSize: 48,
    cardRadius: 18,
    lighting: 'overhead_cyan',
    motionCurve: { damping: 14, stiffness: 185, mass: 0.78 },
  },
  '02_cinematic_3d_storytelling': {
    id: '02_cinematic_3d_storytelling',
    bg: '#080B10',
    surface: '#111722',
    text: '#FFFFFF',
    muted: '#94A3B8',
    border: 'rgba(255, 255, 255, 0.14)',
    isLight: false,
    displayFont: "'Poppins', 'Inter', sans-serif",
    bodyFont: FONT_UI,
    monoFont: FONT_MONO,
    gridStyle: 'grain',
    gridSize: 96,
    cardRadius: 20,
    lighting: 'cinematic_warm_cool',
    motionCurve: { damping: 20, stiffness: 115, mass: 1.05 },
  },
  '03_minimalist_psychology': {
    id: '03_minimalist_psychology',
    bg: '#F4F1EA',
    surface: '#FFFFFF',
    text: '#18202C',
    muted: '#526071',
    border: 'rgba(24, 32, 44, 0.14)',
    isLight: true,
    displayFont: FONT_SERIF,
    bodyFont: FONT_UI,
    monoFont: FONT_MONO,
    gridStyle: 'editorial_rules',
    gridSize: 120,
    cardRadius: 14,
    lighting: 'soft_daylight',
    motionCurve: { damping: 22, stiffness: 95, mass: 1.15 },
  },
  '04_data_storytelling': {
    id: '04_data_storytelling',
    bg: '#091322',
    surface: '#10213A',
    text: '#F8FAFC',
    muted: '#93A8C4',
    border: 'rgba(56, 189, 248, 0.28)',
    isLight: false,
    displayFont: FONT_GROTESK,
    bodyFont: FONT_UI,
    monoFont: FONT_MONO,
    gridStyle: 'blueprint',
    gridSize: 32,
    cardRadius: 12,
    lighting: 'technical_rim',
    motionCurve: { damping: 17, stiffness: 155, mass: 0.88 },
  },
  '05_kinetic_editorial': {
    id: '05_kinetic_editorial',
    bg: '#0B0C10',
    surface: '#151821',
    text: '#FFFFFF',
    muted: '#A1A8B8',
    border: 'rgba(255, 212, 0, 0.34)',
    isLight: false,
    displayFont: FONT_BEBAS,
    bodyFont: "'Poppins', 'Inter', sans-serif",
    monoFont: FONT_MONO,
    gridStyle: 'lines',
    gridSize: 72,
    cardRadius: 8,
    lighting: 'dramatic_split',
    motionCurve: { damping: 12, stiffness: 220, mass: 0.7 },
  },
  '06_abstract_mind': {
    id: '06_abstract_mind',
    bg: '#0C0917',
    surface: '#16112A',
    text: '#F5F3FF',
    muted: '#A79DC7',
    border: 'rgba(157, 78, 221, 0.30)',
    isLight: false,
    displayFont: FONT_GROTESK,
    bodyFont: FONT_UI,
    monoFont: FONT_MONO,
    gridStyle: 'dots',
    gridSize: 40,
    cardRadius: 24,
    lighting: 'violet_ambient',
    motionCurve: { damping: 20, stiffness: 105, mass: 1.1 },
  },
  '07_documentary_collage': {
    id: '07_documentary_collage',
    bg: '#EFECE4',
    surface: '#FAF8F3',
    text: '#18181B',
    muted: '#52525B',
    border: 'rgba(180, 83, 9, 0.24)',
    isLight: true,
    displayFont: FONT_SERIF,
    bodyFont: FONT_UI,
    monoFont: FONT_MONO,
    gridStyle: 'grain',
    gridSize: 84,
    cardRadius: 10,
    lighting: 'warm_archival',
    motionCurve: { damping: 18, stiffness: 130, mass: 0.96 },
  },
  '08_hybrid_signature': {
    id: '08_hybrid_signature',
    bg: '#070A0F',
    surface: '#0E1522',
    text: '#FFFFFF',
    muted: '#94A3B8',
    border: 'rgba(0, 245, 212, 0.22)',
    isLight: false,
    displayFont: FONT_GROTESK,
    bodyFont: "'Poppins', 'Inter', sans-serif",
    monoFont: FONT_MONO,
    gridStyle: 'dots',
    gridSize: 56,
    cardRadius: 18,
    lighting: 'reinicia_signature',
    motionCurve: { damping: 15, stiffness: 165, mass: 0.85 },
  },
};

export const resolveVisualStyleSpec = (styleId?: string): VisualStyleTreatment => {
  const key = String(styleId || '').trim().toLowerCase();
  if (key && VISUAL_STYLE_SPECS[key]) return VISUAL_STYLE_SPECS[key];
  return VISUAL_STYLE_SPECS['08_hybrid_signature'];
};

export interface SceneArtSpec {
  styleId?: string;
  background?: string;
  surface?: string;
  text?: string;
  muted?: string;
  border?: string;
  isLight?: boolean;
  displayFont?: string;
  bodyFont?: string;
  gridStyle?: VisualStyleTreatment['gridStyle'];
  gridSize?: number;
  cardRadius?: number;
  lighting?: VisualStyleTreatment['lighting'];
  motionCurve?: { damping: number; stiffness: number; mass: number };
  static?: boolean;
}

export const SceneArtContext = React.createContext<SceneArtSpec>({});

/**
 * Duration-adaptive scene lifecycle (entry -> progressive mid-scene development -> graceful exit).
 * Works cleanly for short (3s) and long (12s+) scenes without abrupt frame cuts or jitter.
 */
export const useSceneLifecycle = (customDuration?: number) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const art = React.useContext(SceneArtContext);
  const total = Math.max(12, customDuration ?? durationInFrames);
  const cfg = art.motionCurve ?? { damping: 16, stiffness: 150, mass: 0.88 };
  const enter = spring({ frame, fps, config: cfg });
  const exitWindow = Math.max(6, Math.min(12, Math.floor(total * 0.16)));
  const exit =
    total > 24
      ? interpolate(frame, [total - exitWindow, total - 1], [1, 0], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.in(Easing.quad),
        })
      : 1;
  const progress = interpolate(frame, [0, Math.max(1, total - 1)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return {
    enter,
    exit,
    progress,
    opacity: Math.min(enter, exit),
    exitTranslateY: interpolate(exit, [0, 1], [-10, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }),
  };
};

export const DarkGridCanvas: React.FC<{
  accent: ThemeColor;
  gridSize?: number;
  background?: string;
  children: React.ReactNode;
}> = ({ accent, gridSize: gridSizeProp = 48, background, children }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const themeId = React.useContext(VideoThemeContext);
  const videoSeed = React.useContext(VideoSeedContext);
  const bgLoopSrc = React.useContext(BgLoopContext);
  const spec = VIDEO_THEMES[themeId] ?? VIDEO_THEMES.focus;
  const art = React.useContext(SceneArtContext);
  const gridSize = art.gridSize ?? gridSizeProp;
  const resolvedBg = art.background ?? background ?? spec.bg;
  const resolvedText = art.text ?? '#F8FAFC';
  const bodyFont = art.bodyFont ?? spec.bodyFont;
  const motionFrame = art.static ? 0 : frame;
  const gridKind = art.gridStyle ?? spec.gridStyle;
  const lighting = art.lighting ?? 'reinicia_signature';

  const swayY = art.static ? 0 : Math.sin(motionFrame / 54) * 2.2;
  const liveScale = art.static
    ? 1
    : 1 +
      interpolate(motionFrame, [0, Math.max(30, durationInFrames)], [0, 0.015], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });

  // Fast path: reuse pre-cached 1080p still background image (P2.3) or 15s MP4 loop without per-frame noise/blur overhead
  if (bgLoopSrc && !art.background) {
    const isStaticBgImg = /\.(?:jpe?g|png|webp)(?:\?|$)/i.test(bgLoopSrc);
    const bgStillScale = 1.0 + interpolate(motionFrame, [0, Math.max(30, durationInFrames)], [0, 0.028], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    return (
      <AbsoluteFill
        style={{
          backgroundColor: resolvedBg,
          overflow: 'hidden',
          fontFamily: bodyFont,
          color: resolvedText,
        }}
      >
        <AbsoluteFill style={{ pointerEvents: 'none', opacity: 0.92 }}>
          {isStaticBgImg ? (
            <Img
              src={staticFile(bgLoopSrc)}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                transform: `scale(${bgStillScale.toFixed(4)})`,
              }}
            />
          ) : (
            <Loop durationInFrames={Math.max(30, Math.round(fps * 15))}>
              <OffthreadVideo
                src={staticFile(bgLoopSrc)}
                muted
                style={{ width: '100%', height: '100%', objectFit: 'cover' }}
              />
            </Loop>
          )}
        </AbsoluteFill>
        <AbsoluteFill
          style={{
            background: `radial-gradient(circle at 75% 24%, ${accent}24 0%, transparent 52%)`,
            pointerEvents: 'none',
          }}
        />
        <AbsoluteFill
          style={{
            transform: `translateY(${swayY.toFixed(2)}px) scale(${liveScale.toFixed(4)})`,
          }}
        >
          {children}
        </AbsoluteFill>
      </AbsoluteFill>
    );
  }

  const pulsePct = 18 + Math.round(Math.sin(motionFrame / 22) * 5);
  const pulseHex = Math.max(14, Math.min(44, pulsePct)).toString(16).padStart(2, '0');
  const driftX = art.static ? 0 : (motionFrame * 0.28) % gridSize;
  const driftY = art.static ? 0 : (motionFrame * 0.18) % gridSize;

  // Style-specific lighting & composition fields so all 8 visual styles have genuine visual identity
  const lightingLayer =
    lighting === 'dramatic_split'
      ? `linear-gradient(128deg, ${accent}1C 0%, transparent 46%, rgba(255,77,109,0.12) 100%)`
      : lighting === 'technical_rim'
        ? `radial-gradient(ellipse at 50% 0%, ${accent}26 0%, transparent 54%), linear-gradient(180deg, rgba(56,189,248,0.06) 0%, transparent 40%)`
        : lighting === 'violet_ambient'
          ? `radial-gradient(circle at 26% 30%, rgba(157,78,221,0.24) 0%, transparent 52%), radial-gradient(circle at 78% 72%, ${accent}1E 0%, transparent 50%)`
          : lighting === 'soft_daylight' || lighting === 'warm_archival'
            ? `radial-gradient(ellipse at 50% 18%, ${accent}1A 0%, transparent 58%), radial-gradient(circle at 82% 86%, rgba(180,83,9,0.10) 0%, transparent 50%)`
            : lighting === 'cinematic_warm_cool'
              ? `radial-gradient(circle at 18% 22%, rgba(255,212,0,0.14) 0%, transparent 46%), radial-gradient(circle at 82% 76%, ${accent}1D 0%, transparent 52%)`
              : `radial-gradient(circle at 72% 28%, ${accent}${pulseHex} 0%, transparent 54%), radial-gradient(circle at 18% 82%, ${art.surface ?? `${spec.secondaryGlow}18`} 0%, transparent 48%)`;

  const patternAlpha = art.isLight ? '0.075' : '0.085';
  const lineRgb = art.isLight ? '24,32,44' : '255,255,255';
  const patternLayer =
    gridKind === 'dots'
      ? `radial-gradient(rgba(${lineRgb},${patternAlpha}) 1.5px, transparent 1.5px)`
      : gridKind === 'editorial_rules'
        ? `linear-gradient(to bottom, rgba(${lineRgb},0.06) 1px, transparent 1px)`
        : gridKind === 'blueprint'
          ? `linear-gradient(to right, rgba(56,189,248,0.075) 1px, transparent 1px), linear-gradient(to bottom, rgba(56,189,248,0.075) 1px, transparent 1px)`
          : gridKind === 'grain'
            ? `radial-gradient(rgba(180,83,9,0.07) 1px, transparent 0), radial-gradient(rgba(${lineRgb},0.045) 1px, transparent 0)`
            : `linear-gradient(to right, rgba(${lineRgb},0.045) 1px, transparent 1px), linear-gradient(to bottom, rgba(${lineRgb},0.045) 1px, transparent 1px)`;
  const patternSize =
    gridKind === 'dots'
      ? `${gridSize}px ${gridSize}px`
      : gridKind === 'editorial_rules'
        ? `100% ${gridSize}px`
        : gridKind === 'grain'
          ? `26px 26px, 34px 34px`
          : `${gridSize}px ${gridSize}px, ${gridSize}px ${gridSize}px`;

  // Lightweight topographic wave lines (skip heavy recomputation in static/archival/editorial modes)
  const showWaves = !art.static && gridKind !== 'editorial_rules' && lighting !== 'warm_archival';
  const tNoise = motionFrame * 0.007;
  const wavePaths = showWaves
    ? [0, 1].map((band) => {
        const baseY = 290 + band * 340;
        const pts: string[] = [];
        for (let x = 0; x <= 1920; x += 192) {
          const n = noise2D(`${videoSeed}-bg-${band}`, x * 0.0014, tNoise + band * 1.7);
          const y = baseY + n * 68;
          pts.push(`${x === 0 ? 'M' : 'L'} ${x} ${y.toFixed(1)}`);
        }
        return pts.join(' ');
      })
    : [];

  return (
    <AbsoluteFill
      style={{
        backgroundColor: resolvedBg,
        overflow: 'hidden',
        fontFamily: bodyFont,
        color: resolvedText,
      }}
    >
      <AbsoluteFill
        style={{
          backgroundImage: `${lightingLayer}, ${patternLayer}`,
          backgroundSize: `100% 100%, 100% 100%, ${patternSize}`,
          backgroundPosition: `0 0, 0 0, ${driftX.toFixed(1)}px ${driftY.toFixed(1)}px`,
          pointerEvents: 'none',
        }}
      />
      {showWaves && (
        <svg
          width="1920"
          height="1080"
          viewBox="0 0 1920 1080"
          style={{ position: 'absolute', inset: 0, pointerEvents: 'none', opacity: art.isLight ? 0.1 : 0.14 }}
        >
          {wavePaths.map((d, idx) => (
            <path
              key={idx}
              d={d}
              fill="none"
              stroke={idx === 1 ? accent : spec.secondaryGlow}
              strokeWidth={idx === 1 ? 2 : 1.2}
            />
          ))}
        </svg>
      )}
      <AbsoluteFill
        style={{
          transform: `translateY(${swayY.toFixed(2)}px) scale(${liveScale.toFixed(4)})`,
        }}
      >
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/**
 * Deterministic auto-fit font scaler (zero extra packages):
 * Shrinks fontSize gracefully when a headline or card text is longer than expected so text never clips.
 */
let measureContext: CanvasRenderingContext2D | null | undefined;
const textMeasureContext = () => {
  if (measureContext === undefined && typeof document !== 'undefined') {
    measureContext = document.createElement('canvas').getContext('2d');
  }
  return measureContext;
};

export const fitFontSize = (
  text: string,
  baseSize: number,
  maxWidthPx: number,
  maxLines = 2,
  minSize = 18,
  font = FONT_UI,
): number => {
  const ctx = textMeasureContext();
  const words = text.trim().split(/\s+/);
  const fits = (size: number) => {
    if (ctx) ctx.font = `800 ${size}px ${font}`;
    const measure = (value: string) => ctx?.measureText(value).width ?? value.length * size * 0.62;
    let lines = 1;
    let line = '';
    for (const word of words) {
      if (measure(word) > maxWidthPx) return false;
      const candidate = line ? `${line} ${word}` : word;
      if (measure(candidate) > maxWidthPx) {
        lines++;
        line = word;
      } else {
        line = candidate;
      }
    }
    return lines <= maxLines;
  };
  let low = minSize;
  let high = Math.max(low, baseSize);
  while (low < high) {
    const midpoint = Math.ceil((low + high) / 2);
    if (fits(midpoint)) low = midpoint;
    else high = midpoint - 1;
  }
  return low;
};

const LEAKED_COMPONENT_TITLE_RE =
  /^(?:orbital\s*concept\s*hub|isometric\s*bento\s*wall|live\s*dopamine\s*ledger|checklist\s*terminal\s*card|frosted\s*glass\s*card|split\s*shadow\s*metaphor|neuro\s*toggle\s*switch|myth\s*strikethrough|internal\s*chat\s*ui|infinite\s*mind\s*wall|blueprint\s*step\s*layout|over\s*the\s*shoulder\s*hud)$/i;

const DANGLING_ES = new Set([
  'a', 'al', 'con', 'contra', 'de', 'del', 'el', 'en', 'es', 'esta', 'este',
  'la', 'las', 'lo', 'los', 'o', 'para', 'pero', 'por', 'que', 'se', 'si',
  'sin', 'su', 'sus', 'te', 'tu', 'tus', 'un', 'una', 'unos', 'unas', 'y',
]);

/**
 * Word-safe Spanish text trimmer: NEVER cuts mid-word or leaves dangling prepositions/articles.
 */
export const safeText = (val: unknown, maxChars = 64, fallback = ''): string => {
  const raw = String(val ?? '').replace(/\s+/g, ' ').trim();
  return raw && !LEAKED_COMPONENT_TITLE_RE.test(raw) ? raw : fallback;
};

/**
 * Deterministic semantic clause extractor from real narration (`props.spokenText`) and `title`.
 * Ensures zero hardcoded demo placeholders leak into unrelated topics.
 */
export const deriveClausesFromSpoken = (
  props: Record<string, unknown> | undefined,
  title?: string,
  maxItems = 4,
  maxChars = 72
): string[] => {
  // Explicit direction contains all visible text. Audio words are synchronization data.
  if (props?.directed) return [];
  const spoken = String(props?.spokenText ?? '').trim();
  const parts = spoken.match(/[^]+?(?:[.!??](?=\s|$)|$)/g)?.map(s => s.trim()).filter(Boolean) || [];
  return (parts.length ? parts : title ? [title] : []).slice(0, maxItems);
};

// Keep the legacy argument so existing cards can supply their former editorial budgets.
export const clampStr = (val: unknown, fallback: string, _legacyBudget = 32): string => {
  const text = String(val ?? '').replace(/\s+/g, ' ').trim();
  return text && !LEAKED_COMPONENT_TITLE_RE.test(text) ? text : fallback;
};

export const asNodes = (
  props: Record<string, unknown> | undefined,
  fallback: StructuredNode[]
): StructuredNode[] => {
  const raw = props?.nodes;
  if (!Array.isArray(raw) || raw.length === 0) {
    const clauses = deriveClausesFromSpoken(props, String(props?.title ?? ''), Math.max(2, fallback.length || 3), 56);
    if (clauses.length >= 2) {
      return clauses.map((cl, idx) => ({
        step: idx + 1,
        label: safeText(cl, 36),
        sublabel: cl.length > 36 ? safeText(cl, 72) : '',
      }));
    }
    return props?.directed ? [] : fallback;
  }
  const spokenClauses = deriveClausesFromSpoken(props, String(props?.title ?? ''), raw.length, 56);
  const parsed = raw.reduce<StructuredNode[]>((acc, n, i) => {
    if (typeof n === 'string') {
      const cleanStr = safeText(n, 64);
      if (cleanStr) {
        acc.push({ step: i + 1, label: cleanStr, sublabel: '' });
      }
      return acc;
    }
    if (typeof n !== 'object' || !n) return acc;
    const obj = n as Record<string, unknown>;
    const rawLabel = clampStr(obj.label ?? obj.title ?? obj.text, spokenClauses[i] || '', 54);
    if (!rawLabel) return acc;
    acc.push({
      step: (obj.step as string | number | undefined) ?? i + 1,
      label: safeText(rawLabel, 54),
      sublabel: obj.sublabel || obj.detail ? safeText(obj.sublabel ?? obj.detail, 92) : '',
    });
    return acc;
  }, []);
  if (parsed.length > 0) return parsed;
  const fallbackClauses = deriveClausesFromSpoken(props, String(props?.title ?? ''), Math.max(2, fallback.length || 3), 56);
  if (fallbackClauses.length >= 2) {
    return fallbackClauses.map((cl, idx) => ({
      step: idx + 1,
      label: safeText(cl, 44),
      sublabel: cl.length > 44 ? safeText(cl, 82) : '',
    }));
  }
  return fallback;
};

export const StaggeredHeadline: React.FC<{
  text: string;
  accent: ThemeColor;
  highlightLastWord?: boolean;
  fontSize?: number;
}> = ({ text, accent, highlightLastWord = true, fontSize = 72 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = text.trim().split(/\s+/).filter(Boolean);
  return (
    <div
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        columnGap: '16px',
        rowGap: '8px',
        alignItems: 'center',
      }}
    >
      {words.map((word, idx) => {
        const isLast = highlightLastWord && idx === words.length - 1 && words.length > 1;
        return (
          <span
            key={`${idx}-${word}`}
            style={{
              ...wordEnterStyle(frame, fps, idx),
              fontFamily: FONT_DISPLAY,
              fontSize,
              lineHeight: 1.04,
              letterSpacing: '0.02em',
              textTransform: 'uppercase',
              color: isLast ? '#070A0F' : '#FFFFFF',
              ...(isLast
                ? {
                    backgroundColor: accent,
                    padding: '4px 18px',
                    borderRadius: 10,
                    transform: `${wordEnterStyle(frame, fps, idx).transform} rotate(-1.8deg)`,
                  }
                : {}),
            }}
          >
            {word}
          </span>
        );
      })}
    </div>
  );
};

export const easeOutCubic = Easing.out(Easing.cubic);

/**
 * Strictly monotonic [0, 1] progress helper (zero spring overshoot / zero regression).
 * Use for all numeric meters, progress bars, and bounded state transitions.
 */
export const monotonicProgress = (
  frame: number,
  startFrame: number,
  durationFrames: number
): number => {
  const dur = Math.max(1, Math.round(durationFrames));
  return interpolate(frame, [startFrame, startFrame + dur], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
};

/**
 * Explicit string resolver that honors intentional empty strings (`""`) and avoids
 * injecting demo copy when a scene is directed (`props?.directed`) or strictly configured.
 */
export const explicitStr = (
  val: unknown,
  fallback: string,
  strictNoDemo = false
): string => {
  if (val === '') return '';
  if (val !== undefined && val !== null) {
    const text = String(val).replace(/\s+/g, ' ').trim();
    if (text && !LEAKED_COMPONENT_TITLE_RE.test(text)) return text;
  }
  return strictNoDemo ? '' : fallback;
};

/**
 * Resolve a component transition frame deterministically from:
 * 1. Explicit frame prop (e.g. `flipAtFrame`, `transitionAtFrame`)
 * 2. Explicit relative second prop (`*AtSec`)
 * 3. WordBoundary keyword match (`transitionWord` / `syncWord`) against `props.wordTimestamps`
 * 4. Clamped fallback frame.
 */
export const resolveTransitionFrame = (
  props: Record<string, unknown> | undefined,
  frameKeys: string[],
  defaultFrame: number,
  fps: number,
  durationInFrames: number,
  wordKeys: string[] = ['transitionWord', 'syncWord']
): number => {
  const maxF = Math.max(1, durationInFrames - 1);
  if (props) {
    for (const k of frameKeys) {
      const v = props[k];
      if (typeof v === 'number' && Number.isFinite(v)) {
        return Math.max(0, Math.min(maxF, Math.round(v)));
      }
      const secKey = k.replace(/Frame$/, 'Sec');
      if (secKey !== k) {
        const sv = props[secKey];
        if (typeof sv === 'number' && Number.isFinite(sv)) {
          return Math.max(0, Math.min(maxF, Math.round(sv * fps)));
        }
      }
    }
    const words = Array.isArray(props.wordTimestamps)
      ? (props.wordTimestamps as Array<{ text?: string; start_sec?: number }>)
      : [];
    const segStart = typeof props.segmentStartSec === 'number' ? props.segmentStartSec : 0;
    if (words.length > 0) {
      for (const wk of wordKeys) {
        const needle = String(props[wk] ?? '').trim().toLowerCase();
        if (!needle) continue;
        const hit = words.find((w) => String(w?.text ?? '').toLowerCase().includes(needle));
        if (hit && typeof hit.start_sec === 'number' && Number.isFinite(hit.start_sec)) {
          const relF = Math.round((hit.start_sec - segStart) * fps);
          if (relF >= 0 && relF <= maxF) return relF;
        }
      }
    }
  }
  return Math.max(0, Math.min(maxF, Math.round(defaultFrame)));
};
