import React from 'react';
import { noise2D } from '@remotion/noise';
import { evolvePath, getLength, getPointAtLength } from '@remotion/paths';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  SafeAreaFrame,
  type MotionSceneProps,
  asNodes,
  clampStr,
  explicitStr,
  fitFontSize,
  usePacingSpring,
  useThemeSpec,
  useVideoSeed,
} from './shared';

const TRAIL_PATH =
  'M 130 420 C 310 390, 390 240, 560 265 C 740 290, 810 140, 1020 170 C 1180 192, 1290 110, 1410 92';

/**
 * Narrative Skin — Topographic Expedition Map ("Vista de mapa topográfico"):
 * Built with @remotion/noise contour rings + @remotion/paths dotted journey route
 * across 5 numbered checkpoints while the camera glides to the unlocked waypoint.
 */
export const TopoJourneyMap: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const videoSeed = useVideoSeed();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const headline = explicitStr(title ?? props?.title, strictNoDemo ? '' : 'RECORRIDO', strictNoDemo);
  const nodes = asNodes(props, []).slice(0, 5);

  const headP = usePacingSpring(2);
  const trailLen = React.useMemo(() => getLength(TRAIL_PATH), []);
  const travelP = interpolate(frame, [8, Math.max(46, Math.round(durationInFrames * 0.72))], [0.15, 0.92], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  const trailEv = evolvePath(travelP, TRAIL_PATH);
  const curPt = getPointAtLength(TRAIL_PATH, travelP * trailLen) ?? { x: 130, y: 420 };

  // Subtle camera follow tracking curPt across the map
  const camX = interpolate(travelP, [0.15, 0.92], [45, -55]);
  const camY = interpolate(travelP, [0.15, 0.92], [-22, 26]);

  const wpFracs =
    nodes.length <= 2
      ? [0.18, 0.82]
      : nodes.length === 3
        ? [0.12, 0.50, 0.88]
        : nodes.length === 4
          ? [0.08, 0.36, 0.64, 0.92]
          : [0.05, 0.27, 0.50, 0.74, 0.95];
  const waypoints = nodes.map((nd, idx) => {
    const frac = wpFracs[idx] ?? 0.5;
    return {
      pt: getPointAtLength(TRAIL_PATH, frac * trailLen) ?? { x: 130 + idx * 300, y: 260 },
      label: clampStr(nd.label, '', 36),
      reached: travelP >= frac - 0.03,
    };
  });

  // Deterministic topographic contour ribbons via @remotion/noise
  const contours = React.useMemo(() => {
    return [0, 1, 2, 3, 4].map((band) => {
      const pts: string[] = [];
      for (let x = 0; x <= 1560; x += 65) {
        const y = 75 + band * 96 + noise2D(`${videoSeed}-topo-${band}`, x * 0.0022, band * 0.9) * 52;
        pts.push(`${x === 0 ? 'M' : 'L'} ${x} ${y.toFixed(1)}`);
      }
      return pts.join(' ');
    });
  }, [videoSeed]);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', opacity: headP }}>
          {headline ? (
            <div style={{ fontFamily: theme.displayFont, fontSize: fitFontSize(headline, 44, 1140, 2, 28), fontWeight: 800, color: '#FFFFFF' }}>
              {headline}
            </div>
          ) : <div />}
          <span style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.16em', color: '#00F5D4' }}>
            {nodes.length > 0 ? `RECORRIDO · ${nodes.length} HITOS` : 'RECORRIDO'}
          </span>
        </div>

        <div
          style={{
            flex: 1,
            borderRadius: 26,
            overflow: 'hidden',
            background: 'rgba(10, 15, 24, 0.88)',
            border: '1.5px solid rgba(255,255,255,0.12)',
          }}
        >
          <svg
            width="1560"
            height="520"
            viewBox="0 0 1560 520"
            style={{
              transform: `translate(${camX.toFixed(1)}px, ${camY.toFixed(1)}px) scale(1.06)`,
              transformOrigin: 'center center',
            }}
          >
            {/* Organic topographic contour lines */}
            {contours.map((d, i) => (
              <path key={i} d={d} fill="none" stroke="rgba(255,255,255,0.09)" strokeWidth="1.5" />
            ))}

            {/* Faint full dashed route */}
            <path d={TRAIL_PATH} fill="none" stroke="rgba(255,255,255,0.18)" strokeWidth="4" strokeDasharray="10 12" />

            {/* Live traveled glowing trail via @remotion/paths */}
            <path
              d={TRAIL_PATH}
              fill="none"
              stroke="#00F5D4"
              strokeWidth="6"
              strokeDasharray={trailEv.strokeDasharray}
              strokeDashoffset={trailEv.strokeDashoffset}
              strokeLinecap="round"
            />

            {/* Numbered Waypoints 1..5 */}
            {waypoints.map((wp, idx) => (
              <g key={idx} transform={`translate(${wp.pt.x.toFixed(1)}, ${wp.pt.y.toFixed(1)})`}>
                <circle r={wp.reached ? 22 : 16} fill={wp.reached ? '#00F5D4' : '#1E293B'} stroke="#070A0F" strokeWidth="4" />
                <text y="6" textAnchor="middle" fill={wp.reached ? '#070A0F' : '#94A3B8'} fontFamily={FONT_MONO} fontSize="16" fontWeight="800">
                  {idx + 1}
                </text>
                <text y={idx % 2 === 0 ? -32 : 44} textAnchor="middle" fill={wp.reached ? '#FFFFFF' : '#94A3B8'} fontFamily={theme.bodyFont} fontSize="18" fontWeight="700">
                  {wp.label}
                </text>
              </g>
            ))}

            {/* Moving Explorer Beacon */}
            <circle cx={curPt.x} cy={curPt.y} r="28" fill="#FFD60A" opacity="0.26" />
            <circle cx={curPt.x} cy={curPt.y} r="9" fill="#FFD60A" stroke="#FFFFFF" strokeWidth="3" />
          </svg>
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
