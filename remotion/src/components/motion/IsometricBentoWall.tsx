import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  FONT_UI,
  type MotionSceneProps,
  asNodes,
  clampStr,
  smoothCamera,
  snappySpring,
} from './shared';

export const IsometricBentoWall: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const tone = String(props?.tone ?? 'neutral').toLowerCase();
  const headerTitle = clampStr(title ?? props?.title, 'SISTEMA EN MARCHA', 32);
  const badgeText = clampStr(props?.badge, 'PANEL EN VIVO', 20);
  const metricText = clampStr(props?.metricText, 'Ritmo Sostenido', 28);
  const rawNodes = asNodes(props, [
    { step: '01', label: 'Base Diaria', sublabel: 'Acción concreta sin excusas' },
    { step: '02', label: 'Racha Activa', sublabel: 'Constancia medible cada día' },
    { step: '03', label: 'Señal Clave', sublabel: 'Cero fricción al arrancar' },
    { step: '04', label: 'Bloque de Inicio', sublabel: 'Enfoque claro sin ruido' },
  ]);

  // Deduplicate nodes strictly: NEVER pad with cloned cards (fixes 05:00 & 10:33 repeated-card bug)
  const widgets = rawNodes.filter((item, idx, arr) => {
    const sig = `${item.label.toLowerCase()}|${(item.sublabel || '').toLowerCase()}`;
    return arr.findIndex((x) => `${x.label.toLowerCase()}|${(x.sublabel || '').toLowerCase()}` === sig) === idx;
  }).slice(0, 6);

  const gridCols = widgets.length <= 1 ? 1 : widgets.length === 2 || widgets.length === 4 ? 2 : 3;
  const zoomOutStart = Math.round(durationInFrames * 0.35);
  const camP = smoothCamera(frame, fps, zoomOutStart);

  // Subtle centered camera settle so right column NEVER clips outside the 1920x1080 frame
  const camScale = interpolate(camP, [0, 1], [1.05, 1.0]);
  const camRotX = interpolate(camP, [0, 1], [5, 1]);
  const camRotY = interpolate(camP, [0, 1], [-4, 0]);
  const camTx = interpolate(camP, [0, 1], [0, 0]);
  const camTy = interpolate(camP, [0, 1], [10, 0]);

  const primaryStatus =
    tone === 'alert'
      ? 'PUNTO CRÍTICO'
      : tone === 'rest'
        ? 'MODO PAUSA'
        : 'EN MARCHA';
  const barFillPct = Math.round(
    interpolate(frame, [8, Math.max(36, Math.round(durationInFrames * 0.65))], [28, 92], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    })
  );

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48} background="#070A0F">
      <div
        style={{
          height: '100%',
          padding: '86px 72px 175px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          perspective: 1400,
        }}
      >
        <div
          style={{
            marginBottom: 24,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <span
            style={{
              fontFamily: FONT_DISPLAY,
              fontSize: 54,
              letterSpacing: '0.03em',
              color: '#FFFFFF',
            }}
          >
            {headerTitle}
          </span>
          <span
            style={{
              fontFamily: FONT_UI,
              fontSize: 18,
              fontWeight: 800,
              color: themeColor,
              border: `1px solid ${themeColor}66`,
              padding: '6px 14px',
              borderRadius: 999,
            }}
          >
            {badgeText}
          </span>
        </div>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: `repeat(${gridCols}, minmax(0, 1fr))`,
            gap: 22,
            maxWidth: gridCols === 1 ? 880 : '100%',
            width: '100%',
            margin: '0 auto',
            transformStyle: 'preserve-3d',
            transform: `translate3d(${camTx}px, ${camTy}px, 0px) rotateX(${camRotX}deg) rotateY(${camRotY}deg) scale(${camScale})`,
          }}
        >
          {widgets.map((w, idx) => {
            const p = snappySpring(frame, fps, 4 + idx * 4);
            const activeBattery = idx === 0;
            const activeStreak = idx === 1 && props?.showCalendar === true;
            const activeClock = idx === 2;
            const focusSlotFrames = Math.max(24, Math.floor(durationInFrames / Math.max(1, widgets.length)));
            const focusedIdx = Math.min(widgets.length - 1, Math.floor(Math.max(0, frame - 8) / focusSlotFrames));
            const isFocused = widgets.length <= 1 || frame < 14 || idx === focusedIdx;
            const focusScale = isFocused ? 1.035 : 0.975;
            const focusOpacity = isFocused ? p : p * 0.56;
            const barWidth = activeBattery
              ? `${barFillPct}%`
              : `${Math.round(interpolate(p, [0, 1], [18, 72 + (idx * 7) % 24]))}%`;

            return (
              <div
                key={idx}
                style={{
                  borderRadius: 28,
                  padding: '24px 26px',
                  background: 'linear-gradient(155deg, rgba(19, 27, 46, 0.94), rgba(9, 13, 21, 0.97))',
                  border: `1.5px solid ${isFocused ? themeColor : 'rgba(255,255,255,0.12)'}`,
                  boxShadow: isFocused
                    ? `0 20px 46px rgba(0,0,0,0.62), 0 0 28px ${themeColor}34`
                    : '0 14px 32px rgba(0,0,0,0.42)',
                  opacity: focusOpacity,
                  transform: `translateY(${(1 - p) * 28}px) scale(${focusScale})`,
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  minHeight: 235,
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: 18, fontWeight: 800, color: themeColor, letterSpacing: '0.08em' }}>
                    {w.label.toUpperCase()}
                  </span>
                  <span style={{ fontSize: 16, fontWeight: 600, color: '#64748B' }}>0{idx + 1}</span>
                </div>

                {activeBattery ? (
                  <div>
                    <div
                      style={{
                        display: 'inline-block',
                        fontSize: 16,
                        fontWeight: 800,
                        letterSpacing: '0.12em',
                        color: themeColor,
                        padding: '4px 10px',
                        borderRadius: 8,
                        background: `${themeColor}1F`,
                        marginBottom: 8,
                      }}
                    >
                      {primaryStatus}
                    </div>
                    <div style={{ fontSize: 23, fontWeight: 700, color: '#FFFFFF', lineHeight: 1.3 }}>
                      {w.sublabel || metricText}
                    </div>
                  </div>
                ) : activeStreak ? (
                  <div style={{ display: 'flex', gap: 8, margin: '10px 0' }}>
                    {['L', 'M', 'X', 'J', 'V', 'S', 'D'].map((d, di) => (
                      <div
                        key={d}
                        style={{
                          flex: 1,
                          height: 44,
                          borderRadius: 10,
                          backgroundColor: di < 5 || frame > 45 ? `${themeColor}33` : 'rgba(255,255,255,0.06)',
                          border: `1.5px solid ${di < 6 ? themeColor : 'rgba(255,255,255,0.15)'}`,
                          display: 'grid',
                          placeItems: 'center',
                          fontWeight: 800,
                          fontSize: 16,
                          color: '#FFFFFF',
                        }}
                      >
                        {d}
                      </div>
                    ))}
                  </div>
                ) : activeClock ? (
                  <div style={{ fontFamily: FONT_DISPLAY, fontSize: 38, color: themeColor, letterSpacing: '0.03em', lineHeight: 1.1 }}>
                    {w.sublabel || metricText}
                  </div>
                ) : (
                  <div style={{ fontSize: 22, fontWeight: 700, color: '#E2E8F0', lineHeight: 1.3 }}>
                    {w.sublabel || 'Sincronizado'}
                  </div>
                )}

                <div
                  style={{
                    height: 8,
                    borderRadius: 999,
                    background: 'rgba(255,255,255,0.08)',
                    overflow: 'hidden',
                  }}
                >
                  <div
                    style={{
                      width: barWidth,
                      height: '100%',
                      borderRadius: 999,
                      background: themeColor,
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </DarkGridCanvas>
  );
};
