import React from 'react';
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { evolvePath } from '@remotion/paths';
import type { MotionSceneProps } from '../shared';
import { CHARACTER_META, asNodes, deriveClausesFromSpoken, fitFontSize, safeText } from '../shared';
import {
  CanonicalSilhouette,
  ProceduralBackdrop,
  ProceduralHeader,
  useProceduralContext,
} from './ProceduralBase';

/**
 * 9. ProgressStairs: Architectural ascending steps springing up sequentially with the
 * canonical hero climbing step-by-step and real narrative milestone labels.
 */
export const ProgressStairs: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  nodes,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const accent = CHARACTER_META[character]?.color || ctx.palette.primary;

  const propNodes = asNodes(props, []);
  const directNodes = Array.isArray(nodes) && nodes.length > 0 ? nodes : propNodes;
  const spokenClauses = deriveClausesFromSpoken(props, title, 5, 22);
  const stepLabels =
    directNodes.length >= 3
      ? directNodes.slice(0, 5).map((n) => safeText(n.label, 18))
      : spokenClauses.length >= 3
      ? spokenClauses.slice(0, 5).map((c) => safeText(c, 18))
      : [];

  const steps = Math.max(3, Math.min(5, stepLabels.length >= 3 ? stepLabels.length : 4));
  const climbProg = interpolate(frame, [10, Math.max(30, durationInFrames - 16)], [0, steps - 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  const heroStepIdx = Math.floor(climbProg);
  const frac = climbProg - heroStepIdx;
  const stepW = steps <= 4 ? 168 : 140;
  const stepH = 54;
  const totalW = steps * stepW;
  const baseX = (960 - totalW) / 2;
  const baseY = 385;

  const hx = baseX + (heroStepIdx + frac) * stepW + stepW * 0.5;
  const hy = baseY - (heroStepIdx + frac + 1) * stepH - 64;

  return (
    <AbsoluteFill>
      <ProceduralBackdrop ctx={ctx} variant="grid" accentOverride={accent} />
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
          <svg viewBox="0 0 960 460" style={{ width: '100%', height: '100%', maxHeight: ctx.isVertical ? 800 : 520 }}>
            {Array.from({ length: steps }, (_, i) => {
              const sp = spring({ frame: Math.max(0, frame - i * 5), fps, config: { damping: 14, stiffness: 150 } });
              const x = baseX + i * stepW;
              const h = (i + 1) * stepH * sp;
              const y = baseY - h;
              const active = i <= Math.round(climbProg);
              const lbl = stepLabels[i] || '';
              return (
                <g key={`st-${i}`}>
                  <rect
                    x={x}
                    y={y}
                    width={stepW - 10}
                    height={h}
                    rx={8}
                    fill={active ? `${accent}26` : ctx.palette.surface}
                    stroke={active ? accent : ctx.palette.muted}
                    strokeOpacity={active ? 0.95 : 0.35}
                    strokeWidth={2.5}
                  />
                  <text
                    x={x + (stepW - 10) / 2}
                    y={y + 30}
                    textAnchor="middle"
                    fill={active ? accent : ctx.palette.muted}
                    style={{ fontFamily: ctx.monoFont, fontSize: 18, fontWeight: 700 }}
                  >
                    0{i + 1}
                  </text>
                  {lbl ? (
                    <text
                      x={x + (stepW - 10) / 2}
                      y={baseY + 34}
                      textAnchor="middle"
                      fill={active ? ctx.palette.text : ctx.palette.muted}
                      style={{ fontFamily: ctx.bodyFont, fontSize: 16, fontWeight: active ? 700 : 600 }}
                    >
                      {lbl}
                    </text>
                  ) : null}
                </g>
              );
            })}
            <CanonicalSilhouette
              character={character}
              x={hx}
              y={hy}
              scale={0.62}
              walkPhase={frame * 0.22}
              posture={climbProg >= steps - 1.2 ? 'reaching' : 'determined'}
              gaze={1}
              breathPhase={frame * 0.08}
              highlighted
              rimColor={accent}
            />
          </svg>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/**
 * 10. AnimatedClock: Precision vector clock/chronometer with sweeping hands & elapsed arc wedge.
 */
export const AnimatedClock: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const accent = CHARACTER_META[character]?.color || ctx.palette.primary;
  const prog = Math.min(1, frame / Math.max(1, durationInFrames - 1));
  const minDeg = prog * 360 * 1.5;
  const hourDeg = 35 + prog * 90;
  const r = 148;
  const circ = 2 * Math.PI * r;
  const captionLabel = safeText(props?.timeLabel ?? props?.sublabel, 38);

  return (
    <AbsoluteFill>
      <ProceduralBackdrop ctx={ctx} variant="radial_rays" accentOverride={accent} />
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
        <div style={{ flex: 1, width: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 14 }}>
          <svg viewBox="0 0 480 420" style={{ width: '100%', height: '100%', maxHeight: ctx.isVertical ? 720 : 460 }}>
            <circle cx={240} cy={210} r={r} fill={ctx.palette.surface} stroke={ctx.palette.muted} strokeOpacity={0.35} strokeWidth={4} />
            <circle
              cx={240}
              cy={210}
              r={r}
              fill="none"
              stroke={accent}
              strokeWidth={7}
              strokeDasharray={`${(circ * prog).toFixed(1)} ${circ.toFixed(1)}`}
              transform="rotate(-90 240 210)"
            />
            {Array.from({ length: 12 }, (_, i) => (
              <line
                key={`tk-${i}`}
                x1={240}
                y1={210 - r + 12}
                x2={240}
                y2={210 - r + (i % 3 === 0 ? 28 : 20)}
                stroke={i % 3 === 0 ? accent : ctx.palette.muted}
                strokeWidth={i % 3 === 0 ? 4 : 2}
                transform={`rotate(${i * 30} 240 210)`}
              />
            ))}
            <line
              x1={240}
              y1={210}
              x2={240}
              y2={124}
              stroke={ctx.palette.text}
              strokeWidth={7}
              strokeLinecap="round"
              transform={`rotate(${hourDeg.toFixed(1)} 240 210)`}
            />
            <line
              x1={240}
              y1={210}
              x2={240}
              y2={92}
              stroke={accent}
              strokeWidth={5}
              strokeLinecap="round"
              transform={`rotate(${minDeg.toFixed(1)} 240 210)`}
            />
            <circle cx={240} cy={210} r={10} fill={accent} />
          </svg>
          {captionLabel ? (
            <div style={{ fontFamily: ctx.monoFont, fontSize: 18, fontWeight: 700, color: accent, letterSpacing: '0.12em' }}>
              {captionLabel}
            </div>
          ) : null}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/**
 * 11. AnimatedGlobe: Lightweight 2D orthographic SVG globe (zero WebGL!) with animated
 * meridians, curved connection routes, and optional narrative node labels.
 */
export const AnimatedGlobe: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const accent = CHARACTER_META[character]?.color || ctx.palette.primary;
  const spin = (frame * 0.7) % 100;
  const rawNodes = asNodes(props, []);

  const routes = [
    'M 340 245 Q 450 120 570 215',
    'M 365 300 Q 470 220 585 280',
    'M 410 170 Q 515 240 535 330',
  ];
  const nodeCoords: Array<[number, number, number, 'start' | 'end']> = [
    [340, 245, -18, 'end'],
    [570, 215, 18, 'start'],
    [585, 280, 18, 'start'],
    [535, 330, 18, 'start'],
  ];

  return (
    <AbsoluteFill>
      <ProceduralBackdrop ctx={ctx} variant="grid" accentOverride={accent} />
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
          <svg viewBox="0 0 900 480" style={{ width: '100%', height: '100%', maxHeight: ctx.isVertical ? 800 : 520 }}>
            <circle cx={450} cy={240} r={170} fill={ctx.palette.surface} stroke={accent} strokeWidth={3} strokeOpacity={0.75} />
            {[-95, -45, 0, 45, 95].map((dy, i) => {
              const rx = Math.sqrt(Math.max(100, 170 * 170 - dy * dy));
              return (
                <ellipse
                  key={`lat-${i}`}
                  cx={450}
                  cy={240 + dy}
                  rx={rx}
                  ry={Math.max(8, rx * 0.16)}
                  fill="none"
                  stroke={ctx.palette.muted}
                  strokeOpacity={0.28}
                  strokeWidth={1.5}
                />
              );
            })}
            {[0, 33, 66].map((off, i) => {
              const phase = ((spin + off) % 100) / 100;
              const rx = Math.abs(Math.cos(phase * Math.PI)) * 168;
              return (
                <ellipse
                  key={`mer-${i}`}
                  cx={450}
                  cy={240}
                  rx={Math.max(8, rx)}
                  ry={170}
                  fill="none"
                  stroke={accent}
                  strokeOpacity={0.32}
                  strokeWidth={1.6}
                />
              );
            })}
            {routes.map((rt, idx) => {
              const p = interpolate(frame, [idx * 10, idx * 10 + Math.max(24, fps)], [0, 1], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
              });
              const evo = evolvePath(p, rt);
              return (
                <path
                  key={`rt-${idx}`}
                  d={rt}
                  fill="none"
                  stroke={idx === 0 ? accent : ctx.palette.secondary}
                  strokeWidth={3.5}
                  strokeLinecap="round"
                  strokeDasharray={evo.strokeDasharray}
                  strokeDashoffset={evo.strokeDashoffset}
                />
              );
            })}
            {nodeCoords.map(([nx, ny, dx, anchor], i) => {
              const lbl = safeText(rawNodes[i]?.label, 18);
              return (
                <g key={`gn-${i}`}>
                  <circle
                    cx={nx}
                    cy={ny}
                    r={7 + Math.sin(frame * 0.12 + i) * 2}
                    fill={i % 2 === 0 ? accent : ctx.palette.secondary}
                  />
                  {lbl ? (
                    <text
                      x={nx + dx}
                      y={ny + 6}
                      textAnchor={anchor}
                      fill={ctx.palette.text}
                      style={{ fontFamily: ctx.bodyFont, fontSize: 16, fontWeight: 700 }}
                    >
                      {lbl}
                    </text>
                  ) : null}
                </g>
              );
            })}
          </svg>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/**
 * 12. SplitTypography: High-craft editorial split-panel kinetic typography (16:9 & 9:16 safe),
 * natively supporting both light minimalist and dark kinetic palettes.
 */
export const SplitTypography: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const accent = CHARACTER_META[character]?.color || ctx.palette.primary;

  const clauses = deriveClausesFromSpoken(props, title, 2, 42);
  const rawText = safeText(title ?? props?.headline ?? props?.impactWord ?? clauses[0], 56, 'IDEA CENTRAL');
  const words = rawText.split(/\s+/).filter(Boolean);
  const mid = Math.max(1, Math.ceil(words.length / 2));
  const leftPart = safeText(props?.leftText ?? rawText, 58, rawText);
  const rightPart = safeText(
    props?.rightText ?? props?.sublabel ?? '',
    58,
    leftPart
  );
  const leftFont = fitFontSize(leftPart, ctx.isVertical ? 50 : 54, ctx.isVertical ? 840 : 620, 3, 26);
  const rightFont = fitFontSize(rightPart, ctx.isVertical ? 50 : 54, ctx.isVertical ? 840 : 620, 3, 26);

  const p1 = spring({ frame, fps, config: { damping: 16, stiffness: 150 } });
  const p2 = spring({ frame: Math.max(0, frame - 8), fps, config: { damping: 15, stiffness: 145 } });

  return (
    <AbsoluteFill>
      <ProceduralBackdrop ctx={ctx} variant="minimal_paper" accentOverride={accent} />
      <AbsoluteFill
        style={{
          paddingTop: ctx.safeTop,
          paddingBottom: ctx.safeBottom,
          paddingLeft: ctx.safeSide,
          paddingRight: ctx.safeSide,
          display: 'flex',
          flexDirection: ctx.isVertical ? 'column' : 'row',
          alignItems: 'center',
          justifyContent: 'center',
          gap: ctx.isVertical ? 28 : 42,
        }}
      >
        <div
          style={{
            flex: 1,
            width: '100%',
            padding: ctx.isVertical ? '36px 28px' : '48px 42px',
            borderRadius: 24,
            background: ctx.palette.surface,
            border: `2px solid ${ctx.palette.muted}33`,
            transform: `translateX(${((1 - p1) * -40).toFixed(1)}px)`,
            opacity: p1,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            textAlign: 'center',
          }}
        >
          <div
            style={{
              fontFamily: ctx.displayFont,
              fontSize: leftFont,
              fontWeight: 900,
              lineHeight: 1.08,
              color: ctx.palette.text,
              textTransform: 'uppercase',
            }}
          >
            {leftPart}
          </div>
        </div>

        <div
          style={{
            width: ctx.isVertical ? 120 : 6,
            height: ctx.isVertical ? 6 : 220,
            borderRadius: 99,
            background: accent,
            transform: `scale(${p2.toFixed(3)})`,
          }}
        />

        <div
          style={{
            flex: 1,
            width: '100%',
            padding: ctx.isVertical ? '36px 28px' : '48px 42px',
            borderRadius: 24,
            background: ctx.palette.isLight ? `${accent}16` : `${accent}1F`,
            border: `2.5px solid ${accent}`,
            transform: `translateX(${((1 - p2) * 40).toFixed(1)}px)`,
            opacity: p2,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            textAlign: 'center',
          }}
        >
          <div
            style={{
              fontFamily: ctx.displayFont,
              fontSize: rightFont,
              fontWeight: 900,
              lineHeight: 1.08,
              color: ctx.palette.isLight ? ctx.palette.text : accent,
              textTransform: 'uppercase',
            }}
          >
            {rightPart}
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
