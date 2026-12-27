import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  BOTTOM_SAFE,
  DarkGridCanvas,
  FONT_DISPLAY,
  SceneArtContext,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  fitFontSize,
  safeText,
  snappySpring,
} from './shared';

export const LiveDopamineLedger: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const art = React.useContext(SceneArtContext);

  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const mutedInk = art.muted ?? (isLight ? '#526071' : '#94A3B8');
  const surfaceBg = art.surface ?? (isLight ? '#FFFFFF' : '#0D131D');
  const cardBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(13,19,29,0.90)');
  const cardRadius = art.cardRadius ?? 18;
  const displayFont = art.displayFont ?? FONT_DISPLAY;

  const tone = String(props?.tone ?? 'neutral').toLowerCase();
  const isAlert = tone === 'alert' || props?.direction === 'down';
  const isUp = !isAlert;
  const clauses = deriveClausesFromSpoken(props, title, 3, 56);
  const header = safeText(
    title ?? props?.title ?? clauses[0],
    58,
    isAlert ? 'DESGASTE EMOCIONAL' : tone === 'rest' ? 'PAUSA Y RECUPERACIÓN' : 'DINÁMICA ACTIVA'
  );
  const telemetryLabel = safeText(
    props?.telemetryLabel,
    32,
    isAlert ? 'SEÑAL DE ALERTA' : tone === 'rest' ? 'RECUPERACIÓN' : 'MECANISMO ACTIVO'
  );
  const rawDrains = asNodes(props, []).slice(0, 4);
  const drains =
    rawDrains.length > 0
      ? rawDrains
      : clauses.slice(0, 3).map((cl, idx) => ({
          step: idx + 1,
          label: safeText(cl, 54),
          sublabel: '',
        }));

  const energy = Math.round(
    interpolate(
      frame,
      [0, Math.round(durationInFrames * 0.35), Math.round(durationInFrames * 0.8)],
      isUp ? [36, 68, 91] : [88, 56, 28],
      {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      }
    )
  );
  const barColor = isAlert ? '#9D4EDD' : tone === 'rest' ? '#00C8A8' : themeColor;
  const badgeColor = isAlert ? '#9D4EDD' : '#00C8A8';
  const headerPill = safeText(
    props?.headerPill,
    18,
    isAlert ? 'TENSIÓN ALTA' : tone === 'rest' ? 'MODO PAUSA' : 'ACTIVO'
  );
  const itemTags = isAlert
    ? ['SEÑAL 01', 'SEÑAL 02', 'SEÑAL 03', 'SEÑAL 04']
    : tone === 'rest'
    ? ['PAUSA', 'CALMA', 'CIERRE', 'ORDEN']
    : ['FASE 01', 'FASE 02', 'FASE 03', 'FASE 04'];
  const totalSegs = 20;
  const activeSegs = Math.max(1, Math.round((energy / 100) * totalSegs));
  const headFont = fitFontSize(header, 42, 1180, 2, 28);

  return (
    <DarkGridCanvas accent={isAlert ? '#9D4EDD' : themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: `84px 72px ${BOTTOM_SAFE + 10}px`,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          gap: 18,
          boxSizing: 'border-box',
        }}
      >
        <div
          style={{
            borderRadius: Math.max(14, cardRadius + 4),
            padding: '20px 28px',
            background: surfaceBg,
            border: `2px solid ${barColor}`,
            boxShadow: isLight ? '0 14px 32px rgba(15,23,42,0.10)' : `0 0 32px ${barColor}2B`,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 20,
          }}
        >
          <div style={{ minWidth: 0, flex: 1 }}>
            <div style={{ fontSize: 16, fontWeight: 800, color: barColor, letterSpacing: '0.12em', marginBottom: 4 }}>
              {telemetryLabel}
            </div>
            <div style={{ fontFamily: displayFont, fontSize: headFont, fontWeight: 800, color: ink, lineHeight: 1.12 }}>
              {header}
            </div>
          </div>
          <div
            style={{
              fontFamily: FONT_DISPLAY,
              fontSize: 34,
              color: barColor,
              lineHeight: 1,
              padding: '10px 22px',
              borderRadius: 14,
              background: `${barColor}1E`,
              border: `1.5px solid ${barColor}77`,
              whiteSpace: 'nowrap',
              flexShrink: 0,
            }}
          >
            {headerPill}
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 14, flex: 1, justifyContent: 'center' }}>
          {drains.map((d, i) => {
            const p = snappySpring(frame, fps, 10 + i * 12);
            return (
              <div
                key={i}
                style={{
                  borderRadius: cardRadius,
                  padding: '18px 26px',
                  background: cardBg,
                  border: `1.5px solid ${isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.14)'}`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 20,
                  opacity: p,
                  transform: `translateX(${(1 - p) * 48}px)`,
                }}
              >
                <div style={{ minWidth: 0, flex: 1 }}>
                  <div style={{ fontSize: 26, fontWeight: 800, color: ink, lineHeight: 1.22 }}>{d.label}</div>
                  {d.sublabel && d.sublabel !== d.label ? (
                    <div style={{ fontSize: 19, fontWeight: 600, color: mutedInk, marginTop: 4, lineHeight: 1.35 }}>
                      {d.sublabel}
                    </div>
                  ) : null}
                </div>
                <span
                  style={{
                    fontFamily: FONT_DISPLAY,
                    fontSize: 24,
                    letterSpacing: '0.06em',
                    color: badgeColor,
                    padding: '6px 16px',
                    borderRadius: 10,
                    background: `${badgeColor}20`,
                    whiteSpace: 'nowrap',
                    flexShrink: 0,
                  }}
                >
                  {typeof d.step === 'string' && d.step.trim().length > 1 && !/%/.test(d.step)
                    ? d.step.toUpperCase()
                    : itemTags[i % itemTags.length]}
                </span>
              </div>
            );
          })}
        </div>

        <div style={{ display: 'flex', gap: 8 }}>
          {Array.from({ length: totalSegs }).map((_, idx) => {
            const lit = idx < activeSegs;
            return (
              <div
                key={idx}
                style={{
                  flex: 1,
                  height: 18,
                  borderRadius: 6,
                  background: lit ? barColor : isLight ? 'rgba(24,32,44,0.12)' : 'rgba(255,255,255,0.10)',
                }}
              />
            );
          })}
        </div>
      </div>
    </DarkGridCanvas>
  );
};
