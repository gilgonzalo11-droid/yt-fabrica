import React from 'react';
import { AbsoluteFill, interpolate, random, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import type { MotionSceneProps } from '../shared';
import { CHARACTER_META, deriveClausesFromSpoken, safeText, fitFontSize } from '../shared';
import {
  CanonicalSilhouette,
  ProceduralBackdrop,
  ProceduralHeader,
  useProceduralContext,
} from './ProceduralBase';

/**
 * 1. CrowdSimulation: Deterministic crowd of vector silhouettes with a single canonical
 * REINICIA hero illuminated by a volumetric overhead spotlight on a reflective floor.
 */
export const CrowdSimulation: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const heroColor = CHARACTER_META[character]?.color || ctx.palette.primary;
  const count = ctx.complexity === 'high' ? 22 : ctx.complexity === 'medium' ? 14 : 9;

  const crowd = React.useMemo(
    () =>
      Array.from({ length: count }, (_, i) => {
        const side = i % 2 === 0 ? -1 : 1;
        const lane = Math.floor(i / 2);
        const depth = 0.62 + (lane / Math.max(1, count / 2)) * 0.36;
        const baseX = 500 + side * (110 + lane * 44 + random(`${ctx.seed}::cx::${i}`) * 28);
        const baseY = 215 + depth * 155;
        const dir = random(`${ctx.seed}::cd::${i}`) > 0.45 ? 1 : -1;
        return { baseX, baseY, depth, dir, phase: random(`${ctx.seed}::cp::${i}`) * 6.28 };
      }).sort((a, b) => a.depth - b.depth),
    [count, ctx.seed]
  );

  const heroEnter = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 16, stiffness: 130 } });
  const focusPulse = 1 + ctx.voiceEnergy * 0.08;

  return (
    <AbsoluteFill>
      <ProceduralBackdrop ctx={ctx} variant="spotlight" accentOverride={heroColor} />
      <AbsoluteFill
        style={{
          paddingTop: ctx.safeTop,
          paddingBottom: ctx.safeBottom,
          paddingLeft: ctx.safeSide,
          paddingRight: ctx.safeSide,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >
        <ProceduralHeader ctx={ctx} title={title} />
        <div style={{ flex: 1, width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg
            viewBox="0 0 1000 500"
            style={{ width: '100%', height: '100%', maxHeight: ctx.isVertical ? 820 : 540 }}
          >
            {/* Reflective horizon floor */}
            <rect
              x={0}
              y={375}
              width={1000}
              height={125}
              fill={ctx.palette.isLight ? '#E2DDD1' : '#0B1220'}
              opacity={0.72}
            />
            <ellipse
              cx={500}
              cy={398}
              rx={165 * focusPulse}
              ry={24}
              fill={heroColor}
              opacity={ctx.palette.isLight ? 0.16 : 0.25}
            />

            {/* Crowd silhouettes moving uniformly */}
            {crowd.map((m, i) => {
              const drift = Math.sin(frame * 0.03 + m.phase) * 18 * m.dir;
              return (
                <g key={`cm-${i}`} opacity={ctx.palette.isLight ? 0.34 : 0.45}>
                  <CanonicalSilhouette
                    character="EL_MANANA"
                    x={m.baseX + drift}
                    y={m.baseY}
                    scale={m.depth * 0.85}
                    walkPhase={frame * 0.12 + m.phase}
                    highlighted={false}
                    mutedFill={ctx.palette.isLight ? '#94A3B8' : '#253145'}
                  />
                </g>
              );
            })}

            {/* Hero reflection */}
            <g transform="translate(500, 468) scale(1.18, -0.35)" opacity={0.18}>
              <CanonicalSilhouette character={character} highlighted rimColor={heroColor} />
            </g>

            {/* Spotlighted Hero with progressive posture & gaze */}
            <g transform={`translate(500, ${interpolate(heroEnter, [0, 1], [355, 318]).toFixed(1)})`}>
              <CanonicalSilhouette
                character={character}
                scale={1.25}
                walkPhase={frame * 0.04}
                breathPhase={frame * 0.07}
                posture={character === 'EL_AHORA' ? 'contemplative' : 'determined'}
                gaze={Math.sin(frame * 0.035) * 0.65}
                highlighted
                rimColor={heroColor}
              />
            </g>
          </svg>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/**
 * 2. SpotlightCharacter: Dramatic overhead spotlight cone, reflective floor,
 * voice-reactive floor halo, and breathing canonical silhouette.
 */
export const SpotlightCharacter: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const heroColor = CHARACTER_META[character]?.color || ctx.palette.primary;
  const enter = spring({ frame, fps, config: { damping: 15, stiffness: 120 } });
  const sceneProg = Math.min(1, frame / Math.max(1, durationInFrames - 1));
  const ringR = 118 + Math.sin(frame * 0.08) * 6 + ctx.voiceEnergy * 24;
  const label = String(props?.label || CHARACTER_META[character]?.name || 'REINICIA');
  const spokenLow = String(props?.spokenText || '').toLowerCase();
  const wantsPhone = /\b(celular|tel[eé]fono|pantalla|mensaje|notificaci[oó]n|scroll)\b/.test(spokenLow);
  const dynamicPosture =
    sceneProg > 0.55
      ? (character === 'EL_HOY' ? 'determined' : 'reaching')
      : (character === 'EL_AHORA' ? 'contemplative' : 'dialogue');
  const dynamicGaze = interpolate(sceneProg, [0, 0.5, 1], [-0.6, 0.1, 0.7], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <AbsoluteFill>
      <ProceduralBackdrop ctx={ctx} variant="spotlight" accentOverride={heroColor} />
      <AbsoluteFill
        style={{
          paddingTop: ctx.safeTop,
          paddingBottom: ctx.safeBottom,
          paddingLeft: ctx.safeSide,
          paddingRight: ctx.safeSide,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >
        <ProceduralHeader ctx={ctx} title={title} eyebrow={label} />
        <div style={{ flex: 1, width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg viewBox="0 0 900 500" style={{ width: '100%', height: '100%', maxHeight: ctx.isVertical ? 820 : 540 }}>
            {/* Voice-reactive concentric floor rings */}
            <ellipse
              cx={450}
              cy={390}
              rx={ringR}
              ry={26}
              fill="none"
              stroke={heroColor}
              strokeWidth={2.5}
              opacity={0.7}
            />
            <ellipse
              cx={450}
              cy={390}
              rx={ringR * 1.45}
              ry={36}
              fill="none"
              stroke={heroColor}
              strokeWidth={1.2}
              strokeDasharray="8 8"
              opacity={0.38}
            />

            {/* Soft reflection */}
            <g transform="translate(450, 448) scale(1.45, -0.35)" opacity={0.16}>
              <CanonicalSilhouette character={character} highlighted rimColor={heroColor} />
            </g>

            {/* Breathing hero with evolving posture & gaze */}
            <g
              transform={`translate(450, ${interpolate(enter, [0, 1], [330, 265]).toFixed(1)}) scale(${(
                1.48 +
                Math.sin(frame * 0.06) * 0.02
              ).toFixed(3)})`}
            >
              <CanonicalSilhouette
                character={character}
                highlighted
                rimColor={heroColor}
                posture={dynamicPosture}
                gaze={dynamicGaze}
                breathPhase={frame * 0.08}
                holdingProp={wantsPhone && sceneProg < 0.65 ? 'phone' : 'none'}
              />
            </g>
          </svg>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/**
 * 3. WalkingCharacter: Procedural walk-cycle vector character advancing along a
 * perspective horizon road toward an illuminated goal marker.
 */
export const WalkingCharacter: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const heroColor = CHARACTER_META[character]?.color || ctx.palette.primary;
  const progress = Math.min(1, frame / Math.max(1, durationInFrames - 1));
  const charX = interpolate(progress, [0, 1], [190, 760]);
  const walkPhase = frame * 0.24;
  const rawNodes = Array.isArray(props?.nodes) ? (props.nodes as Array<{ label?: string }>) : [];
  const derivedMilestones = deriveClausesFromSpoken(props, title, 4, 24);
  const milestoneLabels = [0, 1, 2, 3].map((i) =>
    safeText(rawNodes[i]?.label || derivedMilestones[i] || '', 22)
  );

  return (
    <AbsoluteFill>
      <ProceduralBackdrop ctx={ctx} variant="perspective_floor" accentOverride={heroColor} />
      <AbsoluteFill
        style={{
          paddingTop: ctx.safeTop,
          paddingBottom: ctx.safeBottom,
          paddingLeft: ctx.safeSide,
          paddingRight: ctx.safeSide,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >
        <ProceduralHeader ctx={ctx} title={title} />
        <div style={{ flex: 1, width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg viewBox="0 0 1000 480" style={{ width: '100%', height: '100%', maxHeight: ctx.isVertical ? 800 : 520 }}>
            {/* Horizon track */}
            <line x1={80} y1={355} x2={920} y2={355} stroke={ctx.palette.muted} strokeOpacity={0.35} strokeWidth={3} />
            {/* Trail progress line */}
            <line
              x1={140}
              y1={355}
              x2={charX}
              y2={355}
              stroke={heroColor}
              strokeWidth={5}
              strokeLinecap="round"
            />
            {/* Milestone nodes with semantic labels */}
            {[220, 460, 700, 860].map((mx, i) => {
              const reached = charX >= mx - 10;
              const mLabel = milestoneLabels[i];
              return (
                <g key={`ms-${i}`} transform={`translate(${mx}, 355)`}>
                  <circle
                    r={reached ? 11 : 7}
                    fill={reached ? heroColor : ctx.palette.surface}
                    stroke={heroColor}
                    strokeWidth={2.5}
                  />
                  {mLabel ? (
                    <text
                      x={0}
                      y={38}
                      textAnchor="middle"
                      fill={reached ? ctx.palette.text : ctx.palette.muted}
                      style={{ fontFamily: ctx.bodyFont, fontSize: fitFontSize(mLabel, 18, 210, 1, 9, ctx.bodyFont), fontWeight: reached ? 700 : 500 }}
                    >
                      {mLabel}
                    </text>
                  ) : null}
                  {i === 3 && (
                    <circle
                      r={24 + Math.sin(frame * 0.1) * 4}
                      fill="none"
                      stroke={heroColor}
                      strokeWidth={2}
                      opacity={0.5}
                    />
                  )}
                </g>
              );
            })}

            {/* Walking canonical silhouette */}
            <CanonicalSilhouette
              character={character}
              x={charX}
              y={248}
              scale={1.08}
              walkPhase={walkPhase}
              breathPhase={frame * 0.08}
              posture={progress > 0.72 ? 'determined' : 'reaching'}
              gaze={0.8}
              highlighted
              rimColor={heroColor}
            />
          </svg>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
