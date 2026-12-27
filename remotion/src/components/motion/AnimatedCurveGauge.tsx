import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  FONT_UI,
  type MotionSceneProps,
  asNodes,
  clampStr,
  snappySpring,
} from './shared';

/**
 * Animated SVG Curve & Willpower/Compound Meter:
 * Draws an animated cubic-bezier trajectory via strokeDashoffset
 * (draining fatigue/impulse curve on 'alert', rising compound/habit curve on 'positive'/'neutral')
 * paired with a live animated reserve tank gauge.
 */
export const AnimatedCurveGauge: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const tone = String(props?.tone ?? 'neutral').toLowerCase();
  const isDrain = tone === 'alert' || props?.direction === 'down';
  const headline = clampStr(
    title ?? props?.title,
    isDrain ? 'DESGASTE DE VOLUNTAD' : 'EFECTO ACUMULATIVO',
    34
  );
  const nodes = asNodes(props, [
    { step: 1, label: isDrain ? 'Arranque forzado' : 'Paso mínimo', sublabel: isDrain ? 'Alta energía inicial que se agota' : 'Fricción baja para empezar hoy' },
    { step: 2, label: isDrain ? 'Estrés y fatiga' : 'Repetición diaria', sublabel: isDrain ? 'El piloto automático toma el mando' : 'El nuevo camino se vuelve natural' },
    { step: 3, label: isDrain ? 'Recaída previsible' : 'Identidad sólida', sublabel: isDrain ? 'No es debilidad, es mal diseño' : 'Constancia sin pelear con vos' },
  ]).slice(0, 3);

  const drawEnd = Math.max(36, Math.round(durationInFrames * 0.68));
  const curveProg = interpolate(frame, [6, drawEnd], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const pathLength = 1150;
  const dashOffset = pathLength * (1 - curveProg);

  const tankFill = interpolate(frame, [8, drawEnd], isDrain ? [86, 22] : [24, 90], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const strokeCol = isDrain ? '#FF4D6D' : themeColor;

  // Curve geometry: drain falls smoothly, compound rises exponentially
  const pathD = isDrain
    ? 'M 60 95 C 260 110, 420 215, 620 295 S 920 355, 1020 375'
    : 'M 60 365 C 260 355, 440 315, 620 220 S 880 105, 1020 75';
  const areaD = `${pathD} L 1020 400 L 60 400 Z`;

  // Approximate tracker dot coordinates along the curve
  const dotX = interpolate(curveProg, [0, 1], [60, 1020]);
  const dotY = isDrain
    ? interpolate(curveProg, [0, 0.35, 0.7, 1], [95, 195, 315, 375])
    : interpolate(curveProg, [0, 0.35, 0.7, 1], [365, 325, 190, 75]);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: '88px 72px 210px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          gap: 20,
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ fontFamily: FONT_DISPLAY, fontSize: 54, color: '#FFFFFF', letterSpacing: '0.02em' }}>
            {headline}
          </div>
          <span
            style={{
              fontFamily: FONT_UI,
              fontSize: 16,
              fontWeight: 800,
              letterSpacing: '0.12em',
              color: strokeCol,
              padding: '7px 16px',
              borderRadius: 999,
              border: `1.5px solid ${strokeCol}88`,
              background: `${strokeCol}1A`,
            }}
          >
            {isDrain ? 'CURVA DE DESGASTE' : 'CURVA DE PROGRESO'}
          </span>
        </div>

        {/* Main Row: Animated SVG Curve (left) + Reserve Tank Meter (right) */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 220px', gap: 28, alignItems: 'stretch' }}>
          <div
            style={{
              borderRadius: 24,
              background: 'rgba(13, 19, 29, 0.86)',
              border: '1.5px solid rgba(255,255,255,0.12)',
              padding: '18px 22px',
              boxShadow: '0 22px 54px rgba(0,0,0,0.6)',
            }}
          >
            <svg width="100%" height="360" viewBox="0 0 1080 420" preserveAspectRatio="none">
              <defs>
                <linearGradient id="curveFillGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={strokeCol} stopOpacity="0.34" />
                  <stop offset="100%" stopColor={strokeCol} stopOpacity="0.0" />
                </linearGradient>
              </defs>
              {/* Subtle horizontal reference lines */}
              {[100, 200, 300, 385].map((y) => (
                <line key={y} x1="50" y1={y} x2="1040" y2={y} stroke="rgba(255,255,255,0.08)" strokeDasharray="6 10" />
              ))}
              <path d={areaD} fill="url(#curveFillGrad)" opacity={curveProg} />
              <path
                d={pathD}
                fill="none"
                stroke={strokeCol}
                strokeWidth="7"
                strokeLinecap="round"
                strokeDasharray={pathLength}
                strokeDashoffset={dashOffset}
              />
              <circle cx={dotX} cy={dotY} r="14" fill={strokeCol} opacity={curveProg > 0.03 ? 0.32 : 0} />
              <circle cx={dotX} cy={dotY} r="7" fill="#FFFFFF" stroke={strokeCol} strokeWidth="3.5" opacity={curveProg > 0.03 ? 1 : 0} />
            </svg>
          </div>

          {/* Vertical Reserve Tank Gauge */}
          <div
            style={{
              borderRadius: 24,
              background: 'rgba(13, 19, 29, 0.88)',
              border: `1.5px solid ${strokeCol}55`,
              padding: '22px 20px',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}
          >
            <div style={{ fontSize: 16, fontWeight: 800, color: '#94A3B8', letterSpacing: '0.12em', textAlign: 'center' }}>
              {isDrain ? 'RESERVA MENTAL' : 'IMPULSO REAL'}
            </div>
            <div
              style={{
                width: 82,
                height: 230,
                borderRadius: 18,
                border: '2px solid rgba(255,255,255,0.16)',
                background: 'rgba(255,255,255,0.04)',
                padding: 6,
                display: 'flex',
                alignItems: 'flex-end',
                overflow: 'hidden',
              }}
            >
              <div
                style={{
                  width: '100%',
                  height: `${tankFill.toFixed(1)}%`,
                  borderRadius: 12,
                  background: `linear-gradient(180deg, ${strokeCol}, ${strokeCol}66)`,
                  boxShadow: `0 0 24px ${strokeCol}66`,
                }}
              />
            </div>
            <div style={{ fontFamily: FONT_DISPLAY, fontSize: 26, color: strokeCol, letterSpacing: '0.04em' }}>
              {isDrain ? 'BAJANDO' : 'EN ALZA'}
            </div>
          </div>
        </div>

        {/* Bottom 3 phase labels */}
        <div style={{ display: 'grid', gridTemplateColumns: `repeat(${nodes.length}, minmax(0, 1fr))`, gap: 18 }}>
          {nodes.map((n, i) => {
            const p = snappySpring(frame, fps, 10 + i * 10);
            return (
              <div
                key={i}
                style={{
                  borderRadius: 18,
                  padding: '16px 20px',
                  background: 'rgba(13, 19, 29, 0.84)',
                  border: `1px solid ${i === nodes.length - 1 ? strokeCol + '88' : 'rgba(255,255,255,0.10)'}`,
                  opacity: p,
                  transform: `translateY(${(1 - p) * 20}px)`,
                }}
              >
                <div style={{ fontSize: 16, fontWeight: 800, color: strokeCol }}>FASE 0{i + 1}</div>
                <div style={{ fontSize: 21, fontWeight: 800, color: '#FFFFFF', marginTop: 2 }}>{n.label}</div>
                {n.sublabel ? (
                  <div style={{ fontSize: 16, fontWeight: 600, color: '#94A3B8', marginTop: 3 }}>{n.sublabel}</div>
                ) : null}
              </div>
            );
          })}
        </div>
      </div>
    </DarkGridCanvas>
  );
};
