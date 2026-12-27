import React from 'react';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_BEBAS,
  FONT_MONO,
  MaskReveal,
  SafeAreaFrame,
  type MotionSceneProps,
  explicitStr,
  fitFontSize,
  useThemeSpec,
} from './shared';

/**
 * Emotional Documentary Visualization — Memento Mori 365-Day Time Grid:
 * Displays 365 dots (one full year). Within 2 seconds, 210+ "empiezo el lunes"
 * dots cascade off into dark gray/crimson, leaving only the glowing teal days left.
 */
export const MementoMoriDotsCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const headline = explicitStr(title ?? props?.title, strictNoDemo ? '' : 'TIEMPO ACUMULADO', strictNoDemo);
  const eyebrowLabel = explicitStr(props?.eyebrow, strictNoDemo ? '' : 'TIEMPO EN PUNTOS', strictNoDemo);
  const lostLabel = explicitStr(props?.lostLabel, 'UNIDADES DESGASTADAS', false);
  const remainingLabel = explicitStr(props?.remainingLabel, 'UNIDADES DISPONIBLES', false);
  const footerNote = explicitStr(props?.footerNote, '', strictNoDemo);
  const lostTarget = Math.max(60, Math.min(300, Number(props?.lostDays ?? 214)));
  const cascadeEnd = Math.round(fps * 2.1); // 2.1-second emotional cascade

  const extinguished = Math.floor(
    interpolate(frame, [6, cascadeEnd], [0, lostTarget], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.inOut(Easing.quad),
    })
  );
  const remaining = 365 - extinguished;

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
          <div>
            {eyebrowLabel ? (
              <MaskReveal delay={2}>
                <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, letterSpacing: '0.18em', color: '#FF4D6D', marginBottom: 6 }}>
                  {eyebrowLabel}
                </div>
              </MaskReveal>
            ) : null}
            {headline ? (
              <MaskReveal delay={5}>
                <div style={{ fontFamily: theme.displayFont, fontSize: fitFontSize(headline, 46, 980, 2, 28), fontWeight: 800, color: '#FFFFFF', lineHeight: 1.08 }}>
                  {headline}
                </div>
              </MaskReveal>
            ) : null}
          </div>

          <div style={{ display: 'flex', gap: 30, alignItems: 'baseline' }}>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontFamily: FONT_BEBAS, fontSize: 66, lineHeight: 0.9, color: '#FF4D6D' }}>
                -{extinguished}
              </div>
              <div style={{ fontFamily: FONT_MONO, fontSize: 16, color: '#94A3B8', letterSpacing: '0.14em' }}>
                {lostLabel}
              </div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontFamily: FONT_BEBAS, fontSize: 66, lineHeight: 0.9, color: '#00F5D4' }}>
                {remaining}
              </div>
              <div style={{ fontFamily: FONT_MONO, fontSize: 16, color: '#94A3B8', letterSpacing: '0.14em' }}>
                {remainingLabel}
              </div>
            </div>
          </div>
        </div>

        {/* 365 Dots arranged cleanly in 25 columns x 15 rows (365 exact dots) */}
        <div
          style={{
            padding: '26px 34px',
            borderRadius: 26,
            background: 'rgba(10, 14, 22, 0.92)',
            border: '1.5px solid rgba(255,255,255,0.11)',
            display: 'grid',
            gridTemplateColumns: 'repeat(25, 1fr)',
            gap: '12px 24px',
            width: '100%',
            justifyItems: 'center',
          }}
        >
          {Array.from({ length: 365 }, (_, idx) => {
            const isGone = idx < extinguished;
            const isWaveEdge = idx >= extinguished - 8 && idx < extinguished;
            return (
              <div
                key={idx}
                style={{
                  width: 17,
                  height: 17,
                  borderRadius: 99,
                  backgroundColor: isWaveEdge ? '#FF4D6D' : isGone ? 'rgba(148, 163, 184, 0.16)' : '#00F5D4',
                  boxShadow: isWaveEdge
                    ? '0 0 14px #FF4D6D'
                    : isGone
                      ? 'none'
                      : '0 0 8px rgba(0, 245, 212, 0.45)',
                  transform: isWaveEdge ? 'scale(1.25)' : isGone ? 'scale(0.75)' : 'scale(1)',
                }}
              />
            );
          })}
        </div>

        {footerNote ? (
          <div style={{ fontFamily: FONT_MONO, fontSize: 17, fontWeight: 700, color: '#E2E8F0' }}>
            {footerNote}
          </div>
        ) : null}
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
