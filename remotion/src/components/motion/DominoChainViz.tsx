import React from 'react';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  BOTTOM_SAFE,
  DarkGridCanvas,
  FONT_MONO,
  SceneArtContext,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  fitFontSize,
  safeText,
  usePacingSpring,
  useThemeSpec,
} from './shared';

/**
 * Dynamic Visual Metaphor — Slow-Motion Domino Chain ("Efecto dominó / reacción en cadena"):
 * Cascading domino blocks tip sequentially with impact ripples to illustrate real cause-and-effect.
 */
export const DominoChainViz: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const art = React.useContext(SceneArtContext);

  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const mutedInk = art.muted ?? (isLight ? '#526071' : '#94A3B8');
  const displayFont = art.displayFont ?? theme.displayFont;

  const tone = String(props?.tone ?? 'neutral').toLowerCase();
  const accent = tone === 'alert' ? '#FF4D6D' : themeColor;
  const spokenClauses = deriveClausesFromSpoken(props, title, 5, 24);
  const headline = safeText(title ?? props?.title ?? spokenClauses[0], 38, 'REACCIÓN EN CADENA');
  const nodes = asNodes(props, []);

  const derivedLabels =
    nodes.length >= 2
      ? nodes.slice(0, 5).map((n) => safeText(n.label, 22))
      : spokenClauses.slice(0, 5).map((c) => safeText(c, 22));

  const labels = (
    derivedLabels.length >= 3
      ? derivedLabels
      : derivedLabels.length === 2
      ? [derivedLabels[0], derivedLabels[1], 'Efecto final']
      : ['Causa', 'Reacción', 'Consecuencia']
  ).slice(0, 5);

  const count = labels.length;
  const spacing = count <= 3 ? 270 : count === 4 ? 235 : 210;
  const startX = 720 - ((count - 1) * spacing) / 2;

  const headP = usePacingSpring(2);
  const headFont = fitFontSize(headline, 54, 1280, 1, 34);
  const stepGap = Math.max(10, Math.round((durationInFrames * 0.52) / Math.max(1, count)));

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: `84px 96px ${BOTTOM_SAFE}px`,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          alignItems: 'center',
          boxSizing: 'border-box',
        }}
      >
        <div style={{ textAlign: 'center', opacity: headP }}>
          <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.18em', color: accent, marginBottom: 8 }}>
            REACCIÓN EN CADENA
          </div>
          <div style={{ fontFamily: displayFont, fontSize: headFont, fontWeight: 800, color: ink, lineHeight: 1.05 }}>
            {headline}
          </div>
        </div>

        <svg width="1440" height="490" viewBox="0 0 1440 490">
          <line
            x1="120"
            y1="402"
            x2="1320"
            y2="402"
            stroke={isLight ? 'rgba(24,32,44,0.22)' : 'rgba(255,255,255,0.22)'}
            strokeWidth="3"
            strokeLinecap="round"
          />

          {labels.map((lbl, idx) => {
            const startF = 12 + idx * stepGap;
            const maxAngle = idx === count - 1 ? 74 : 62;
            const angle = interpolate(frame, [startF, startF + 26], [0, maxAngle], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: Easing.in(Easing.quad),
            });
            const cx = startX + idx * spacing;
            const cy = 400;
            const hit = angle > 20;
            const rippleR = interpolate(frame, [startF + 14, startF + 38], [8, 72], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            const rippleOp = interpolate(frame, [startF + 14, startF + 38], [0.75, 0], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            const blkColor = idx === 0 ? '#FFD400' : idx === count - 1 ? '#00F5D4' : accent;

            return (
              <g key={idx}>
                {rippleOp > 0.02 ? (
                  <ellipse
                    cx={cx + 68}
                    cy={402}
                    rx={rippleR}
                    ry={rippleR * 0.25}
                    fill="none"
                    stroke={blkColor}
                    strokeWidth="2.5"
                    opacity={rippleOp}
                  />
                ) : null}

                <g transform={`rotate(${angle.toFixed(2)} ${cx + 28} ${cy})`}>
                  <rect
                    x={cx - 28}
                    y={cy - 245}
                    width={56}
                    height={245}
                    rx={12}
                    fill={hit ? (isLight ? '#1E293B' : '#122031') : isLight ? '#FFFFFF' : '#0D131D'}
                    stroke={hit ? blkColor : isLight ? 'rgba(24,32,44,0.28)' : 'rgba(255,255,255,0.28)'}
                    strokeWidth={hit ? 3.5 : 2}
                  />
                  <circle cx={cx} cy={cy - 198} r={9} fill={blkColor} opacity={hit ? 1 : 0.5} />
                  <line
                    x1={cx - 16}
                    y1={cy - 122}
                    x2={cx + 16}
                    y2={cy - 122}
                    stroke={isLight && !hit ? 'rgba(24,32,44,0.22)' : 'rgba(255,255,255,0.24)'}
                    strokeWidth="2"
                  />
                  <text
                    x={cx}
                    y={cy - 52}
                    textAnchor="middle"
                    fill={hit || !isLight ? '#FFFFFF' : '#18202C'}
                    fontFamily={FONT_MONO}
                    fontSize="24"
                    fontWeight="800"
                  >
                    0{idx + 1}
                  </text>
                </g>

                <text
                  x={cx}
                  y={448}
                  textAnchor="middle"
                  fill={hit ? ink : mutedInk}
                  fontFamily={theme.bodyFont}
                  fontSize="20"
                  fontWeight={hit ? '700' : '600'}
                >
                  {safeText(lbl, 22, `Fase ${idx + 1}`)}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </DarkGridCanvas>
  );
};
