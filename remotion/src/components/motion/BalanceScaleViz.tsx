import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  BOTTOM_SAFE,
  DarkGridCanvas,
  FONT_MONO,
  type MotionSceneProps,
  asNodes,
  clampStr,
  explicitStr,
  fitFontSize,
  usePacingSpring,
  useThemeSpec,
} from './shared';

/**
 * Dynamic Visual Metaphor #3 — Physical Balance Scale ("Balanza física"):
 * SVG seesaw beam with real spring() inertia tilting decisively under weighted blocks
 * comparing immediate pleasure vs future cost (or friction vs system).
 */
export const BalanceScaleViz: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const tone = String(props?.tone ?? 'neutral').toLowerCase();
  const headline = explicitStr(title ?? props?.title, strictNoDemo ? '' : 'BALANCE DE DECISIÓN', strictNoDemo);
  const nodes = asNodes(props, []);

  const leftLabel = clampStr(props?.leftTitle ?? nodes[0]?.label, strictNoDemo ? '' : 'OPCIÓN A', 34).toUpperCase();
  const rightLabel = clampStr(props?.rightTitle ?? nodes[1]?.label, strictNoDemo ? '' : 'OPCIÓN B', 34).toUpperCase();
  const leftSub = clampStr(props?.leftSub ?? nodes[0]?.sublabel, '', 56);
  const rightSub = clampStr(props?.rightSub ?? nodes[1]?.sublabel, '', 56);

  const headP = usePacingSpring(2);
  // Real physical seesaw oscillation settling heavily to the right (or left on alert)
  const drop1 = spring({ frame: Math.max(0, frame - 8), fps, config: { damping: 10, stiffness: 85, mass: 1.4 } });
  const drop2 = spring({ frame: Math.max(0, frame - 26), fps, config: { damping: 9, stiffness: 78, mass: 1.7 } });
  const tiltDeg = -8 * drop1 + 21 * drop2; // first dips slightly left, then heavy future weight tips right!

  const rad = (tiltDeg * Math.PI) / 180;
  const cx = 740;
  const cy = 270;
  const halfLen = 400;
  const lx = cx - Math.cos(rad) * halfLen;
  const ly = cy - Math.sin(rad) * halfLen;
  const rx = cx + Math.cos(rad) * halfLen;
  const ry = cy + Math.sin(rad) * halfLen;

  const rightAccent = tone === 'positive' ? '#00F5D4' : '#FF4D6D';
  const leftAccent = '#FFD60A';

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
        {headline ? (
          <div style={{ textAlign: 'center', opacity: headP }}>
            <div style={{ fontFamily: theme.displayFont, fontSize: fitFontSize(headline, 48, 1320, 2, 28), fontWeight: 800, color: '#FFFFFF' }}>
              {headline}
            </div>
          </div>
        ) : <div />}

        <svg width="1480" height="520" viewBox="0 0 1480 560" style={{ maxHeight: '100%', width: '100%' }}>
          {/* Central Fulcrum Pedestal */}
          <polygon points="695,465 785,465 740,275" fill="#162133" stroke="rgba(255,255,255,0.22)" strokeWidth="2.5" />
          <rect x="615" y="465" width="250" height="16" rx="8" fill="#1E293B" />

          {/* Tilting Seesaw Beam */}
          <line x1={lx} y1={ly} x2={rx} y2={ry} stroke="#E2E8F0" strokeWidth="10" strokeLinecap="round" />
          <circle cx={cx} cy={cy} r="16" fill={themeColor} stroke="#070A0F" strokeWidth="4" />

          {/* Left Pan (Small immediate weight) */}
          <g transform={`translate(${lx.toFixed(1)}, ${ly.toFixed(1)})`}>
            <line x1="0" y1="0" x2="-68" y2="95" stroke="rgba(255,255,255,0.3)" strokeWidth="2.5" />
            <line x1="0" y1="0" x2="68" y2="95" stroke="rgba(255,255,255,0.3)" strokeWidth="2.5" />
            <rect x="-92" y="95" width="184" height="14" rx="7" fill={leftAccent} />
            <rect
              x="-44"
              y={95 - 52 * drop1}
              width="88"
              height={Math.max(4, 52 * drop1)}
              rx="10"
              fill="rgba(255, 214, 10, 0.22)"
              stroke={leftAccent}
              strokeWidth="2.5"
            />
            <text x="0" y="148" textAnchor="middle" fill={leftAccent} fontFamily={FONT_MONO} fontSize="18" fontWeight="800">
              {leftLabel}
            </text>
            <text x="0" y="176" textAnchor="middle" fill="#CBD5E1" fontFamily={theme.bodyFont} fontSize="17">
              {leftSub}
            </text>
          </g>

          {/* Right Pan (Heavy compound weight stack) */}
          <g transform={`translate(${rx.toFixed(1)}, ${ry.toFixed(1)})`}>
            <line x1="0" y1="0" x2="-78" y2="95" stroke="rgba(255,255,255,0.3)" strokeWidth="2.5" />
            <line x1="0" y1="0" x2="78" y2="95" stroke="rgba(255,255,255,0.3)" strokeWidth="2.5" />
            <rect x="-106" y="95" width="212" height="16" rx="8" fill={rightAccent} />
            {[0, 1, 2].map((b) => (
              <rect
                key={b}
                x={-72 + b * 8}
                y={95 - (b + 1) * 34 * drop2}
                width={144 - b * 16}
                height={Math.max(4, 30 * drop2)}
                rx="8"
                fill={`${rightAccent}33`}
                stroke={rightAccent}
                strokeWidth="2.5"
              />
            ))}
            <text x="0" y="148" textAnchor="middle" fill={rightAccent} fontFamily={FONT_MONO} fontSize="19" fontWeight="800">
              {rightLabel}
            </text>
            <text x="0" y="176" textAnchor="middle" fill="#FFFFFF" fontFamily={theme.bodyFont} fontSize="17" fontWeight="600">
              {rightSub}
            </text>
          </g>
        </svg>
      </div>
    </DarkGridCanvas>
  );
};
