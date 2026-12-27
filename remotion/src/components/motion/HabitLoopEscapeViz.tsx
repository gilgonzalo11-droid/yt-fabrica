import React from 'react';
import { evolvePath, getLength, getPointAtLength } from '@remotion/paths';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  SafeAreaFrame,
  SceneArtContext,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  fitFontSize,
  safeText,
  usePacingSpring,
  useThemeSpec,
} from './shared';

const LOOP_PATH =
  'M 480 280 C 480 125, 810 125, 810 280 C 810 435, 480 435, 480 280 Z';
const ESCAPE_PATH =
  'M 785 215 C 885 170, 995 160, 1135 125 C 1225 102, 1300 92, 1385 88';

/**
 * Powered by @remotion/paths (evolvePath + getPointAtLength):
 * A glowing spark orbits trapped inside a closed feedback loop until a
 * mint escape route evolves out of the circuit and diverts the trajectory cleanly.
 */
export const HabitLoopEscapeViz: React.FC<MotionSceneProps> = ({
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

  const spokenClauses = deriveClausesFromSpoken(props, title, 4, 48);
  const headline = safeText(title ?? props?.title ?? spokenClauses[0], 38, 'ROMPER EL PATRÓN');
  const nodes = asNodes(props, []);

  const loopLabel = safeText(
    props?.loopLabel ?? nodes[0]?.label ?? spokenClauses[0],
    26,
    'PATRÓN CERRADO'
  );
  const escapeLabel = safeText(
    props?.escapeLabel ?? nodes[1]?.label ?? spokenClauses[1] ?? spokenClauses[0],
    28,
    'NUEVA RESPUESTA'
  );
  const customCycle = Array.isArray(props?.cycleLabels) ? (props.cycleLabels as string[]) : [];
  const topStage = safeText(customCycle[0], 26, '01 SEÑAL → 02 REACCIÓN');
  const bottomStage = safeText(customCycle[1], 26, '03 RESPUESTA AUTOMÁTICA');
  const leftStage = safeText(customCycle[2], 20, '04 REFUERZO');
  const headFont = fitFontSize(headline, 52, 1320, 1, 34);

  const headP = usePacingSpring(2);
  const loopLen = React.useMemo(() => getLength(LOOP_PATH), []);
  const escLen = React.useMemo(() => getLength(ESCAPE_PATH), []);

  const loopDrawP = interpolate(frame, [2, 22], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const escapeStart = Math.max(28, Math.round(durationInFrames * 0.44));
  const escDrawP = interpolate(frame, [escapeStart, escapeStart + 28], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  const loopEv = evolvePath(loopDrawP, LOOP_PATH);
  const escEv = evolvePath(escDrawP, ESCAPE_PATH);

  const onEscape = frame >= escapeStart + 10;
  let sparkX = 480;
  let sparkY = 280;
  if (!onEscape) {
    const orbitProg = ((frame * 0.028) % 1) * loopLen;
    const pt = getPointAtLength(LOOP_PATH, orbitProg);
    if (pt) {
      sparkX = pt.x;
      sparkY = pt.y;
    }
  } else {
    const runP = interpolate(frame, [escapeStart + 10, Math.max(escapeStart + 42, durationInFrames - 12)], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.out(Easing.cubic),
    });
    const pt = getPointAtLength(ESCAPE_PATH, runP * escLen);
    if (pt) {
      sparkX = pt.x;
      sparkY = pt.y;
    }
  }

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ textAlign: 'center', opacity: headP }}>
          <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.16em', color: onEscape ? '#00C8A8' : '#D97706', marginBottom: 6 }}>
            {onEscape ? '● CIRCUITO REDIRIGIDO · NUEVA SALIDA' : '● CIRCUITO REPETITIVO · BUCLE ACTIVO'}
          </div>
          <div style={{ fontFamily: displayFont, fontSize: headFont, fontWeight: 800, color: ink }}>
            {headline}
          </div>
        </div>

        <svg width="1520" height="500" viewBox="0 0 1520 500">
          <path
            d={LOOP_PATH}
            fill="none"
            stroke="#FFD400"
            strokeWidth="8"
            strokeDasharray={loopEv.strokeDasharray}
            strokeDashoffset={loopEv.strokeDashoffset}
            opacity={onEscape ? 0.42 : 0.94}
            strokeLinecap="round"
          />

          {escDrawP > 0.01 ? (
            <>
              <path
                d={ESCAPE_PATH}
                fill="none"
                stroke="#00F5D4"
                strokeWidth="20"
                opacity="0.22"
                strokeDasharray={escEv.strokeDasharray}
                strokeDashoffset={escEv.strokeDashoffset}
                strokeLinecap="round"
              />
              <path
                d={ESCAPE_PATH}
                fill="none"
                stroke="#00F5D4"
                strokeWidth="8"
                strokeDasharray={escEv.strokeDasharray}
                strokeDashoffset={escEv.strokeDashoffset}
                strokeLinecap="round"
              />
            </>
          ) : null}

          <text x="645" y="102" textAnchor="middle" fill={isLight ? '#B45309' : '#FFD400'} fontFamily={FONT_MONO} fontSize="18" fontWeight="800">
            {topStage}
          </text>
          <text x="395" y="286" textAnchor="end" fill={mutedInk} fontFamily={FONT_MONO} fontSize="17" fontWeight="800">
            {leftStage}
          </text>
          <text x="645" y="458" textAnchor="middle" fill="#FF4D6D" fontFamily={FONT_MONO} fontSize="18" fontWeight="800">
            {bottomStage}
          </text>
          <text x="645" y="286" textAnchor="middle" fill={ink} opacity="0.82" fontFamily={theme.bodyFont} fontSize="22" fontWeight="700">
            {loopLabel}
          </text>

          {frame >= escapeStart && frame <= escapeStart + 18 ? (
            <g transform="translate(785, 215)">
              {[0, 45, 90, 135, 180, 225, 270, 315].map((deg) => {
                const sp = interpolate(frame, [escapeStart, escapeStart + 16], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
                const rad = (deg * Math.PI) / 180;
                const r1 = 10 + sp * 18;
                const r2 = 24 + sp * 46;
                return (
                  <line
                    key={deg}
                    x1={(Math.cos(rad) * r1).toFixed(1)}
                    y1={(Math.sin(rad) * r1).toFixed(1)}
                    x2={(Math.cos(rad) * r2).toFixed(1)}
                    y2={(Math.sin(rad) * r2).toFixed(1)}
                    stroke="#00F5D4"
                    strokeWidth="4"
                    strokeLinecap="round"
                    opacity={1 - sp}
                  />
                );
              })}
              <circle
                cx="0"
                cy="0"
                r={interpolate(frame, [escapeStart, escapeStart + 10], [28, 4], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })}
                fill="#FFFFFF"
                opacity={interpolate(frame, [escapeStart, escapeStart + 12], [0.95, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })}
              />
            </g>
          ) : null}

          <g opacity={escDrawP}>
            <rect
              x="1115"
              y="134"
              width="365"
              height="92"
              rx="16"
              fill={isLight ? '#FFFFFF' : 'rgba(0, 245, 212, 0.14)'}
              stroke="#00F5D4"
              strokeWidth="2.5"
            />
            <text x="1297" y="168" textAnchor="middle" fill={isLight ? '#0F766E' : '#00F5D4'} fontFamily={FONT_MONO} fontSize="16" fontWeight="800">
              PUNTO DE INFLEXIÓN
            </text>
            <text x="1297" y="202" textAnchor="middle" fill={ink} fontFamily={theme.bodyFont} fontSize="20" fontWeight="800">
              {escapeLabel}
            </text>
          </g>

          <circle cx={sparkX} cy={sparkY} r="24" fill={onEscape ? '#00F5D4' : '#FFD400'} opacity="0.28" />
          <circle cx={sparkX} cy={sparkY} r="11" fill="#FFFFFF" stroke={onEscape ? '#00F5D4' : '#FFD400'} strokeWidth="4" />
        </svg>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
