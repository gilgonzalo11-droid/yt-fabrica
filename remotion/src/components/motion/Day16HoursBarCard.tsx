import React from 'react';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_BEBAS,
  FONT_MONO,
  MaskReveal,
  SafeAreaFrame,
  type MotionSceneProps,
  asNodes,
  clampStr,
  useThemeSpec,
} from './shared';

/**
 * Proportional 16-Hour Awake Day Bar ("Barras proporcionales de un día real"):
 * One clean widescreen horizontal bar representing 16 waking hours (07:00 -> 23:00),
 * slicing progressively into Trabajo, Scroll/Distracción, Fatiga/Transiciones, and Foco Real.
 */
export const Day16HoursBarCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();

  const isVerifiedData = String(props?.dataMode || 'conceptual') === 'verified_script';
  const headline = clampStr(title ?? props?.title, 'DISTRIBUCIÓN DE TU ENERGÍA DIARIA', 42);
  const nodes = asNodes(props, [
    { step: 1, label: 'Rutina principal' },
    { step: 2, label: 'Fugas de atención' },
    { step: 3, label: 'Fatiga acumulada' },
    { step: 4, label: 'Atención consciente' },
  ]);

  const rawSlices = Array.isArray(props?.slices) ? (props.slices as Array<{ label?: string; hours?: number; pct?: number; color?: string }>) : [];
  const defaultColors = ['#38BDF8', '#FF4D6D', '#9D4EDD', '#00F5D4'];
  const defaultWeights = [38, 24, 20, 18];
  const slices = [0, 1, 2, 3].map((i) => ({
    label: clampStr(rawSlices[i]?.label ?? nodes[i]?.label, `Bloque ${i + 1}`, 24),
    hours: typeof rawSlices[i]?.hours === 'number' ? rawSlices[i].hours! : undefined,
    pct: typeof rawSlices[i]?.pct === 'number' ? rawSlices[i].pct! : defaultWeights[i],
    color: rawSlices[i]?.color || defaultColors[i],
  }));
  const showExactMetrics = isVerifiedData && slices.every((s) => typeof s.hours === 'number');

  const animEnd = Math.max(42, Math.round(durationInFrames * 0.64));
  const stepF = Math.max(10, Math.floor((animEnd - 8) / slices.length));

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 32 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
          <div>
            <MaskReveal delay={2}>
              <div style={{ fontFamily: FONT_MONO, fontSize: 17, fontWeight: 800, letterSpacing: '0.16em', color: themeColor, marginBottom: 6 }}>
                {showExactMetrics ? 'DATO DEL GUION · 07:00 → 23:00' : 'MODELO CONCEPTUAL · DISTRIBUCIÓN'}
              </div>
            </MaskReveal>
            <MaskReveal delay={5}>
              <div style={{ fontFamily: theme.displayFont, fontSize: 52, fontWeight: 800, color: '#FFFFFF' }}>
                {headline}
              </div>
            </MaskReveal>
          </div>
          <div style={{ fontFamily: FONT_BEBAS, fontSize: 56, lineHeight: 0.9, color: '#FFFFFF' }}>
            {showExactMetrics ? <>16 <span style={{ fontSize: 26, color: themeColor }}>HORAS</span></> : <span style={{ fontSize: 28, color: themeColor }}>CARGA VISUAL</span>}
          </div>
        </div>

        {/* Ruler Hours Ticks */}
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: FONT_MONO, fontSize: 16, color: '#94A3B8', marginBottom: 10 }}>
            <span>INICIO</span>
            <span>MAÑANA</span>
            <span>TARDE</span>
            <span>NOCHE</span>
            <span>CIERRE</span>
          </div>

          {/* Single Giant Proportional Horizontal Bar */}
          <div
            style={{
              height: 132,
              borderRadius: 24,
              padding: 10,
              background: 'rgba(13, 19, 29, 0.94)',
              border: '2px solid rgba(255,255,255,0.14)',
              display: 'flex',
              gap: 6,
              overflow: 'hidden',
            }}
          >
            {slices.map((s, idx) => {
              const p = interpolate(frame, [8 + idx * stepF, 24 + idx * stepF], [0, 1], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
                easing: Easing.out(Easing.cubic),
              });
              return (
                <div
                  key={idx}
                  style={{
                    width: `${(s.pct * p).toFixed(2)}%`,
                    height: '100%',
                    borderRadius: 16,
                    background: `linear-gradient(135deg, ${s.color}DD, ${s.color}88)`,
                    border: `2px solid ${s.color}`,
                    boxShadow: `0 0 20px ${s.color}30`,
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                    overflow: 'hidden',
                    opacity: p,
                  }}
                >
                  <div style={{ fontFamily: FONT_BEBAS, fontSize: 38, lineHeight: 0.95, color: '#070A0F' }}>
                    {showExactMetrics ? `${s.hours}H` : `0${idx + 1}`}
                  </div>
                  {showExactMetrics ? (
                    <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: '#070A0F' }}>
                      {s.pct}%
                    </div>
                  ) : null}
                </div>
              );
            })}
          </div>
        </div>

        {/* Proportional Breakdown Cards */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 18 }}>
          {slices.map((s, idx) => {
            const p = interpolate(frame, [10 + idx * stepF, 26 + idx * stepF], [0, 1], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            return (
              <div
                key={idx}
                style={{
                  padding: '18px 22px',
                  borderRadius: 18,
                  background: 'rgba(13, 19, 29, 0.88)',
                  borderTop: `4px solid ${s.color}`,
                  border: `1.5px solid ${s.color}55`,
                  opacity: p,
                  transform: `translateY(${((1 - p) * 18).toFixed(1)}px)`,
                }}
              >
                <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: s.color }}>
                  {showExactMetrics ? `${s.hours} HORAS · ${s.pct}%` : `FASE 0${idx + 1}`}
                </div>
                <div style={{ fontSize: 21, fontWeight: 800, color: '#FFFFFF', marginTop: 4 }}>{s.label}</div>
              </div>
            );
          })}
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
