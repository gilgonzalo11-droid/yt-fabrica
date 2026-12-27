import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  FONT_MONO,
  FONT_SERIF,
  SafeAreaFrame,
  type MotionSceneProps,
  asNodes,
  clampStr,
  usePacingSpring,
} from './shared';
import { RoughHandBox, RoughHandUnderline } from './RoughOverlay';
import { Wireframe3DObject } from './Wireframe3DObject';

/**
 * Chalkboard / Notebook Sub-Series Sketch Card ("Estilo Pizarrón / Cuaderno"):
 * Dark matte chalkboard texture with roughjs hand-drawn white chalk outlines,
 * paired with a lightweight rotating 3D chaos-to-order particle sphere in the background.
 */
export const ChalkboardSketchCard: React.FC<MotionSceneProps> = ({
  themeColor,
  chapterLabel,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const headline = clampStr(title ?? props?.title, 'ESQUEMA EN PIZARRÓN', 34);
  const nodes = asNodes(props, [
    { step: 1, label: 'Señal clara', sublabel: 'Un disparador visual define cuándo empieza la acción.' },
    { step: 2, label: 'Respuesta mínima', sublabel: 'Hacelo chico para que tu cerebro no ponga resistencia.' },
    { step: 3, label: 'Repetición', sublabel: 'La constancia simple construye el nuevo circuito.' },
  ]).slice(0, 3);

  const headP = usePacingSpring(2);
  const chalkProg = interpolate(frame, [6, Math.max(36, Math.round(durationInFrames * 0.52))], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#151B19',
        backgroundImage:
          'radial-gradient(rgba(255,255,255,0.05) 1px, transparent 0), radial-gradient(circle at 50% 45%, rgba(255,255,255,0.04) 0%, rgba(0,0,0,0.45) 100%)',
        backgroundSize: '28px 28px, 100% 100%',
        overflow: 'hidden',
        color: '#F8FAFC',
      }}
    >
      {/* Subtle rotating 3D chaos-to-order particle sphere behind chalk sketch */}
      <AbsoluteFill style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', paddingRight: 60, pointerEvents: 'none' }}>
        <Wireframe3DObject shape="particle_sphere" color={themeColor} size={580} opacity={0.22} />
      </AbsoluteFill>

      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 22 }}>
        <div style={{ opacity: headP }}>
          <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.18em', color: '#E2E8F0', opacity: 0.72, marginBottom: 6 }}>
            PIZARRA RÁPIDA · {clampStr(chapterLabel, 'EXPLICACIÓN', 24)}
          </div>
          <div style={{ fontFamily: FONT_SERIF, fontStyle: 'italic', fontSize: 56, fontWeight: 700, color: '#FFFFFF', lineHeight: 1.06 }}>
            {headline}
          </div>
          <svg width="640" height="22" viewBox="0 0 640 22" style={{ marginTop: 6 }}>
            <RoughHandUnderline x1={4} y={11} x2={620} color="#F8FAFC" strokeWidth={3.5} progress={chalkProg} seed={103} />
          </svg>
        </div>

        {/* 3 Chalk-Outlined Sketch Cards drawn live with roughjs */}
        <div style={{ display: 'grid', gridTemplateColumns: `repeat(${nodes.length}, 1fr)`, gap: 28, flex: 1, alignItems: 'center' }}>
          {nodes.map((n, idx) => {
            const boxP = interpolate(frame, [10 + idx * 10, 32 + idx * 10], [0, 1], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            return (
              <div key={idx} style={{ position: 'relative', height: 340, padding: '32px 30px' }}>
                <svg width="100%" height="100%" viewBox="0 0 460 340" preserveAspectRatio="none" style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
                  <RoughHandBox x={8} y={8} w={444} h={324} color={idx === nodes.length - 1 ? '#00F5D4' : '#F8FAFC'} strokeWidth={3} progress={boxP} seed={110 + idx} />
                </svg>
                <div style={{ position: 'relative', zIndex: 2, opacity: boxP }}>
                  <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: idx === nodes.length - 1 ? '#00F5D4' : '#FFD60A', marginBottom: 14 }}>
                    0{idx + 1} //
                  </div>
                  <div style={{ fontFamily: FONT_SERIF, fontSize: 32, fontWeight: 700, color: '#FFFFFF', lineHeight: 1.2, marginBottom: 12 }}>
                    {n.label}
                  </div>
                  {n.sublabel ? (
                    <div style={{ fontSize: 20, color: '#E2E8F0', opacity: 0.88, lineHeight: 1.44 }}>
                      {n.sublabel}
                    </div>
                  ) : null}
                </div>
              </div>
            );
          })}
        </div>
      </SafeAreaFrame>
    </AbsoluteFill>
  );
};
