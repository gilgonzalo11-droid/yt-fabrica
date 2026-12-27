import React from 'react';
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { evolvePath, getLength, getPointAtLength } from '@remotion/paths';
import type { MotionSceneProps } from '../shared';
import { CHARACTER_META, asNodes, deriveClausesFromSpoken, safeText } from '../shared';
import { ProceduralBackdrop, ProceduralHeader, useProceduralContext } from './ProceduralBase';

/**
 * 4. BrainVisualization: Geometric SVG neural network & cortex silhouette drawn progressively
 * with @remotion/paths + pulsing synaptic nodes and optional hemisphere labels.
 */
export const BrainVisualization: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const accent = CHARACTER_META[character]?.color || ctx.palette.primary;
  const rawNodes = asNodes(props, []);
  const leftTag = safeText(props?.leftLabel ?? rawNodes[0]?.label, 22);
  const rightTag = safeText(props?.rightLabel ?? rawNodes[1]?.label, 22);

  const drawProg = interpolate(frame, [0, Math.max(24, fps * 1.1)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  const leftCortex = 'M 440 120 C 310 110 230 190 250 285 C 240 360 320 415 435 395';
  const rightCortex = 'M 460 120 C 590 110 670 190 650 285 C 660 360 580 415 465 395';
  const paths = [
    'M 320 210 Q 450 175 580 215',
    'M 295 280 Q 450 260 605 285',
    'M 340 345 Q 450 320 560 345',
    'M 355 185 L 450 255 L 545 190',
    'M 330 330 L 450 255 L 570 330',
  ];
  const nodes = [
    { x: 320, y: 210, c: '#FFD400' },
    { x: 580, y: 215, c: '#9D4EDD' },
    { x: 450, y: 255, c: accent },
    { x: 295, y: 280, c: '#FFD400' },
    { x: 605, y: 285, c: '#9D4EDD' },
    { x: 340, y: 345, c: accent },
    { x: 560, y: 345, c: accent },
  ];

  const leftEvo = evolvePath(drawProg, leftCortex);
  const rightEvo = evolvePath(drawProg, rightCortex);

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
        <ProceduralHeader ctx={ctx} title={title} showDataBadge />
        <div style={{ flex: 1, width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg viewBox="0 0 900 500" style={{ width: '100%', height: '100%', maxHeight: ctx.isVertical ? 820 : 520 }}>
            <path
              d={leftCortex}
              fill="none"
              stroke={accent}
              strokeWidth={4}
              strokeLinecap="round"
              strokeDasharray={leftEvo.strokeDasharray}
              strokeDashoffset={leftEvo.strokeDashoffset}
            />
            <path
              d={rightCortex}
              fill="none"
              stroke={ctx.palette.accent}
              strokeWidth={4}
              strokeLinecap="round"
              strokeDasharray={rightEvo.strokeDasharray}
              strokeDashoffset={rightEvo.strokeDashoffset}
            />
            {paths.map((p, idx) => {
              const pProg = interpolate(frame, [10 + idx * 5, 36 + idx * 5], [0, 1], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
              });
              const evo = evolvePath(pProg, p);
              return (
                <path
                  key={`syn-${idx}`}
                  d={p}
                  fill="none"
                  stroke={idx % 2 === 0 ? accent : ctx.palette.secondary}
                  strokeWidth={2.5}
                  strokeOpacity={0.78}
                  strokeDasharray={evo.strokeDasharray}
                  strokeDashoffset={evo.strokeDashoffset}
                />
              );
            })}
            {nodes.map((nd, idx) => {
              const s = spring({ frame: Math.max(0, frame - (12 + idx * 4)), fps, config: { damping: 14, stiffness: 180 } });
              const pulse = 1 + 0.14 * Math.sin(frame * 0.11 + idx) + ctx.voiceEnergy * 0.22;
              return (
                <g key={`nd-${idx}`} transform={`translate(${nd.x}, ${nd.y}) scale(${(s * pulse).toFixed(3)})`}>
                  <circle r={18} fill={nd.c} opacity={0.18} />
                  <circle r={8} fill={nd.c} />
                </g>
              );
            })}
            {leftTag ? (
              <text x={225} y={445} textAnchor="middle" fill={ctx.palette.text} style={{ fontFamily: ctx.monoFont, fontSize: 17, fontWeight: 700 }}>
                {leftTag}
              </text>
            ) : null}
            {rightTag ? (
              <text x={675} y={445} textAnchor="middle" fill={ctx.palette.text} style={{ fontFamily: ctx.monoFont, fontSize: 17, fontWeight: 700 }}>
                {rightTag}
              </text>
            ) : null}
          </svg>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/**
 * 5. ThoughtLoop: Recursive orbital thought-loop drawn with @remotion/paths and a
 * breakout clarity vector with narrative-driven labels.
 */
export const ThoughtLoop: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const accent = CHARACTER_META[character]?.color || ctx.palette.primary;
  const rawNodes = asNodes(props, []);
  const clauses = deriveClausesFromSpoken(props, title, 2, 42);
  const loopLabel = safeText(props?.loopLabel ?? rawNodes[0]?.label ?? clauses[0], 44);
  const exitLabel = safeText(props?.escapeLabel ?? rawNodes[1]?.label ?? clauses[1], 44);

  const loopPath = 'M 420 250 C 420 130 620 130 620 250 C 620 370 420 370 420 250 C 420 130 220 130 220 250 C 220 370 420 370 420 250';
  const escapePath = 'M 620 250 Q 720 185 835 155';

  const drawLoop = interpolate(frame, [0, 26], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const loopEvo = evolvePath(drawLoop, loopPath);
  const loopLen = getLength(loopPath);
  const orbT = ((frame / Math.max(1, fps * 2.4)) % 1) * loopLen;
  const orbPt = getPointAtLength(loopPath, orbT) ?? { x: 420, y: 250 };

  const showEscape = props?.showEscape !== false;
  const escapeStart = Math.round(durationInFrames * 0.48);
  const escapeProg = showEscape
    ? interpolate(frame, [escapeStart, escapeStart + 24], [0, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: Easing.out(Easing.cubic),
      })
    : 0;
  const escapeEvo = evolvePath(escapeProg, escapePath);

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
        <div style={{ flex: 1, width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg viewBox="0 0 920 480" style={{ width: '100%', height: '100%', maxHeight: ctx.isVertical ? 800 : 520 }}>
            <path
              d={loopPath}
              fill="none"
              stroke={ctx.palette.accent}
              strokeWidth={7}
              strokeLinecap="round"
              strokeDasharray={loopEvo.strokeDasharray}
              strokeDashoffset={loopEvo.strokeDashoffset}
              opacity={0.85}
            />
            <circle cx={orbPt.x} cy={orbPt.y} r={14} fill={ctx.palette.secondary} />
            <circle cx={orbPt.x} cy={orbPt.y} r={26} fill={ctx.palette.secondary} opacity={0.22} />

            {loopLabel ? (
              <text x={420} y={422} textAnchor="middle" fill={ctx.palette.text} style={{ fontFamily: ctx.monoFont, fontSize: 18, fontWeight: 700 }}>
                {loopLabel}
              </text>
            ) : null}

            <path
              d={escapePath}
              fill="none"
              stroke="#00F5D4"
              strokeWidth={7}
              strokeLinecap="round"
              strokeDasharray={escapeEvo.strokeDasharray}
              strokeDashoffset={escapeEvo.strokeDashoffset}
            />
            {escapeProg > 0.82 && <polygon points="848,150 818,142 826,170" fill="#00F5D4" />}
            {escapeProg > 0.5 && exitLabel ? (
              <text x={872} y={118} textAnchor="end" fill="#00F5D4" opacity={escapeProg} style={{ fontFamily: ctx.monoFont, fontSize: 16, fontWeight: 800 }}>
                {exitLabel}
              </text>
            ) : null}
          </svg>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/**
 * 6. DistributionCurve: Progressively drawn bell/skewed curve with shaded band
 * and explicit honest labeling ("MODELO CONCEPTUAL" vs "DATO DEL GUION").
 */
export const DistributionCurve: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const accent = CHARACTER_META[character]?.color || ctx.palette.primary;
  const xLabel = safeText(props?.xLabel, 34, 'EJE CONCEPTUAL');
  const peakLabel = safeText(props?.peakLabel, 24);

  const curveD = 'M 100 370 C 210 368 290 125 460 125 C 630 125 710 368 820 370';
  const fillD = `${curveD} L 820 370 L 100 370 Z`;
  const prog = interpolate(frame, [4, Math.max(28, fps * 1.25)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const evo = evolvePath(prog, curveD);
  const pinLen = getLength(curveD) * Math.min(0.84, Math.max(0.15, prog * 0.78));
  const pin = getPointAtLength(curveD, pinLen) ?? { x: 460, y: 125 };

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
        <ProceduralHeader ctx={ctx} title={title} showDataBadge />
        <div style={{ flex: 1, width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg viewBox="0 0 920 460" style={{ width: '100%', height: '100%', maxHeight: ctx.isVertical ? 780 : 500 }}>
            <defs>
              <linearGradient id={`dc-${ctx.seed}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={accent} stopOpacity="0.34" />
                <stop offset="100%" stopColor={accent} stopOpacity="0.02" />
              </linearGradient>
            </defs>
            <line x1={80} y1={370} x2={840} y2={370} stroke={ctx.palette.muted} strokeWidth={2.5} strokeOpacity={0.5} />
            <path d={fillD} fill={`url(#dc-${ctx.seed})`} opacity={prog} />
            <path
              d={curveD}
              fill="none"
              stroke={accent}
              strokeWidth={5.5}
              strokeLinecap="round"
              strokeDasharray={evo.strokeDasharray}
              strokeDashoffset={evo.strokeDashoffset}
            />
            <line x1={pin.x} y1={pin.y} x2={pin.x} y2={370} stroke={ctx.palette.secondary} strokeWidth={2.5} strokeDasharray="6 6" />
            <circle cx={pin.x} cy={pin.y} r={11} fill={ctx.palette.secondary} />
            <circle cx={pin.x} cy={pin.y} r={22} fill={ctx.palette.secondary} opacity={0.22} />
            {peakLabel ? (
              <text x={460} y={96} textAnchor="middle" fill={accent} style={{ fontFamily: ctx.monoFont, fontSize: 17, fontWeight: 700 }}>
                {peakLabel}
              </text>
            ) : null}
            <text x={460} y={415} textAnchor="middle" fill={ctx.palette.muted} style={{ fontFamily: ctx.monoFont, fontSize: 16, fontWeight: 700 }}>
              {xLabel}
            </text>
          </svg>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/**
 * 7. RadialProgress: Concentric spring-eased progress arcs — NEVER fabricates percentages.
 */
export const RadialProgress: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const accent = CHARACTER_META[character]?.color || ctx.palette.primary;

  const verifiedNums = Array.isArray(props?.verifiedNumbers) ? (props.verifiedNumbers as Array<{ value?: number; raw?: string }>) : [];
  const firstPct = verifiedNums.find((v) => typeof v?.value === 'number' && v.value > 0 && v.value <= 100);
  const targetRatio = firstPct ? Number(firstPct.value) / 100 : 0.74;
  const centerWord = safeText(props?.centerLabel, 14, 'AVANCE');
  const p = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 18, stiffness: 90 } });
  const curRatio = targetRatio * p;
  const r1 = 148;
  const circ1 = 2 * Math.PI * r1;
  const r2 = 112;
  const circ2 = 2 * Math.PI * r2;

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
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >
        <ProceduralHeader ctx={ctx} title={title} showDataBadge />
        <div style={{ flex: 1, width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg viewBox="0 0 500 440" style={{ width: '100%', height: '100%', maxHeight: ctx.isVertical ? 760 : 500 }}>
            <circle cx={250} cy={220} r={r1} fill="none" stroke={ctx.palette.muted} strokeOpacity={0.2} strokeWidth={18} />
            <circle
              cx={250}
              cy={220}
              r={r1}
              fill="none"
              stroke={accent}
              strokeWidth={18}
              strokeLinecap="round"
              strokeDasharray={`${(circ1 * curRatio).toFixed(1)} ${circ1.toFixed(1)}`}
              transform="rotate(-90 250 220)"
            />
            <circle cx={250} cy={220} r={r2} fill="none" stroke={ctx.palette.muted} strokeOpacity={0.16} strokeWidth={10} />
            <circle
              cx={250}
              cy={220}
              r={r2}
              fill="none"
              stroke={ctx.palette.secondary}
              strokeWidth={10}
              strokeLinecap="round"
              strokeDasharray={`${(circ2 * curRatio * 0.85).toFixed(1)} ${circ2.toFixed(1)}`}
              transform="rotate(-90 250 220)"
            />
            <text
              x={250}
              y={230}
              textAnchor="middle"
              fill={ctx.palette.text}
              style={{ fontFamily: ctx.displayFont, fontSize: firstPct ? 56 : 38, fontWeight: 800 }}
            >
              {firstPct ? `${Math.round(Number(firstPct.value) * p)}%` : centerWord}
            </text>
          </svg>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/**
 * 8. LineChart: Progressive dual-trajectory SVG line chart with narrative curve labels
 * and explicit honest conceptual vs script-data labeling.
 */
export const LineChart: React.FC<MotionSceneProps> = ({
  themeColor,
  character,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ctx = useProceduralContext(themeColor, props);
  const accent = CHARACTER_META[character]?.color || ctx.palette.primary;
  const rawNodes = asNodes(props, []);
  const labelA = safeText(props?.seriesALabel ?? rawNodes[1]?.label, 20);
  const labelB = safeText(props?.seriesBLabel ?? rawNodes[0]?.label, 20);

  const seriesA = 'M 110 340 C 260 330 430 285 590 200 C 690 148 770 112 830 92';
  const seriesB = 'M 110 280 C 260 220 420 265 560 315 C 680 348 760 356 830 362';
  const prog = interpolate(frame, [4, Math.max(30, fps * 1.3)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const evoA = evolvePath(prog, seriesA);
  const evoB = evolvePath(prog, seriesB);
  const ptA = getPointAtLength(seriesA, getLength(seriesA) * prog) ?? { x: 110, y: 340 };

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
        <ProceduralHeader ctx={ctx} title={title} showDataBadge />
        <div style={{ flex: 1, width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg viewBox="0 0 920 450" style={{ width: '100%', height: '100%', maxHeight: ctx.isVertical ? 780 : 500 }}>
            <line x1={110} y1={80} x2={110} y2={380} stroke={ctx.palette.muted} strokeOpacity={0.45} strokeWidth={2.5} />
            <line x1={110} y1={380} x2={850} y2={380} stroke={ctx.palette.muted} strokeOpacity={0.45} strokeWidth={2.5} />
            <path
              d={seriesB}
              fill="none"
              stroke={ctx.palette.accent}
              strokeWidth={4}
              strokeDasharray={evoB.strokeDasharray}
              strokeDashoffset={evoB.strokeDashoffset}
              opacity={0.78}
            />
            <path
              d={seriesA}
              fill="none"
              stroke={accent}
              strokeWidth={6}
              strokeLinecap="round"
              strokeDasharray={evoA.strokeDasharray}
              strokeDashoffset={evoA.strokeDashoffset}
            />
            <circle cx={ptA.x} cy={ptA.y} r={10} fill={accent} />
            <circle cx={ptA.x} cy={ptA.y} r={20} fill={accent} opacity={0.22} />
            {labelA ? (
              <text x={820} y={76} textAnchor="end" fill={accent} opacity={prog} style={{ fontFamily: ctx.monoFont, fontSize: 17, fontWeight: 800 }}>
                {labelA}
              </text>
            ) : null}
            {labelB ? (
              <text x={820} y={344} textAnchor="end" fill={ctx.palette.accent} opacity={prog} style={{ fontFamily: ctx.monoFont, fontSize: 17, fontWeight: 700 }}>
                {labelB}
              </text>
            ) : null}
          </svg>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
