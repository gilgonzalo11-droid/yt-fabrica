import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  type MotionSceneProps,
  asNodes,
  clampStr,
  smoothCamera,
} from './shared';

export const CardCarousel3D: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const header = clampStr(title ?? props?.title, 'NIVELES DE FRICCIÓN', 28);
  const cards = asNodes(props, [
    { step: 1, label: 'Señal Ambigua', sublabel: 'Tu corteza prefrontal pospone la tarea.' },
    { step: 2, label: 'Regla Mínima', sublabel: 'Acotás el bloque a 15 minutos reales.' },
    { step: 3, label: 'Certeza Física', sublabel: 'La acción inicia el circuito dopaminérgico.' },
  ]);

  const count = Math.max(1, cards.length);
  const stepDur = Math.max(20, Math.floor(durationInFrames / count));
  const rawIdx = Math.min(count - 1, Math.floor(frame / stepDur));
  const springPos =
    rawIdx === 0
      ? 0
      : rawIdx - 1 + smoothCamera(frame, fps, rawIdx * stepDur);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48} background="#070A0F">
      <div
        style={{
          height: '100%',
          padding: '88px 64px 208px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          perspective: 1400,
        }}
      >
        <div style={{ fontFamily: FONT_DISPLAY, fontSize: 60, color: '#FFFFFF', marginBottom: 42 }}>
          {header}
        </div>

        <div
          style={{
            position: 'relative',
            width: '100%',
            height: 410,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            transformStyle: 'preserve-3d',
          }}
        >
          {cards.map((card, i) => {
            const delta = i - springPos;
            const absD = Math.abs(delta);
            const scale = interpolate(absD, [0, 1, 2], [1.0, 0.75, 0.62], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            const opacity = interpolate(absD, [0, 1, 2], [1.0, 0.35, 0.14], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            const blurPx = interpolate(absD, [0, 1], [0, 4], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            const tx = delta * 390;
            const ry = delta * -22;
            const isCenter = absD < 0.35;

            return (
              <div
                key={i}
                style={{
                  position: 'absolute',
                  width: 440,
                  minHeight: 330,
                  borderRadius: 28,
                  padding: '32px 30px',
                  background: 'linear-gradient(155deg, rgba(19, 27, 46, 0.94), rgba(8, 11, 16, 0.98))',
                  border: `2px solid ${isCenter ? themeColor : 'rgba(255,255,255,0.14)'}`,
                  boxShadow: isCenter
                    ? `0 28px 80px rgba(0,0,0,0.75), 0 0 38px ${themeColor}44`
                    : '0 18px 40px rgba(0,0,0,0.55)',
                  opacity,
                  filter: blurPx > 0.1 ? `blur(${blurPx.toFixed(1)}px)` : 'none',
                  transform: `translateX(${tx}px) rotateY(${ry}deg) scale(${scale})`,
                  zIndex: Math.round(100 - absD * 10),
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                }}
              >
                <div style={{ fontFamily: FONT_DISPLAY, fontSize: 48, color: themeColor }}>
                  0{card.step ?? i + 1}
                </div>
                <div>
                  <div style={{ fontSize: 30, fontWeight: 800, color: '#FFFFFF', lineHeight: 1.2 }}>
                    {card.label}
                  </div>
                  {card.sublabel ? (
                    <div style={{ fontSize: 19, fontWeight: 600, color: '#94A3B8', marginTop: 10, lineHeight: 1.4 }}>
                      {card.sublabel}
                    </div>
                  ) : null}
                </div>
                <div style={{ height: 5, width: 64, borderRadius: 4, background: themeColor }} />
              </div>
            );
          })}
        </div>
      </div>
    </DarkGridCanvas>
  );
};
