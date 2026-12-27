import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import {
  BOTTOM_SAFE,
  DarkGridCanvas,
  FONT_DISPLAY,
  SceneArtContext,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  safeText,
  snappySpring,
} from './shared';

export const InternalChatUI: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const art = React.useContext(SceneArtContext);

  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const mutedInk = art.muted ?? (isLight ? '#526071' : '#CBD5E1');
  const surfaceBg = art.surface ?? (isLight ? '#FFFFFF' : '#0D131D');
  const cardRadius = art.cardRadius ?? 26;
  const displayFont = art.displayFont ?? FONT_DISPLAY;

  const tone = String(props?.tone ?? 'alert').toLowerCase();
  const isAlert = tone === 'alert';
  const defaultStatus =
    tone === 'positive'
      ? '● CAMBIO DE ENFOQUE'
      : tone === 'rest'
      ? '● PAUSA'
      : tone === 'neutral'
      ? '● ANÁLISIS'
      : '● TENSIÓN INTERNA';
  const defaultStamp =
    tone === 'positive'
      ? '[CLARIDAD]'
      : tone === 'rest'
      ? '[CIERRE]'
      : tone === 'neutral'
      ? '[HALLAZGO]'
      : '[CONFLICTO]';

  const clauses = deriveClausesFromSpoken(props, title, 3, 76);
  const header = safeText(title ?? props?.title ?? clauses[0], 34, 'DIÁLOGO INTERNO');
  const statusLabel = safeText(props?.statusLabel, 26, defaultStatus);
  const stampText = safeText(props?.stamp, 24, defaultStamp);
  const stampColor = isAlert ? '#D97706' : tone === 'positive' ? '#00C8A8' : '#9D4EDD';

  const rawNodes = asNodes(props, []);
  const msgs = (
    rawNodes.length >= 2
      ? rawNodes.slice(0, 3)
      : clauses.slice(0, 3).map((cl, idx) => ({
          step: idx === 0 ? 'VOZ 01' : idx === 1 ? 'VOZ 02' : 'RESPUESTA',
          label: safeText(cl, 44),
          sublabel: cl.length > 44 ? safeText(cl, 84) : '',
        }))
  ).slice(0, 3);

  const typingVisible = frame < 20;
  const stampP = snappySpring(frame, fps, 56);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: `84px 84px ${BOTTOM_SAFE}px`,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          boxSizing: 'border-box',
        }}
      >
        <div
          style={{
            width: '100%',
            maxWidth: 1320,
            borderRadius: cardRadius,
            background: surfaceBg,
            border: `1.5px solid ${isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.12)'}`,
            boxShadow: isLight ? '0 20px 46px rgba(15,23,42,0.12)' : '0 28px 72px rgba(0,0,0,0.65)',
            padding: '28px 32px',
            position: 'relative',
          }}
        >
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              borderBottom: `1px solid ${isLight ? 'rgba(24,32,44,0.12)' : 'rgba(255,255,255,0.10)'}`,
              paddingBottom: 14,
              marginBottom: 22,
            }}
          >
            <span style={{ fontFamily: displayFont, fontSize: 38, fontWeight: 800, color: ink }}>{header}</span>
            <span style={{ fontSize: 16, fontWeight: 700, color: stampColor }}>{statusLabel}</span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            {typingVisible ? (
              <div
                style={{
                  alignSelf: 'flex-start',
                  padding: '12px 20px',
                  borderRadius: '20px 20px 20px 6px',
                  background: '#9D4EDD22',
                  border: '1.5px solid #9D4EDD',
                  display: 'flex',
                  gap: 6,
                }}
              >
                {[0, 1, 2].map((d) => (
                  <span
                    key={d}
                    style={{
                      width: 9,
                      height: 9,
                      borderRadius: 5,
                      background: '#C77DFF',
                      opacity: 0.4 + 0.6 * Math.abs(Math.sin((frame + d * 5) / 6)),
                    }}
                  />
                ))}
              </div>
            ) : null}

            {msgs.map((m, idx) => {
              const stepStr = String(m.step || '').toUpperCase();
              const isLeft = idx % 2 === 0 || stepStr.includes('MANANA');
              const isHoy = idx === msgs.length - 1 || stepStr.includes('HOY');
              const bubbleColor = isLeft ? '#9D4EDD' : isHoy ? '#00C8A8' : '#D97706';
              const senderName =
                stepStr.includes('MANANA')
                  ? 'EL MAÑANA'
                  : stepStr.includes('AHORA')
                  ? 'EL AHORA'
                  : stepStr.includes('HOY')
                  ? 'EL HOY'
                  : isNaN(Number(stepStr)) && stepStr.length > 1
                  ? stepStr
                  : isLeft
                  ? 'PENSAMIENTO'
                  : 'RESPUESTA';
              const p = snappySpring(frame, fps, 14 + idx * 18);
              return (
                <div
                  key={idx}
                  style={{
                    alignSelf: isLeft ? 'flex-start' : 'flex-end',
                    maxWidth: '76%',
                    padding: '16px 22px',
                    borderRadius: isLeft ? '22px 22px 22px 6px' : '22px 22px 6px 22px',
                    background: `${bubbleColor}1E`,
                    border: `2px solid ${bubbleColor}`,
                    opacity: p,
                    transform: `translateY(${(1 - p) * 18}px) scale(${0.93 + 0.07 * p})`,
                  }}
                >
                  <div style={{ fontSize: 16, fontWeight: 800, color: bubbleColor, letterSpacing: '0.08em' }}>
                    {senderName}
                  </div>
                  <div style={{ fontSize: 24, fontWeight: 800, color: ink, marginTop: 4 }}>{safeText(m.label, 52)}</div>
                  {m.sublabel && m.sublabel !== m.label ? (
                    <div style={{ fontSize: 18, fontWeight: 600, color: mutedInk, marginTop: 4 }}>
                      {safeText(m.sublabel, 86)}
                    </div>
                  ) : null}
                </div>
              );
            })}
          </div>

          <div
            style={{
              position: 'absolute',
              right: 36,
              top: 90,
              padding: '10px 20px',
              borderRadius: 10,
              border: `3px solid ${stampColor}`,
              background: isLight ? 'rgba(255,255,255,0.92)' : 'rgba(7,10,15,0.92)',
              fontFamily: FONT_DISPLAY,
              fontSize: 34,
              color: stampColor,
              letterSpacing: '0.06em',
              opacity: stampP,
              transform: `rotate(-8deg) scale(${2.0 - 1.0 * stampP})`,
              boxShadow: '0 10px 26px rgba(0,0,0,0.45)',
            }}
          >
            {stampText}
          </div>
        </div>
      </div>
    </DarkGridCanvas>
  );
};
