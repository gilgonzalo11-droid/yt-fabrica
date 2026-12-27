import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  BOTTOM_SAFE,
  DarkGridCanvas,
  FONT_DISPLAY,
  FONT_UI,
  SceneArtContext,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  fitFontSize,
  safeText,
  snappySpring,
} from './shared';

/**
 * Dual-mode contextual UI component:
 * - mode === 'timer': Ticking circular countdown ONLY when explicit duration/ruleMinutes is provided.
 * - mode === 'search': Typing search-bar UI posing the real narrative question to the viewer.
 */
export const SearchAndTimerCard: React.FC<MotionSceneProps> = ({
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
  const surfaceBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(13, 19, 29, 0.88)');
  const cardRadius = art.cardRadius ?? 20;
  const displayFont = art.displayFont ?? FONT_DISPLAY;

  const clauses = deriveClausesFromSpoken(props, title, 4, 72);
  const mode = String(props?.uiMode ?? 'search').toLowerCase() === 'timer' ? 'timer' : 'search';
  const ruleMinutes = Math.max(1, Math.min(60, Number(props?.ruleMinutes ?? 5)));
  const headline = safeText(
    title ?? props?.title ?? clauses[0],
    38,
    mode === 'timer' ? `BLOQUE DE ${ruleMinutes} MINUTOS` : 'LA PREGUNTA CLAVE'
  );
  const queryText = safeText(
    props?.queryText ?? title ?? clauses[0],
    64,
    '¿Qué está ocurriendo realmente aquí?'
  );
  const rawNodes = asNodes(props, []);
  const nodes = (
    rawNodes.length >= 2
      ? rawNodes.slice(0, 3)
      : clauses.slice(0, 3).map((cl, idx) => ({
          step: idx + 1,
          label: safeText(cl, 34),
          sublabel: cl.length > 34 ? safeText(cl, 74) : '',
        }))
  ).slice(0, 3);

  if (mode === 'timer') {
    const startSec = ruleMinutes * 60;
    const elapsedFake = Math.floor(
      interpolate(frame, [0, Math.max(30, durationInFrames)], [0, Math.min(28, Math.round((durationInFrames / fps) * 3))], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    );
    const remSec = Math.max(0, startSec - elapsedFake);
    const mm = String(Math.floor(remSec / 60)).padStart(2, '0');
    const ss = String(remSec % 60).padStart(2, '0');
    const ringPct = interpolate(frame, [0, Math.max(30, durationInFrames)], [0.08, 0.85], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    const circ = 2 * Math.PI * 138;

    return (
      <DarkGridCanvas accent={themeColor} gridSize={48}>
        <div
          style={{
            height: '100%',
            padding: `84px 80px ${BOTTOM_SAFE}px`,
            display: 'grid',
            gridTemplateColumns: '380px 1fr',
            gap: 48,
            alignItems: 'center',
            boxSizing: 'border-box',
          }}
        >
          <div style={{ position: 'relative', width: 340, height: 340, margin: '0 auto' }}>
            <svg width="340" height="340" viewBox="0 0 340 340">
              <circle cx="170" cy="170" r="138" fill={surfaceBg} stroke={isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.14)'} strokeWidth="14" />
              <circle
                cx="170"
                cy="170"
                r="138"
                fill="none"
                stroke={themeColor}
                strokeWidth="14"
                strokeLinecap="round"
                strokeDasharray={circ}
                strokeDashoffset={circ * (1 - ringPct)}
                transform="rotate(-90 170 170)"
              />
            </svg>
            <div
              style={{
                position: 'absolute',
                inset: 0,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <div style={{ fontSize: 16, fontWeight: 800, color: themeColor, letterSpacing: '0.14em' }}>
                CRONÓMETRO
              </div>
              <div style={{ fontFamily: FONT_DISPLAY, fontSize: 90, color: ink, lineHeight: 1.02 }}>
                {mm}:{ss}
              </div>
              <div style={{ fontSize: 16, fontWeight: 700, color: mutedInk, marginTop: 4 }}>
                {ruleMinutes} MINUTOS
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            <div style={{ fontFamily: displayFont, fontSize: fitFontSize(headline, 52, 920, 2, 34), fontWeight: 800, color: ink }}>{headline}</div>
            {nodes.map((n, i) => {
              const p = snappySpring(frame, fps, 8 + i * 8);
              return (
                <div
                  key={i}
                  style={{
                    borderRadius: cardRadius,
                    padding: '20px 26px',
                    background: surfaceBg,
                    border: `1.5px solid ${i === 0 ? themeColor + '88' : isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.12)'}`,
                    opacity: p,
                    transform: `translateX(${(1 - p) * 32}px)`,
                  }}
                >
                  <div style={{ fontSize: 24, fontWeight: 800, color: ink }}>{safeText(n.label, 42)}</div>
                  {n.sublabel && n.sublabel !== n.label ? (
                    <div style={{ fontSize: 18, fontWeight: 600, color: mutedInk, marginTop: 4 }}>{safeText(n.sublabel, 78)}</div>
                  ) : null}
                </div>
              );
            })}
          </div>
        </div>
      </DarkGridCanvas>
    );
  }

  const typeFrames = Math.max(18, Math.min(44, Math.round(durationInFrames * 0.42)));
  const typedLen = Math.min(queryText.length, Math.max(1, Math.ceil((frame / typeFrames) * queryText.length)));

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: `84px 110px ${BOTTOM_SAFE}px`,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          gap: 28,
          boxSizing: 'border-box',
        }}
      >
        <div style={{ fontSize: 16, fontWeight: 800, letterSpacing: '0.16em', color: themeColor }}>
          PREGUNTA CLAVE
        </div>

        <div
          style={{
            width: '100%',
            maxWidth: 1180,
            borderRadius: 999,
            padding: '22px 34px',
            background: surfaceBg,
            border: `2px solid ${themeColor}`,
            boxShadow: isLight ? '0 16px 36px rgba(15,23,42,0.10)' : `0 24px 56px rgba(0,0,0,0.62), 0 0 30px ${themeColor}28`,
            display: 'flex',
            alignItems: 'center',
            gap: 20,
          }}
        >
          <svg width="32" height="32" viewBox="0 0 24 24" fill="none">
            <circle cx="11" cy="11" r="7" stroke={themeColor} strokeWidth="2.6" />
            <path d="M16.5 16.5L21 21" stroke={themeColor} strokeWidth="2.6" strokeLinecap="round" />
          </svg>
          <div style={{ fontFamily: FONT_UI, fontSize: fitFontSize(queryText, 30, 1020, 1, 22), fontWeight: 700, color: ink, flex: 1 }}>
            {queryText.slice(0, typedLen)}
            {frame % 14 < 7 ? <span style={{ color: themeColor }}>|</span> : null}
          </div>
        </div>

        {nodes.length > 0 ? (
          <div
            style={{
              width: '100%',
              maxWidth: 1180,
              display: 'grid',
              gridTemplateColumns: `repeat(${nodes.length}, minmax(0, 1fr))`,
              gap: 20,
            }}
          >
            {nodes.map((n, i) => {
              const p = snappySpring(frame, fps, Math.min(48, typeFrames - 4) + i * 7);
              return (
                <div
                  key={i}
                  style={{
                    borderRadius: cardRadius,
                    padding: '22px 26px',
                    background: surfaceBg,
                    border: `1.5px solid ${i === 0 ? themeColor + '77' : isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.12)'}`,
                    opacity: p,
                    transform: `translateY(${(1 - p) * 24}px)`,
                  }}
                >
                  <div style={{ fontSize: 16, fontWeight: 800, color: themeColor, letterSpacing: '0.10em' }}>
                    CLAVE 0{i + 1}
                  </div>
                  <div style={{ fontSize: 23, fontWeight: 800, color: ink, marginTop: 6 }}>{safeText(n.label, 38)}</div>
                  {n.sublabel && n.sublabel !== n.label ? (
                    <div style={{ fontSize: 17, fontWeight: 600, color: mutedInk, marginTop: 6, lineHeight: 1.4 }}>
                      {safeText(n.sublabel, 78)}
                    </div>
                  ) : null}
                </div>
              );
            })}
          </div>
        ) : null}
      </div>
    </DarkGridCanvas>
  );
};
