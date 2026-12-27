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
 * Tactile Adjustment Slider + Mode Toggle:
 * Smoothly shifts from high tension/resistance to balanced clarity,
 * driven entirely by narrative props without fabricated statistics.
 */
export const MentalSliderControl: React.FC<MotionSceneProps> = ({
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
  const mutedInk = art.muted ?? (isLight ? '#526071' : '#CBD5E1');
  const surfaceBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(13, 19, 29, 0.90)');
  const cardRadius = art.cardRadius ?? 22;
  const displayFont = art.displayFont ?? theme.displayFont;

  const clauses = deriveClausesFromSpoken(props, title, 3, 82);
  const headline = safeText(title ?? props?.title ?? clauses[0], 38, 'AJUSTE DE ENFOQUE');
  const rawNodes = asNodes(props, []);
  const cards =
    rawNodes.length >= 2
      ? rawNodes.slice(0, 2)
      : clauses.slice(0, 2).map((cl, idx) => ({
          step: idx + 1,
          label: safeText(cl, 36),
          sublabel: cl.length > 36 ? safeText(cl, 84) : '',
        }));

  const sliderLabel = safeText(props?.sliderLabel ?? title, 30, 'TENSIÓN INTERNA').toUpperCase();
  const offLabel = safeText(props?.offLabel, 20, 'REACTIVO').toUpperCase();
  const onLabel = safeText(props?.onLabel, 20, 'CONSCIENTE').toUpperCase();
  const verifiedMode = String(props?.dataMode || '').toLowerCase() === 'verified_script';
  const headFont = fitFontSize(headline, 50, 900, 1, 32);
  const headP = usePacingSpring(2);

  const slideEnd = Math.max(36, Math.round(durationInFrames * 0.56));
  const slideP = interpolate(frame, [10, slideEnd], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
  const pct = Math.round(88 - 74 * slideP);
  const isOptimal = pct <= 35;
  const barColor = pct > 60 ? '#FF4D6D' : pct > 35 ? '#D97706' : '#00C8A8';
  const toggleOn = slideP > 0.58;
  const levelLabel = pct > 60 ? 'ALTO' : pct > 35 ? 'MEDIO' : 'BAJO';

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: `84px 120px ${BOTTOM_SAFE}px`,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          gap: 28,
          boxSizing: 'border-box',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 20, opacity: headP }}>
          <div>
            <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.16em', color: barColor, marginBottom: 6 }}>
              CALIBRACIÓN · CAMBIO DE ESTADO
            </div>
            <div style={{ fontFamily: displayFont, fontSize: headFont, fontWeight: 800, color: ink }}>
              {headline}
            </div>
          </div>

          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 16,
              padding: '14px 22px',
              borderRadius: Math.max(12, cardRadius - 4),
              background: surfaceBg,
              border: `2px solid ${toggleOn ? '#00C8A8' : 'rgba(255,77,109,0.55)'}`,
              flexShrink: 0,
            }}
          >
            <span style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: toggleOn ? mutedInk : '#FF4D6D' }}>
              {offLabel}
            </span>
            <div
              style={{
                width: 82,
                height: 42,
                borderRadius: 999,
                padding: 5,
                backgroundColor: toggleOn ? '#00C8A8' : '#334155',
                display: 'flex',
                alignItems: 'center',
                justifyContent: toggleOn ? 'flex-end' : 'flex-start',
              }}
            >
              <div style={{ width: 32, height: 32, borderRadius: 999, backgroundColor: '#FFFFFF', boxShadow: '0 4px 10px rgba(0,0,0,0.35)' }} />
            </div>
            <span style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: toggleOn ? '#00C8A8' : mutedInk }}>
              {onLabel}
            </span>
          </div>
        </div>

        <div
          style={{
            borderRadius: cardRadius,
            padding: '36px 44px',
            background: surfaceBg,
            border: `2px solid ${barColor}77`,
            boxShadow: isLight ? '0 16px 36px rgba(15,23,42,0.10)' : `0 24px 56px rgba(0,0,0,0.62)`,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 24 }}>
            <div style={{ fontFamily: FONT_MONO, fontSize: 22, fontWeight: 800, letterSpacing: '0.10em', color: ink }}>
              {sliderLabel}
            </div>
            <div style={{ display: 'flex', alignItems: 'baseline', gap: 14 }}>
              <span style={{ fontFamily: FONT_MONO, fontSize: 17, fontWeight: 700, color: isOptimal ? '#00C8A8' : '#FF4D6D' }}>
                {isOptimal ? 'EQUILIBRIO' : 'ALTA CARGA'}
              </span>
              <span style={{ fontFamily: FONT_MONO, fontSize: verifiedMode ? 68 : 48, fontWeight: 800, color: barColor, lineHeight: 1 }}>
                {verifiedMode ? `${pct}%` : levelLabel}
              </span>
            </div>
          </div>

          <div style={{ position: 'relative', height: 28, borderRadius: 999, background: isLight ? 'rgba(24,32,44,0.12)' : 'rgba(255,255,255,0.12)' }}>
            <div
              style={{
                width: `${pct}%`,
                height: '100%',
                borderRadius: 999,
                background: `linear-gradient(90deg, ${barColor}88, ${barColor})`,
              }}
            />
            <div
              style={{
                position: 'absolute',
                left: `calc(${pct}% - 26px)`,
                top: -12,
                width: 52,
                height: 52,
                borderRadius: 999,
                backgroundColor: '#FFFFFF',
                border: `5px solid ${barColor}`,
                boxShadow: '0 8px 20px rgba(0,0,0,0.45)',
              }}
            />
          </div>
        </div>

        {cards.length > 0 ? (
          <div style={{ display: 'grid', gridTemplateColumns: `repeat(${cards.length}, 1fr)`, gap: 22 }}>
            {cards.map((n, i) => (
              <div
                key={i}
                style={{
                  padding: '20px 26px',
                  borderRadius: Math.max(12, cardRadius - 4),
                  background: surfaceBg,
                  border: `1.5px solid ${isLight ? 'rgba(24,32,44,0.12)' : 'rgba(255,255,255,0.12)'}`,
                }}
              >
                <div style={{ fontSize: 23, fontWeight: 800, color: ink, marginBottom: n.sublabel ? 6 : 0 }}>
                  {safeText(n.label, 40)}
                </div>
                {n.sublabel && n.sublabel !== n.label ? (
                  <div style={{ fontSize: 18, color: mutedInk, lineHeight: 1.4 }}>{safeText(n.sublabel, 86)}</div>
                ) : null}
              </div>
            ))}
          </div>
        ) : null}
      </div>
    </DarkGridCanvas>
  );
};
