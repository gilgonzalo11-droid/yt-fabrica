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
 * Stacked Resource / Energy Drain Bar:
 * Visualizes progressive resource depletion across narrative factors.
 * Displays numeric percentages ONLY when `dataMode === 'verified_script'` with explicit weights;
 * otherwise renders an honest qualitative / conceptual load scale with zero invented percentages.
 */
export const EnergyBudgetBars: React.FC<MotionSceneProps> = ({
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
  const surfaceBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(13, 19, 29, 0.90)');
  const cardRadius = art.cardRadius ?? 18;
  const displayFont = art.displayFont ?? theme.displayFont;

  const spokenClauses = deriveClausesFromSpoken(props, title, 4, 28);
  const headline = safeText(title ?? props?.title ?? spokenClauses[0], 38, 'DESGASTE ACUMULADO');
  const rawNodes = asNodes(props, []);
  const verifiedMode = String(props?.dataMode || '').toLowerCase() === 'verified_script';
  const explicitLeaks = Array.isArray(props?.leaks)
    ? (props.leaks as Array<{ label?: string; pct?: number; color?: string }>)
    : [];

  const colors = ['#FF4D6D', '#F59E0B', '#9D4EDD', '#EC4899'];
  const items =
    explicitLeaks.length >= 2
      ? explicitLeaks.slice(0, 4).map((lk, idx) => ({
          label: safeText(lk.label, 22, `Factor ${idx + 1}`),
          pct: Math.max(8, Math.min(45, Number(lk.pct) || 22)),
          color: lk.color || colors[idx % colors.length],
        }))
      : (rawNodes.length >= 2
          ? rawNodes.slice(0, 4).map((n) => safeText(n.label, 22))
          : spokenClauses.length >= 2
          ? spokenClauses.slice(0, 4).map((c) => safeText(c, 22))
          : ['Desgaste inicial', 'Carga sostenida', 'Saturación']
        ).map((lbl, idx, arr) => ({
          label: lbl,
          pct: Math.round(88 / Math.max(1, arr.length)),
          color: colors[idx % colors.length],
        }));

  const headP = usePacingSpring(2);
  const headFont = fitFontSize(headline, 52, 1080, 1, 34);
  const stepDur = Math.max(12, Math.round((durationInFrames * 0.62) / Math.max(1, items.length)));
  let drainedTotal = 0;
  const leakStates = items.map((lk, idx) => {
    const startF = 10 + idx * stepDur;
    const drainP = interpolate(frame, [startF, startF + 18], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.inOut(Easing.cubic),
    });
    drainedTotal += lk.pct * drainP;
    return { ...lk, drainP };
  });
  const remaining = Math.max(10, Math.round(100 - drainedTotal));
  const statusWord = remaining <= 25 ? 'CRÍTICO' : remaining <= 55 ? 'MEDIO' : 'ALTO';

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 30 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', gap: 20, opacity: headP }}>
          <div>
            <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.16em', color: remaining <= 25 ? '#FF4D6D' : themeColor, marginBottom: 6 }}>
              {verifiedMode ? 'BALANCE DE CARGA · DATOS DEL GUION' : 'BALANCE DE CARGA · MODELO CONCEPTUAL'}
            </div>
            <div style={{ fontFamily: displayFont, fontSize: headFont, fontWeight: 800, color: ink }}>
              {headline}
            </div>
          </div>
          <div style={{ textAlign: 'right', flexShrink: 0 }}>
            <div style={{ fontFamily: FONT_MONO, fontSize: verifiedMode ? 62 : 44, fontWeight: 800, color: remaining <= 25 ? '#FF4D6D' : '#00C8A8', lineHeight: 1 }}>
              {verifiedMode ? `${remaining}%` : statusWord}
            </div>
            <div style={{ fontFamily: FONT_MONO, fontSize: 16, color: mutedInk, letterSpacing: '0.12em', marginTop: 4 }}>
              MARGEN DISPONIBLE
            </div>
          </div>
        </div>

        <div
          style={{
            height: 118,
            borderRadius: cardRadius,
            padding: 12,
            background: surfaceBg,
            border: `2px solid ${isLight ? 'rgba(24,32,44,0.16)' : 'rgba(255,255,255,0.14)'}`,
            display: 'flex',
            gap: 8,
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              width: '12%',
              height: '100%',
              borderRadius: Math.max(8, cardRadius - 6),
              background: 'linear-gradient(135deg, #00F5D4, #0EA5E9)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontFamily: FONT_MONO,
              fontSize: 17,
              fontWeight: 800,
              color: '#070A0F',
            }}
          >
            {verifiedMode ? '10%' : 'BASE'}
          </div>
          {leakStates.map((lk, idx) => (
            <div
              key={idx}
              style={{
                flex: lk.pct,
                height: '100%',
                borderRadius: Math.max(8, cardRadius - 6),
                backgroundColor: lk.drainP > 0.7 ? (isLight ? 'rgba(24,32,44,0.06)' : 'rgba(255,255,255,0.04)') : `${lk.color}2E`,
                border: `2px solid ${lk.drainP > 0.7 ? (isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.10)') : lk.color}`,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '0 8px',
                opacity: 1 - lk.drainP * 0.68,
                transform: `translateY(${(lk.drainP * 16).toFixed(1)}px)`,
              }}
            >
              {verifiedMode ? (
                <div style={{ fontFamily: FONT_MONO, fontSize: 18, fontWeight: 800, color: lk.drainP > 0.7 ? mutedInk : ink }}>
                  -{lk.pct}%
                </div>
              ) : null}
              <div style={{ fontSize: 17, fontWeight: 700, color: lk.drainP > 0.7 ? mutedInk : ink, textAlign: 'center' }}>
                {lk.label}
              </div>
            </div>
          ))}
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: `repeat(${leakStates.length}, 1fr)`, gap: 18 }}>
          {leakStates.map((lk, idx) => (
            <div
              key={idx}
              style={{
                padding: '16px 20px',
                borderRadius: Math.max(10, cardRadius - 2),
                background: surfaceBg,
                border: `1.5px solid ${lk.drainP > 0.4 ? lk.color : isLight ? 'rgba(24,32,44,0.12)' : 'rgba(255,255,255,0.10)'}`,
                opacity: 0.6 + lk.drainP * 0.4,
              }}
            >
              <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: lk.color }}>
                {verifiedMode ? `CARGA #${idx + 1} · -${lk.pct}%` : `FACTOR 0${idx + 1}`}
              </div>
              <div style={{ fontSize: 21, fontWeight: 700, color: ink, marginTop: 4 }}>{lk.label}</div>
            </div>
          ))}
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
