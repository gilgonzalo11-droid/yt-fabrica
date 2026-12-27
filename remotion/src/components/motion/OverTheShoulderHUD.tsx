import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  type MotionSceneProps,
  asNodes,
  explicitStr,
  snappySpring,
} from './shared';

export const OverTheShoulderHUD: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const tone = String(props?.tone ?? 'neutral').toLowerCase();
  const headline = explicitStr(title ?? props?.title, '', strictNoDemo);
  const clockLabel = explicitStr(
    props?.clockLabel,
    tone === 'rest' ? 'PAUSA' : tone === 'alert' ? 'ALERTA' : 'EN VIVO',
    strictNoDemo
  );
  const chipLabel = explicitStr(
    props?.chipLabel,
    tone === 'rest'
      ? 'DESCONEXIÓN'
      : tone === 'alert'
        ? 'CONTEXTO INTERRUMPIDO'
        : tone === 'positive'
          ? 'SEÑAL CLAVE'
          : 'SEÑAL ENTRANTE',
    strictNoDemo
  );
  const cardTag = explicitStr(props?.cardTag, tone === 'alert' ? 'PUNTO #' : 'CLAVE #', false);
  const defaultFooterBadge =
    tone === 'rest'
      ? 'MODO SILENCIO'
      : tone === 'alert'
        ? 'FOCO INTERRUMPIDO'
        : tone === 'positive'
          ? 'FOCO ACTIVO'
          : 'ESTADO ACTUAL';
  const footerBadge = explicitStr(
    props?.footerBadge ?? props?.statusBadge,
    defaultFooterBadge,
    false
  );
  const isPhoneTopic = String(props?.visualTheme ?? '').toLowerCase() === 'phone';
  const cards = asNodes(props, []).slice(0, 3);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48} background="#070A0F">
      <div
        style={{
          height: '100%',
          padding: '92px 64px 200px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 32,
          perspective: 1200,
        }}
      >
        {isPhoneTopic ? (
          <div
            style={{
              width: 240,
              height: 450,
              borderRadius: 38,
              border: `2px solid ${themeColor}88`,
              background: 'linear-gradient(170deg, rgba(15,23,42,0.92), rgba(7,10,15,0.96))',
              boxShadow: `0 25px 60px rgba(0,0,0,0.7), 0 0 36px ${themeColor}28`,
              padding: 20,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'space-between',
              transform: 'rotateY(14deg) rotateZ(-2deg)',
            }}
          >
            <div style={{ width: 64, height: 6, borderRadius: 4, background: 'rgba(255,255,255,0.2)', margin: '0 auto' }} />
            <div style={{ textAlign: 'center' }}>
              {clockLabel ? (
                <div style={{ fontFamily: FONT_DISPLAY, fontSize: 42, color: '#FFFFFF' }}>{clockLabel}</div>
              ) : null}
              {chipLabel ? (
                <div style={{ fontSize: 17, fontWeight: 600, color: themeColor, marginTop: 4 }}>{chipLabel}</div>
              ) : null}
            </div>
            {footerBadge ? (
              <div
                style={{
                  padding: 12,
                  borderRadius: 16,
                  background: `${themeColor}22`,
                  border: `1px solid ${themeColor}`,
                  fontSize: 16,
                  fontWeight: 700,
                  color: '#FFFFFF',
                  textAlign: 'center',
                }}
              >
                {footerBadge}
              </div>
            ) : <div />}
          </div>
        ) : (
          <div
            style={{
              width: 240,
              height: 360,
              borderRadius: 28,
              border: `1.5px solid ${themeColor}66`,
              background: `radial-gradient(circle at 50% 38%, ${themeColor}22 0%, rgba(11,16,26,0.95) 70%)`,
              boxShadow: '0 22px 52px rgba(0,0,0,0.65)',
              padding: 24,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'space-between',
              textAlign: 'center',
            }}
          >
            {chipLabel ? (
              <div style={{ fontSize: 16, fontWeight: 800, color: themeColor, letterSpacing: '0.12em' }}>
                {chipLabel}
              </div>
            ) : <div />}
            <svg width="112" height="112" viewBox="0 0 112 112" fill="none">
              <circle cx="56" cy="56" r="46" stroke={`${themeColor}44`} strokeWidth="2" strokeDasharray="8 8" />
              <circle cx="56" cy="56" r="30" stroke={themeColor} strokeWidth="2.5" />
              <circle cx="56" cy="56" r="10" fill={themeColor} />
            </svg>
            {footerBadge ? (
              <div
                style={{
                  padding: '10px 16px',
                  borderRadius: 12,
                  background: `${themeColor}1C`,
                  border: `1px solid ${themeColor}88`,
                  fontSize: 16,
                  fontWeight: 800,
                  color: '#FFFFFF',
                  letterSpacing: '0.08em',
                }}
              >
                {footerBadge}
              </div>
            ) : <div />}
          </div>
        )}

        <div
          style={{
            flex: 1,
            display: 'flex',
            flexDirection: 'column',
            gap: 20,
            transformStyle: 'preserve-3d',
            transform: 'rotateY(-10deg)',
          }}
        >
          {headline ? (
            <div style={{ fontFamily: FONT_DISPLAY, fontSize: 56, color: '#FFFFFF', marginBottom: 4 }}>
              {headline}
            </div>
          ) : null}
          {cards.map((c, idx) => {
            const p = snappySpring(frame, fps, 6 + idx * 8);
            const depthScale = interpolate(p, [0, 1], [0.78, 1.0 + idx * 0.02], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            return (
              <div
                key={idx}
                style={{
                  borderRadius: 24,
                  padding: '22px 28px',
                  background: 'linear-gradient(155deg, rgba(15, 22, 34, 0.95), rgba(9, 13, 21, 0.97))',
                  border: `1.5px solid ${idx === 0 ? themeColor : 'rgba(255,255,255,0.16)'}`,
                  boxShadow: `0 20px 44px rgba(0,0,0,0.58), 0 0 22px ${themeColor}1E`,
                  opacity: Math.min(1, p),
                  transform: `translate3d(${(1 - Math.min(1, p)) * -70}px, 0, ${idx * 18}px) scale(${depthScale})`,
                }}
              >
                {cardTag ? (
                  <div style={{ fontSize: 17, fontWeight: 800, color: themeColor, letterSpacing: '0.1em' }}>
                    {cardTag}{idx + 1}
                  </div>
                ) : null}
                <div style={{ fontSize: 28, fontWeight: 800, color: '#FFFFFF', marginTop: 4 }}>
                  {c.label}
                </div>
                {c.sublabel ? (
                  <div style={{ fontSize: 19, fontWeight: 600, color: '#CBD5E1', marginTop: 4 }}>
                    {c.sublabel}
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      </div>
    </DarkGridCanvas>
  );
};
