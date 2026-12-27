import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  type MotionSceneProps,
  asNodes,
  clampStr,
  snappySpring,
} from './shared';

const ORBIT_OFFSETS = [
  { dx: -380, dy: -165 },
  { dx: 380, dy: -165 },
  { dx: -380, dy: 165 },
  { dx: 380, dy: 165 },
];

export const OrbitalConceptHub: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const coreTitle = clampStr(title ?? props?.title, 'NÚCLEO DEL SISTEMA', 30);
  const satellites = asNodes(props, [
    { step: 1, label: 'Señal Visual', sublabel: 'Primer objeto a la vista' },
    { step: 2, label: 'Mínima Fricción', sublabel: 'Menos de 20 segundos' },
    { step: 3, label: 'Inicio Inmediato', sublabel: 'Sin debate interno previo' },
    { step: 4, label: 'Cierre Medible', sublabel: 'Marca física terminada' },
  ]).slice(0, 4);

  const ringRot = (frame * 0.9) % 360;

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48} background="#070A0F">
      <div
        style={{
          position: 'relative',
          height: '100%',
          display: 'grid',
          placeItems: 'center',
          paddingTop: 84,
          paddingBottom: 196,
        }}
      >
        <div style={{ position: 'relative', width: 1080, height: 640 }}>
          {/* SVG Cubic Bezier Orbital Links & Rotating Dashed Ring */}
          <svg
            width="1080"
            height="640"
            viewBox="-540 -320 1080 640"
            style={{ position: 'absolute', inset: 0 }}
          >
            <circle
              cx="0"
              cy="0"
              r="185"
              fill="none"
              stroke={`${themeColor}44`}
              strokeWidth="2"
              strokeDasharray="10 10"
              transform={`rotate(${ringRot})`}
            />
            <circle
              cx="0"
              cy="0"
              r="245"
              fill="none"
              stroke="rgba(255,255,255,0.12)"
              strokeWidth="1.5"
              strokeDasharray="6 14"
              transform={`rotate(${-ringRot * 0.6})`}
            />
            {satellites.map((_, i) => {
              const pt = ORBIT_OFFSETS[i];
              const p = snappySpring(frame, fps, 6 + i * 7);
              const dashOff = Math.round((1 - p) * 420);
              return (
                <path
                  key={i}
                  d={`M 0 0 Q ${pt.dx * 0.5} 0, ${pt.dx} ${pt.dy}`}
                  fill="none"
                  stroke={themeColor}
                  strokeWidth="3"
                  strokeDasharray="420"
                  strokeDashoffset={dashOff}
                />
              );
            })}
          </svg>

          {/* Center glowing core */}
          <div
            style={{
              position: 'absolute',
              left: '50%',
              top: '50%',
              transform: 'translate(-50%, -50%)',
              width: 260,
              height: 260,
              borderRadius: 130,
              background: `radial-gradient(circle, ${themeColor}40 0%, #0D131D 76%)`,
              border: `3px solid ${themeColor}`,
              boxShadow: `0 0 60px ${themeColor}55`,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              textAlign: 'center',
              padding: 20,
            }}
          >
            <span style={{ fontFamily: FONT_DISPLAY, fontSize: coreTitle.length > 18 ? 26 : 34, color: '#FFFFFF', lineHeight: 1.12 }}>
              {coreTitle}
            </span>
          </div>

          {/* 3-4 satellite concept pills */}
          {satellites.map((sat, i) => {
            const pt = ORBIT_OFFSETS[i];
            const p = snappySpring(frame, fps, 8 + i * 7);
            return (
              <div
                key={i}
                style={{
                  position: 'absolute',
                  left: `calc(50% + ${pt.dx}px)`,
                  top: `calc(50% + ${pt.dy}px)`,
                  transform: `translate(-50%, -50%) scale(${0.65 + 0.35 * p})`,
                  opacity: p,
                  width: 300,
                  borderRadius: 20,
                  padding: '18px 22px',
                  background: '#0D131D',
                  border: `1.5px solid ${themeColor}88`,
                  boxShadow: '0 18px 45px rgba(0,0,0,0.65)',
                }}
              >
                <div style={{ fontSize: 16, fontWeight: 800, color: themeColor }}>0{sat.step ?? i + 1}</div>
                <div style={{ fontSize: 22, fontWeight: 800, color: '#FFFFFF', marginTop: 2 }}>{sat.label}</div>
                {sat.sublabel ? (
                  <div style={{ fontSize: 16, fontWeight: 600, color: '#94A3B8', marginTop: 4 }}>{sat.sublabel}</div>
                ) : null}
              </div>
            );
          })}
        </div>
      </div>
    </DarkGridCanvas>
  );
};
