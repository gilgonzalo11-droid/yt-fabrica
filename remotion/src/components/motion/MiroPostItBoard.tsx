import React from 'react';
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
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
  seededSpread,
  usePacingConfig,
  usePacingSpring,
  useThemeSpec,
  useVideoSeed,
} from './shared';

/**
 * Miro-Style Sticky Note Canvas:
 * Dotted visual board with sticky notes in Reinicia's signature Trio palette
 * (#FFD400, #9D4EDD, #00F5D4) connected by dashed bezier paths with smooth camera gliding.
 */
export const MiroPostItBoard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const art = React.useContext(SceneArtContext);
  const { springConfig } = usePacingConfig();
  const videoSeed = useVideoSeed();

  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const surfaceBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(12, 17, 26, 0.78)');
  const borderCol = art.border ?? (isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.12)');
  const cardRadius = art.cardRadius ?? 22;
  const displayFont = art.displayFont ?? theme.displayFont;

  const spokenClauses = deriveClausesFromSpoken(props, title, 4, 78);
  const headline = safeText(title ?? props?.title ?? spokenClauses[0], 38, 'MAPA DE IDEAS');
  const rawNodes = asNodes(props, []);

  const derived =
    rawNodes.length >= 2
      ? rawNodes.slice(0, 3)
      : spokenClauses.slice(0, 3).map((cl, idx) => ({
          step: idx + 1,
          label: safeText(cl, 34),
          sublabel: cl.length > 34 ? safeText(cl, 80) : '',
        }));

  const nodes =
    derived.length > 0
      ? derived
      : [{ step: 1, label: safeText(headline, 34, 'Idea clave'), sublabel: '' }];

  const customTags = Array.isArray(props?.noteTags) ? (props.noteTags as string[]) : [];
  const headFont = fitFontSize(headline, 46, 1080, 1, 32);

  const headP = usePacingSpring(2);
  const panP = interpolate(frame, [10, Math.max(48, durationInFrames - 16)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.sin),
  });
  const camX = nodes.length >= 3 ? interpolate(panP, [0, 0.5, 1], [68, 0, -68]) : interpolate(panP, [0, 1], [24, -24]);
  const camY = interpolate(panP, [0, 0.5, 1], [14, -10, 10]);
  const camScale = interpolate(panP, [0, 0.5, 1], [1.03, 1.06, 1.03]);

  const basePositions =
    nodes.length === 1
      ? [{ x: 600, y: 140 }]
      : nodes.length === 2
      ? [
          { x: 280, y: 125 },
          { x: 880, y: 175 },
        ]
      : [
          { x: 110, y: 110 },
          { x: 590, y: 190 },
          { x: 1070, y: 105 },
        ];

  const notesMeta = [
    { bg: '#FEF08A', ink: '#1C1917', tag: safeText(customTags[0], 24, 'NOTA 01 · CLAVE'), border: '#EAB308' },
    { bg: '#DDD6FE', ink: '#1E1B4B', tag: safeText(customTags[1], 24, 'NOTA 02 · CONEXIÓN'), border: '#9D4EDD' },
    { bg: '#99F6E4', ink: '#042F2E', tag: safeText(customTags[2], 24, 'NOTA 03 · RESOLUCIÓN'), border: '#00F5D4' },
  ];

  return (
    <DarkGridCanvas accent={themeColor} gridSize={36}>
      <div
        style={{
          height: '100%',
          padding: `84px 72px ${BOTTOM_SAFE}px`,
          display: 'flex',
          flexDirection: 'column',
          gap: 18,
          boxSizing: 'border-box',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16, opacity: headP }}>
          <div style={{ fontFamily: displayFont, fontSize: headFont, fontWeight: 800, color: ink }}>
            {headline}
          </div>
          <span
            style={{
              fontFamily: FONT_MONO,
              fontSize: 16,
              fontWeight: 700,
              letterSpacing: '0.14em',
              color: isLight ? ink : themeColor,
              padding: '6px 16px',
              borderRadius: 999,
              border: `1.5px solid ${themeColor}66`,
              background: `${themeColor}14`,
              flexShrink: 0,
            }}
          >
            PIZARRA DE IDEAS · {nodes.length}
          </span>
        </div>

        <div
          style={{
            flex: 1,
            position: 'relative',
            borderRadius: cardRadius,
            overflow: 'hidden',
            background: surfaceBg,
            border: `1.5px solid ${borderCol}`,
          }}
        >
          <div
            style={{
              position: 'absolute',
              inset: 0,
              transform: `translate(${camX.toFixed(1)}px, ${camY.toFixed(1)}px) scale(${camScale.toFixed(4)})`,
              transformOrigin: 'center center',
            }}
          >
            <svg width="1600" height="600" viewBox="0 0 1600 600" style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
              {nodes.length >= 2 ? (
                <path
                  d={nodes.length === 2 ? 'M 655 265 C 745 265, 785 315, 878 315' : 'M 480 245 C 530 245, 540 305, 588 305'}
                  fill="none"
                  stroke="#FFD400"
                  strokeWidth="4"
                  strokeDasharray="10 10"
                  opacity="0.82"
                />
              ) : null}
              {nodes.length >= 3 ? (
                <path
                  d="M 960 315 C 1015 315, 1020 225, 1068 225"
                  fill="none"
                  stroke="#00F5D4"
                  strokeWidth="4"
                  strokeDasharray="10 10"
                  opacity="0.82"
                />
              ) : null}
            </svg>

            {nodes.map((node, idx) => {
              const nm = notesMeta[idx % notesMeta.length];
              const pos = basePositions[idx];
              const p = spring({ frame: Math.max(0, frame - (6 + idx * 10)), fps, config: springConfig });
              const tilt = seededSpread(videoSeed, `miro-note-${idx}`, 2.8);
              const slice = 1 / Math.max(1, nodes.length);
              const isSpotlight = panP >= idx * slice && (idx === nodes.length - 1 || panP < (idx + 1) * slice);

              return (
                <div
                  key={idx}
                  style={{
                    position: 'absolute',
                    left: pos.x,
                    top: pos.y,
                    width: 380,
                    minHeight: 280,
                    padding: '28px 30px',
                    borderRadius: 12,
                    backgroundColor: nm.bg,
                    color: nm.ink,
                    borderTop: `8px solid ${nm.border}`,
                    boxShadow: isSpotlight
                      ? `0 24px 52px rgba(0,0,0,0.42), 0 0 28px ${nm.border}55`
                      : '0 16px 34px rgba(0,0,0,0.28)',
                    transform: `rotate(${tilt.toFixed(2)}deg) scale(${(p * (isSpotlight ? 1.04 : 0.96)).toFixed(3)})`,
                    opacity: p * (isSpotlight ? 1 : 0.86),
                  }}
                >
                  <div
                    style={{
                      fontFamily: FONT_MONO,
                      fontSize: 16,
                      fontWeight: 800,
                      letterSpacing: '0.12em',
                      opacity: 0.78,
                      marginBottom: 12,
                    }}
                  >
                    {nm.tag}
                  </div>
                  <div style={{ fontSize: 28, fontWeight: 800, lineHeight: 1.18, marginBottom: 12 }}>
                    {safeText(node.label, 38, `Nota ${idx + 1}`)}
                  </div>
                  {node.sublabel && node.sublabel !== node.label ? (
                    <div style={{ fontSize: 19, fontWeight: 500, lineHeight: 1.4, opacity: 0.88 }}>
                      {safeText(node.sublabel, 84)}
                    </div>
                  ) : null}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </DarkGridCanvas>
  );
};
