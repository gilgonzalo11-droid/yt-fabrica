import React from 'react';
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

/**
 * Interactive 2x2 Quadrant Matrix:
 * Four quadrants contrasting friction/reactive patterns vs intentional high-value actions
 * where narrative concepts physically migrate across quadrants with glowing trails.
 */
export const Matrix2x2Card: React.FC<MotionSceneProps> = ({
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
  const surfaceBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(13, 19, 29, 0.88)');
  const borderCol = art.border ?? (isLight ? 'rgba(24,32,44,0.16)' : 'rgba(255,255,255,0.16)');
  const cardRadius = art.cardRadius ?? 24;
  const displayFont = art.displayFont ?? theme.displayFont;

  const spokenClauses = deriveClausesFromSpoken(props, title, 4, 32);
  const headline = safeText(title ?? props?.title ?? spokenClauses[0], 38, 'MATRIZ DE DECISIÓN');
  const nodes = asNodes(props, []);

  const chipTexts = [
    safeText(nodes[0]?.label ?? spokenClauses[0], 26, 'Patrón reactivo'),
    safeText(nodes[1]?.label ?? spokenClauses[1] ?? headline, 26, 'Cambio consciente'),
    safeText(nodes[2]?.label ?? spokenClauses[2], 26),
  ].filter(Boolean);

  const qRaw = (props?.quadrants ?? {}) as Record<string, string>;
  const qTopLeft = safeText(qRaw.topLeft, 28, 'DESGASTE SIN DIRECCIÓN');
  const qTopRight = safeText(qRaw.topRight, 28, '★ ZONA DE ALTO VALOR');
  const qBottomLeft = safeText(qRaw.bottomLeft, 28, '✕ FRICCIÓN · TRAMPA');
  const qBottomRight = safeText(qRaw.bottomRight, 28, 'ESTABILIDAD BASE');
  const axisSummary = safeText(props?.axisLabel, 38, 'REACCIÓN VS DECISIÓN CONSCIENTE');

  const headP = usePacingSpring(2);
  const headFont = fitFontSize(headline, 46, 1020, 1, 32);

  const moveEnd = Math.max(38, Math.round(durationInFrames * 0.62));
  const moveP1 = interpolate(frame, [14, moveEnd - 8], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  const moveP2 = interpolate(frame, [24, moveEnd], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });

  const baseSlots = [
    { fromX: 200, fromY: 340, toX: 200, toY: 340, p: 1, color: '#FF4D6D' },
    { fromX: 210, fromY: 150, toX: 930, toY: 125, p: moveP1, color: '#00F5D4' },
    { fromX: 250, fromY: 300, toX: 960, toY: 225, p: moveP2, color: '#FFD400' },
  ];
  const chips = chipTexts.map((label, idx) => ({
    label,
    ...baseSlots[idx % baseSlots.length],
  }));

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16, opacity: headP }}>
          <div style={{ fontFamily: displayFont, fontSize: headFont, fontWeight: 800, color: ink }}>
            {headline}
          </div>
          <span style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.14em', color: isLight ? '#0F766E' : '#00F5D4', flexShrink: 0 }}>
            {axisSummary}
          </span>
        </div>

        <div
          style={{
            flex: 1,
            position: 'relative',
            borderRadius: cardRadius,
            background: surfaceBg,
            border: `1.5px solid ${borderCol}`,
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              position: 'absolute',
              right: 0,
              top: 0,
              width: '50%',
              height: '50%',
              background: isLight ? 'rgba(0, 200, 168, 0.10)' : 'rgba(0, 245, 212, 0.08)',
              borderLeft: `2px solid ${borderCol}`,
              borderBottom: `2px solid ${borderCol}`,
            }}
          />
          <div
            style={{
              position: 'absolute',
              left: 0,
              bottom: 0,
              width: '50%',
              height: '50%',
              background: isLight ? 'rgba(255, 77, 109, 0.08)' : 'rgba(255, 77, 109, 0.07)',
              borderRight: `2px solid ${borderCol}`,
              borderTop: `2px solid ${borderCol}`,
            }}
          />

          <div style={{ position: 'absolute', top: 18, left: 26, fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, color: mutedInk }}>
            {qTopLeft}
          </div>
          <div style={{ position: 'absolute', top: 18, right: 26, fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: isLight ? '#0F766E' : '#00F5D4' }}>
            {qTopRight}
          </div>
          <div style={{ position: 'absolute', bottom: 18, left: 26, fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: '#FF4D6D' }}>
            {qBottomLeft}
          </div>
          <div style={{ position: 'absolute', bottom: 18, right: 26, fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, color: mutedInk }}>
            {qBottomRight}
          </div>

          <svg width="100%" height="100%" viewBox="0 0 1400 500" style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
            {chips.length >= 2 ? (
              <line x1="300" y1="175" x2="1010" y2="150" stroke="#00F5D4" strokeWidth="2.5" strokeDasharray="8 8" opacity={moveP1 * 0.65} />
            ) : null}
            {chips.length >= 3 ? (
              <line x1="340" y1="330" x2="1040" y2="250" stroke="#FFD400" strokeWidth="2.5" strokeDasharray="8 8" opacity={moveP2 * 0.65} />
            ) : null}
          </svg>

          {chips.map((c, idx) => {
            const x = c.fromX + (c.toX - c.fromX) * c.p;
            const y = c.fromY + (c.toY - c.fromY) * c.p;
            return (
              <div
                key={idx}
                style={{
                  position: 'absolute',
                  left: x,
                  top: y,
                  padding: '14px 26px',
                  borderRadius: 16,
                  background: isLight ? '#18202C' : 'rgba(10, 14, 22, 0.96)',
                  border: `2px solid ${c.color}`,
                  boxShadow: isLight
                    ? '0 12px 26px rgba(15, 23, 42, 0.22)'
                    : `0 14px 32px rgba(0,0,0,0.65), 0 0 20px ${c.color}44`,
                  fontSize: 22,
                  fontWeight: 800,
                  color: '#FFFFFF',
                  whiteSpace: 'nowrap',
                }}
              >
                <span style={{ color: c.color, marginRight: 10 }}>●</span>
                {c.label}
              </div>
            );
          })}
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
