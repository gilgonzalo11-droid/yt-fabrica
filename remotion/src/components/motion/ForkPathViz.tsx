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
 * Dynamic Visual Metaphor — Forking Paths ("Bifurcación de caminos"):
 * Advancing luminous line splits at a decision point into a descending spiral vs ascending path.
 */
export const ForkPathViz: React.FC<MotionSceneProps> = ({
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
  const surfaceBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(10, 14, 22, 0.78)');
  const cardRadius = art.cardRadius ?? 24;
  const displayFont = art.displayFont ?? theme.displayFont;

  const clauses = deriveClausesFromSpoken(props, title, 3, 36);
  const headline = safeText(title ?? props?.title ?? clauses[0], 38, 'DOS CAMINOS POSIBLES');
  const nodes = asNodes(props, []);
  const upLabel = safeText(props?.upPathLabel ?? nodes[0]?.label ?? clauses[0], 30, 'RUTA CONSTRUCTIVA').toUpperCase();
  const downLabel = safeText(props?.downPathLabel ?? nodes[1]?.label ?? clauses[1], 30, 'RUTA DE DESGASTE').toUpperCase();
  const headFont = fitFontSize(headline, 52, 1300, 1, 34);

  const headP = usePacingSpring(2);
  const totalAnim = Math.max(48, Math.round(durationInFrames * 0.72));
  const trunkP = interpolate(frame, [4, 24], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const splitP = interpolate(frame, [22, totalAnim], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  const camX = interpolate(splitP, [0.2, 1], [0, -52], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const camY = interpolate(splitP, [0.2, 1], [0, 30], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const camScale = interpolate(splitP, [0.2, 1], [1.0, 1.06], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  const trunkPath = 'M 100 300 L 520 300';
  const upStairsPath = 'M 520 300 L 660 300 L 660 245 L 820 245 L 820 190 L 990 190 L 990 135 L 1180 135 L 1180 82 L 1390 82';
  const downSpiralPath = 'M 520 300 C 660 305, 760 390, 900 395 C 980 398, 1020 345, 955 340 C 895 335, 915 445, 1140 468 L 1340 485';

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: `84px 90px ${BOTTOM_SAFE}px`,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          alignItems: 'center',
          boxSizing: 'border-box',
        }}
      >
        <div style={{ textAlign: 'center', opacity: headP }}>
          <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.16em', color: '#00C8A8', marginBottom: 8 }}>
            PUNTO DE BIFURCACIÓN
          </div>
          <div style={{ fontFamily: displayFont, fontSize: headFont, fontWeight: 800, color: ink }}>
            {headline}
          </div>
        </div>

        <div
          style={{
            width: 1520,
            height: 510,
            overflow: 'hidden',
            borderRadius: cardRadius,
            border: `1.5px solid ${isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.12)'}`,
            background: surfaceBg,
          }}
        >
          <svg
            width="1520"
            height="510"
            viewBox="0 0 1520 530"
            style={{
              transform: `translate(${camX.toFixed(1)}px, ${camY.toFixed(1)}px) scale(${camScale.toFixed(4)})`,
              transformOrigin: '60% 42%',
            }}
          >
            <path
              d={trunkPath}
              fill="none"
              stroke={isLight ? '#475569' : '#E2E8F0'}
              strokeWidth="7"
              strokeLinecap="round"
              strokeDasharray={460}
              strokeDashoffset={460 * (1 - trunkP)}
            />

            <path
              d={downSpiralPath}
              fill="none"
              stroke="#9D4EDD"
              strokeWidth="6"
              strokeLinecap="round"
              strokeDasharray={1250}
              strokeDashoffset={1250 * (1 - splitP)}
              opacity={0.78 - splitP * 0.25}
            />

            <path
              d={upStairsPath}
              fill="none"
              stroke="#00F5D4"
              strokeWidth="18"
              opacity="0.16"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeDasharray={1450}
              strokeDashoffset={1450 * (1 - splitP)}
            />
            <path
              d={upStairsPath}
              fill="none"
              stroke="#00C8A8"
              strokeWidth="7"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeDasharray={1450}
              strokeDashoffset={1450 * (1 - splitP)}
            />

            <circle cx="520" cy="300" r="18" fill="#FFD400" stroke="#070A0F" strokeWidth="5" />
            <text x="520" y="348" textAnchor="middle" fill={isLight ? '#B45309' : '#FFD400'} fontFamily={FONT_MONO} fontSize="16" fontWeight="800">
              DECISIÓN
            </text>

            <g opacity={interpolate(splitP, [0.45, 0.85], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })}>
              <rect x="940" y="24" width="490" height="48" rx="12" fill="rgba(0, 200, 168, 0.16)" stroke="#00C8A8" strokeWidth="1.5" />
              <text x="1185" y="54" textAnchor="middle" fill={isLight ? '#0F766E' : '#00F5D4'} fontFamily={FONT_MONO} fontSize="17" fontWeight="800">
                ▲ {upLabel}
              </text>
            </g>

            <g opacity={interpolate(splitP, [0.35, 0.75], [0, 0.9], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })}>
              <rect x="975" y="416" width="465" height="48" rx="12" fill="rgba(157, 78, 221, 0.16)" stroke="#9D4EDD" strokeWidth="1.5" />
              <text x="1208" y="446" textAnchor="middle" fill={isLight ? '#6D28D9' : '#DDD6FE'} fontFamily={FONT_MONO} fontSize="17" fontWeight="700">
                ▼ {downLabel}
              </text>
            </g>
          </svg>
        </div>
      </div>
    </DarkGridCanvas>
  );
};
