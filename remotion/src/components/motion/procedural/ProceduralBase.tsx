import React from 'react';
import {
  AbsoluteFill,
  Easing,
  interpolate,
  random,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { noise2D } from '@remotion/noise';
import {
  BOTTOM_SAFE,
  CHARACTER_META,
  FONT_DISPLAY,
  FONT_GROTESK,
  FONT_MONO,
  FONT_SERIF,
  FONT_UI,
  SIDE_SAFE,
  TOP_SAFE,
  fitFontSize,
  usePacingConfig,
  useThemeSpec,
  useVideoSeed,
} from '../shared';
import { useVoiceEnergy } from '../../VoiceReactiveWave';
import type { CharacterId, ThemeColor } from '../../../types/master';

export type ComplexityLevel = 'low' | 'medium' | 'high';

export interface ProceduralPalette {
  bg: string;
  surface: string;
  text: string;
  muted: string;
  primary: string;
  secondary: string;
  accent: string;
  isLight: boolean;
}

export interface ProceduralContextInfo {
  palette: ProceduralPalette;
  seed: string;
  complexity: ComplexityLevel;
  isVertical: boolean;
  safeTop: number;
  safeBottom: number;
  safeSide: number;
  stageWidth: number;
  stageHeight: number;
  voiceEnergy: number;
  displayFont: string;
  bodyFont: string;
  monoFont: string;
  dataMode: 'conceptual' | 'verified_script';
  dataBadge: string;
}

export const useProceduralContext = (
  themeColor: ThemeColor,
  props?: Record<string, unknown>
): ProceduralContextInfo => {
  const { width, height } = useVideoConfig();
  const theme = useThemeSpec();
  const videoSeed = useVideoSeed();
  const voiceEnergy = useVoiceEnergy();
  const isVertical = height > width;

  const rawPal = (props?.palette && typeof props.palette === 'object'
    ? (props.palette as Record<string, unknown>)
    : {}) as Record<string, unknown>;

  const isLight = Boolean(rawPal.is_light ?? rawPal.isLight ?? false);
  const palette: ProceduralPalette = {
    bg: String(rawPal.bg || (isLight ? '#F4F1EA' : theme.bg || '#070B12')),
    surface: String(rawPal.surface || (isLight ? '#FFFFFF' : '#101827')),
    text: String(rawPal.text || (isLight ? '#18202C' : '#F8FAFC')),
    muted: String(rawPal.muted || (isLight ? '#526071' : '#94A3B8')),
    primary: String(rawPal.primary || themeColor || '#00F5D4'),
    secondary: String(rawPal.secondary || '#FFD400'),
    accent: String(rawPal.accent || '#9D4EDD'),
    isLight,
  };

  const rawComp = String(props?.complexity || 'medium').toLowerCase();
  const complexity: ComplexityLevel =
    rawComp === 'low' || rawComp === 'high' ? rawComp : 'medium';

  const safeTop = isVertical ? Math.round(height * 0.08) : TOP_SAFE;
  const safeBottom = isVertical ? Math.round(height * 0.23) : BOTTOM_SAFE;
  const safeSide = isVertical ? 64 : SIDE_SAFE;

  const styleId = String(props?.styleId || '');
  const displayFont =
    styleId === '03_minimalist_psychology' || styleId === '07_documentary_collage'
      ? FONT_SERIF
      : styleId === '05_kinetic_editorial'
        ? FONT_DISPLAY
        : theme.displayFont || FONT_GROTESK;

  const dataMode =
    String(props?.dataMode || 'conceptual') === 'verified_script'
      ? 'verified_script'
      : 'conceptual';
  const dataBadge = String(
    props?.dataBadge || (dataMode === 'verified_script' ? 'DATO DEL GUION' : 'MODELO CONCEPTUAL')
  );

  return {
    palette,
    seed: String(props?.seed || videoSeed || 'reinicia-proc'),
    complexity,
    isVertical,
    safeTop,
    safeBottom,
    safeSide,
    stageWidth: Math.max(320, width - safeSide * 2),
    stageHeight: Math.max(320, height - safeTop - safeBottom),
    voiceEnergy,
    displayFont,
    bodyFont: theme.bodyFont || FONT_UI,
    monoFont: FONT_MONO,
    dataMode,
    dataBadge,
  };
};

/**
 * Lightweight, hardware-friendly procedural stage backdrop (SVG/CSS only, zero WebGL, zero heavy full-screen blur).
 * Adapts automatically to dark, light minimalist, and archival editorial palettes.
 */
export const ProceduralBackdrop: React.FC<{
  ctx: ProceduralContextInfo;
  variant?: 'spotlight' | 'grid' | 'radial_rays' | 'minimal_paper' | 'perspective_floor';
  accentOverride?: string;
}> = ({ ctx, variant = 'spotlight', accentOverride }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const accent = accentOverride || ctx.palette.primary;
  const particleCount = ctx.complexity === 'high' ? 24 : ctx.complexity === 'medium' ? 14 : 6;
  const lineColor = ctx.palette.isLight ? 'rgba(24,32,44,0.08)' : 'rgba(255,255,255,0.06)';

  const particles = React.useMemo(
    () =>
      Array.from({ length: particleCount }, (_, i) => ({
        x: random(`${ctx.seed}::px::${i}`) * width,
        y: random(`${ctx.seed}::py::${i}`) * (height * 0.78),
        r: 1.8 + random(`${ctx.seed}::pr::${i}`) * 3.2,
        speed: 0.35 + random(`${ctx.seed}::ps::${i}`) * 0.75,
        phase: random(`${ctx.seed}::pp::${i}`) * 10,
      })),
    [particleCount, ctx.seed, width, height]
  );

  return (
    <AbsoluteFill style={{ backgroundColor: ctx.palette.bg, overflow: 'hidden' }}>
      {/* Soft radial glow field */}
      <AbsoluteFill
        style={{
          background: ctx.palette.isLight
            ? `radial-gradient(ellipse at 50% 24%, ${accent}18 0%, ${ctx.palette.bg} 72%)`
            : `radial-gradient(ellipse at 50% 26%, ${accent}24 0%, ${ctx.palette.bg} 70%)`,
        }}
      />

      {/* Lightweight vector background motifs */}
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}
      >
        {(variant === 'grid' || variant === 'minimal_paper') && (
          <g stroke={lineColor} strokeWidth={1}>
            {Array.from({ length: 14 }, (_, i) => {
              const x = (width / 13) * i;
              return <line key={`vx-${i}`} x1={x} y1={0} x2={x} y2={height} />;
            })}
            {Array.from({ length: 9 }, (_, i) => {
              const y = (height / 8) * i;
              return <line key={`hy-${i}`} x1={0} y1={y} x2={width} y2={y} />;
            })}
          </g>
        )}

        {variant === 'perspective_floor' && (
          <g>
            {/* Horizon line + perspective rays */}
            <line
              x1={0}
              y1={height * 0.66}
              x2={width}
              y2={height * 0.66}
              stroke={accent}
              strokeOpacity={ctx.palette.isLight ? 0.25 : 0.35}
              strokeWidth={1.5}
            />
            {Array.from({ length: 11 }, (_, i) => {
              const frac = i / 10;
              const bx = -width * 0.35 + frac * width * 1.7;
              return (
                <line
                  key={`pf-${i}`}
                  x1={width * 0.5}
                  y1={height * 0.66}
                  x2={bx}
                  y2={height}
                  stroke={lineColor}
                  strokeWidth={1.2}
                />
              );
            })}
            {Array.from({ length: 5 }, (_, i) => {
              const t = Math.pow((i + 1) / 5, 1.7);
              const y = height * 0.66 + t * (height * 0.34);
              return (
                <line
                  key={`ph-${i}`}
                  x1={0}
                  y1={y}
                  x2={width}
                  y2={y}
                  stroke={lineColor}
                  strokeWidth={1}
                />
              );
            })}
          </g>
        )}

        {variant === 'radial_rays' && (
          <g
            transform={`translate(${width / 2}, ${height * 0.42}) rotate(${(frame * 0.14).toFixed(2)})`}
            opacity={ctx.palette.isLight ? 0.12 : 0.18}
          >
            {Array.from({ length: 12 }, (_, i) => {
              const deg = i * 30;
              return (
                <polygon
                  key={`ray-${i}`}
                  points="0,0 -26,-900 26,-900"
                  fill={accent}
                  transform={`rotate(${deg})`}
                />
              );
            })}
          </g>
        )}

        {variant === 'spotlight' && (
          <g>
            <defs>
              <linearGradient id={`spot-${ctx.seed}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={accent} stopOpacity={ctx.palette.isLight ? 0.24 : 0.34} />
                <stop offset="100%" stopColor={accent} stopOpacity="0" />
              </linearGradient>
            </defs>
            <polygon
              points={`${width * 0.44},0 ${width * 0.56},0 ${width * 0.72},${height * 0.74} ${width * 0.28},${height * 0.74}`}
              fill={`url(#spot-${ctx.seed})`}
            />
            <ellipse
              cx={width * 0.5}
              cy={height * 0.73}
              rx={width * 0.22}
              ry={26}
              fill={accent}
              opacity={ctx.palette.isLight ? 0.14 : 0.22}
            />
          </g>
        )}

        {/* Deterministic floating particle field (low DOM cost) */}
        {particles.map((pt, idx) => {
          const dx = noise2D(`px-${idx}`, frame * 0.008 * pt.speed, pt.phase) * 28;
          const dy = ((pt.y - frame * 0.35 * pt.speed) % (height * 0.78) + height * 0.78) % (height * 0.78);
          const op = 0.18 + 0.22 * Math.sin(frame * 0.05 + pt.phase);
          return (
            <circle
              key={`pt-${idx}`}
              cx={pt.x + dx}
              cy={dy}
              r={pt.r}
              fill={idx % 3 === 0 ? accent : ctx.palette.text}
              opacity={Math.max(0.06, op * (ctx.palette.isLight ? 0.5 : 0.85))}
            />
          );
        })}
      </svg>
    </AbsoluteFill>
  );
};

/**
 * Canonical REINICIA Vector Character Silhouette honoring Trio wardrobe & colors:
 * - EL_AHORA (#FFD400): hooded profile, contemplative posture
 * - EL_MANANA (#9D4EDD): dark sweater silhouette, relaxed lean
 * - EL_HOY (#00F5D4): athletic upright silhouette, clean determination
 */
export type CharacterPosture = 'neutral' | 'contemplative' | 'stressed' | 'determined' | 'reaching' | 'dialogue';

export const CanonicalSilhouette: React.FC<{
  character: CharacterId;
  x?: number;
  y?: number;
  scale?: number;
  walkPhase?: number;
  highlighted?: boolean;
  mutedFill?: string;
  rimColor?: string;
  posture?: CharacterPosture;
  gaze?: number;
  breathPhase?: number;
  holdingProp?: 'none' | 'phone';
}> = ({
  character,
  x = 0,
  y = 0,
  scale = 1,
  walkPhase = 0,
  highlighted = true,
  mutedFill = '#232C3D',
  rimColor,
  posture = 'neutral',
  gaze = 0,
  breathPhase = 0,
  holdingProp = 'none',
}) => {
  const color = rimColor || CHARACTER_META[character]?.color || '#00F5D4';
  const fill = highlighted ? '#0E1522' : mutedFill;
  const stride = Math.sin(walkPhase) * 18;
  const oppStride = -stride;
  const armSwing = Math.sin(walkPhase) * 14;
  const bob = Math.abs(Math.cos(walkPhase)) * -3.5 + Math.sin(breathPhase) * 1.4;

  const isHoodie = character === 'EL_AHORA';
  const isRelaxed = character === 'EL_MANANA';
  const torsoLean =
    posture === 'contemplative' ? 5 : posture === 'stressed' ? -4 : posture === 'determined' ? -2 : posture === 'reaching' ? 6 : 0;
  const headBaseTilt = isHoodie ? 4 : isRelaxed ? -2 : 0;
  const headX = headBaseTilt + gaze * 5 + (posture === 'contemplative' ? 3 : 0);
  const headY = posture === 'contemplative' ? -41 : posture === 'stressed' ? -42 : -45;
  const leftArmEndX = posture === 'stressed' ? -18 : posture === 'dialogue' ? -36 : -28 - armSwing * 0.7;
  const leftArmEndY = posture === 'stressed' ? -30 : posture === 'dialogue' ? 6 : 28;
  const rightArmEndX =
    holdingProp === 'phone' ? 24 : posture === 'reaching' ? 42 : posture === 'determined' ? 34 : posture === 'dialogue' ? 38 : 28 + armSwing * 0.7;
  const rightArmEndY =
    holdingProp === 'phone' ? 8 : posture === 'reaching' ? -24 : posture === 'determined' ? 14 : posture === 'dialogue' ? -4 : 28;

  return (
    <g transform={`translate(${x.toFixed(1)}, ${(y + bob).toFixed(1)}) scale(${scale.toFixed(3)})`}>
      {/* Ground contact shadow */}
      <ellipse cx={0} cy={104} rx={30} ry={7} fill="#000000" opacity={highlighted ? 0.42 : 0.22} />

      {/* Back leg */}
      <path
        d={`M -7 38 L ${(-12 + oppStride).toFixed(1)} 98`}
        stroke={fill}
        strokeWidth={13}
        strokeLinecap="round"
      />
      {/* Front leg */}
      <path
        d={`M 7 38 L ${(12 + stride).toFixed(1)} 98`}
        stroke={fill}
        strokeWidth={13}
        strokeLinecap="round"
      />

      {/* Upper body with expressive posture lean */}
      <g transform={`rotate(${torsoLean.toFixed(1)} 0 36)`}>
        {/* Torso */}
        <path
          d={
            isHoodie
              ? 'M -24 -22 Q 0 -32 24 -22 L 22 42 L -22 42 Z'
              : isRelaxed
                ? 'M -22 -22 Q 0 -28 24 -20 L 20 42 L -20 42 Z'
                : 'M -23 -24 Q 0 -30 23 -24 L 18 42 L -18 42 Z'
          }
          fill={fill}
          stroke={highlighted ? color : 'none'}
          strokeWidth={highlighted ? 2.5 : 0}
        />

        {/* Arms */}
        <path
          d={`M -20 -16 L ${leftArmEndX.toFixed(1)} ${leftArmEndY.toFixed(1)}`}
          stroke={fill}
          strokeWidth={10}
          strokeLinecap="round"
        />
        <path
          d={`M 20 -16 L ${rightArmEndX.toFixed(1)} ${rightArmEndY.toFixed(1)}`}
          stroke={fill}
          strokeWidth={10}
          strokeLinecap="round"
        />

        {/* Optional phone interaction glow */}
        {holdingProp === 'phone' && (
          <g transform={`translate(${(rightArmEndX + 4).toFixed(1)}, ${(rightArmEndY - 6).toFixed(1)})`}>
            <rect x={-5} y={-9} width={10} height={16} rx={2.5} fill="#0F172A" stroke={color} strokeWidth={1.6} />
            <ellipse cx={-6} cy={-4} rx={12} ry={8} fill={color} opacity={0.22} />
          </g>
        )}

        {/* Hoodie collar detail for EL_AHORA */}
        {isHoodie && (
          <path
            d="M -18 -24 Q 0 -46 18 -24"
            fill="none"
            stroke={highlighted ? color : mutedFill}
            strokeWidth={4}
            strokeLinecap="round"
          />
        )}

        {/* Head with subtle directional gaze */}
        <circle
          cx={headX.toFixed(1)}
          cy={headY}
          r={17}
          fill={fill}
          stroke={highlighted ? color : 'none'}
          strokeWidth={highlighted ? 2.5 : 0}
        />
        {highlighted && Math.abs(gaze) > 0.05 && (
          <circle cx={(headX + gaze * 7).toFixed(1)} cy={headY - 1} r={2.4} fill={color} opacity={0.85} />
        )}

        {/* Subtle canonical chest emblem / rim highlight */}
        {highlighted && (
          <line
            x1={-10}
            y1={-4}
            x2={10}
            y2={-4}
            stroke={color}
            strokeWidth={3}
            strokeLinecap="round"
            opacity={0.9}
          />
        )}
      </g>
    </g>
  );
};

export const ProceduralHeader: React.FC<{
  ctx: ProceduralContextInfo;
  title?: string;
  eyebrow?: string;
  showDataBadge?: boolean;
}> = ({ ctx, title, eyebrow, showDataBadge = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { springConfig } = usePacingConfig();
  const p = spring({ frame, fps, config: springConfig });
  const opacity = interpolate(frame, [0, 10], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  if (!title && !eyebrow && !showDataBadge) return null;

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        textAlign: 'center',
        gap: 10,
        opacity,
        transform: `translateY(${((1 - p) * 16).toFixed(1)}px)`,
        marginBottom: 16,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', justifyContent: 'center' }}>
        {eyebrow ? (
          <span
            style={{
              fontFamily: ctx.monoFont,
              fontSize: ctx.isVertical ? 20 : 18,
              fontWeight: 700,
              letterSpacing: '0.14em',
              textTransform: 'uppercase',
              color: ctx.palette.primary,
            }}
          >
            {eyebrow}
          </span>
        ) : null}
        {showDataBadge ? (
          <span
            style={{
              fontFamily: ctx.monoFont,
              fontSize: ctx.isVertical ? 18 : 16,
              fontWeight: 700,
              letterSpacing: '0.1em',
              padding: '5px 14px',
              borderRadius: 999,
              border: `1.5px solid ${ctx.palette.primary}66`,
              background: ctx.palette.isLight ? `${ctx.palette.primary}14` : `${ctx.palette.primary}20`,
              color: ctx.palette.primary,
            }}
          >
            {ctx.dataBadge}
          </span>
        ) : null}
      </div>
      {title ? (
        <div
          style={{
            fontFamily: ctx.displayFont,
            fontSize: fitFontSize(title, ctx.isVertical ? 48 : 44, ctx.isVertical ? 880 : 1220, 2, 26, ctx.displayFont),
            fontWeight: 800,
            lineHeight: 1.12,
            color: ctx.palette.text,
            maxWidth: ctx.isVertical ? 900 : 1260,
          }}
        >
          {title}
        </div>
      ) : null}
    </div>
  );
};
