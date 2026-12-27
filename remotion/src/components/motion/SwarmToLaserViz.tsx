import React from 'react';
import { Easing, interpolate, random, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  type MotionSceneProps,
  explicitStr,
  resolveTransitionFrame,
  usePacingSpring,
  useThemeSpec,
  useVideoSeed,
} from './shared';

/**
 * Controlled Dynamic Visual Metaphor — Swarm to Laser ("Dispersión -> Foco"):
 * Syncs alignment to explicit `alignAtFrame` / `transitionAtFrame` / WordBoundary,
 * with explicit `beforeBadge`, `afterBadge`, and `targetLabel`.
 */
export const SwarmToLaserViz: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const videoSeed = useVideoSeed();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const headline = explicitStr(title ?? props?.title, strictNoDemo ? '' : 'DE DISPERSIÓN A FOCO', strictNoDemo);
  const beforeBadge = explicitStr(props?.beforeBadge, '● ATENCIÓN DISPERSA', false);
  const afterBadge = explicitStr(props?.afterBadge, '● DIRECCIÓN ÚNICA', false);
  const targetLabel = explicitStr(props?.targetLabel, 'OBJETIVO', false);
  const headP = usePacingSpring(2);

  const alignStart = resolveTransitionFrame(
    props,
    ['alignAtFrame', 'transitionAtFrame'],
    Math.max(18, Math.round(durationInFrames * 0.36)),
    fps,
    durationInFrames
  );
  const alignP = interpolate(frame, [alignStart, alignStart + 24], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  const laserGlow = interpolate(frame, [alignStart + 16, alignStart + 32], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const particles = React.useMemo(
    () =>
      Array.from({ length: 42 }, (_, i) => ({
        bx: 180 + random(`${videoSeed}-sw-x-${i}`) * 1020,
        by: 80 + random(`${videoSeed}-sw-y-${i}`) * 360,
        fx: 0.08 + random(`${videoSeed}-sw-fx-${i}`) * 0.14,
        fy: 0.07 + random(`${videoSeed}-sw-fy-${i}`) * 0.14,
        ampX: 35 + random(`${videoSeed}-sw-ax-${i}`) * 75,
        ampY: 28 + random(`${videoSeed}-sw-ay-${i}`) * 65,
        r: 4 + random(`${videoSeed}-sw-r-${i}`) * 5.5,
        phase: random(`${videoSeed}-sw-ph-${i}`) * Math.PI * 2,
      })),
    [videoSeed]
  );

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: '88px 96px 212px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div style={{ textAlign: 'center', opacity: headP }}>
          {(alignP > 0.55 ? afterBadge : beforeBadge) ? (
            <div
              style={{
                fontFamily: FONT_MONO,
                fontSize: 16,
                fontWeight: 700,
                letterSpacing: '0.18em',
                color: alignP > 0.55 ? '#00F5D4' : '#FFD400',
                marginBottom: 8,
              }}
            >
              {alignP > 0.55 ? afterBadge : beforeBadge}
            </div>
          ) : null}
          {headline ? (
            <div style={{ fontFamily: theme.displayFont, fontSize: 54, fontWeight: 800, color: '#FFFFFF' }}>
              {headline}
            </div>
          ) : null}
        </div>

        <svg width="1520" height="500" viewBox="0 0 1520 520">
          <defs>
            <linearGradient id="laserBeamGrad" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="#00F5D4" stopOpacity="0.15" />
              <stop offset="50%" stopColor="#00F5D4" stopOpacity="0.95" />
              <stop offset="100%" stopColor="#FFFFFF" stopOpacity="1" />
            </linearGradient>
          </defs>

          <g transform="translate(1340, 260)">
            <circle cx="0" cy="0" r={72 + laserGlow * 10} fill="none" stroke={laserGlow > 0.3 ? '#00F5D4' : 'rgba(255,255,255,0.18)'} strokeWidth="2.5" opacity={0.45 + laserGlow * 0.55} />
            <circle cx="0" cy="0" r="44" fill="none" stroke={laserGlow > 0.3 ? '#00F5D4' : 'rgba(255,255,255,0.28)'} strokeWidth="3" />
            <circle cx="0" cy="0" r="16" fill={laserGlow > 0.3 ? '#00F5D4' : '#64748B'} />
            {targetLabel ? (
              <text x="0" y="114" textAnchor="middle" fill="#E2E8F0" fontFamily={FONT_MONO} fontSize="16" fontWeight="700" letterSpacing="2">
                {targetLabel}
              </text>
            ) : null}
          </g>

          {laserGlow > 0.02 ? (
            <g opacity={laserGlow}>
              <line x1="160" y1="260" x2="1324" y2="260" stroke="#00F5D4" strokeWidth="22" opacity="0.24" strokeLinecap="round" />
              <line x1="160" y1="260" x2="1324" y2="260" stroke="url(#laserBeamGrad)" strokeWidth="7" strokeLinecap="round" />
            </g>
          ) : null}

          {particles.map((pt, i) => {
            const swarmX = pt.bx + Math.sin(frame * pt.fx + pt.phase) * pt.ampX;
            const swarmY = pt.by + Math.cos(frame * pt.fy + pt.phase) * pt.ampY;
            const lineX = 180 + (i / 41) * 1090;
            const lineY = 260;
            const cx = swarmX + (lineX - swarmX) * alignP;
            const cy = swarmY + (lineY - swarmY) * alignP;
            const col = alignP > 0.55 ? '#00F5D4' : i % 3 === 0 ? '#FF4D6D' : i % 3 === 1 ? '#9D4EDD' : '#FFD400';

            return (
              <circle
                key={i}
                cx={cx.toFixed(1)}
                cy={cy.toFixed(1)}
                r={(pt.r * (1 - alignP * 0.25)).toFixed(1)}
                fill={col}
                opacity={0.75 + alignP * 0.25}
              />
            );
          })}
        </svg>
      </div>
    </DarkGridCanvas>
  );
};
