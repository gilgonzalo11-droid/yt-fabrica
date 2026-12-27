import React from 'react';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_BEBAS,
  FONT_MONO,
  type MotionSceneProps,
  asNodes,
  clampStr,
  snappySpring,
  useThemeSpec,
} from './shared';

const DIGIT_HEIGHT = 172;

const OdometerDigit: React.FC<{ target: number; delayFrames: number; color: string }> = ({
  target,
  delayFrames,
  color,
}) => {
  const frame = useCurrentFrame();
  // Spin past 1 full rotation + target digit for tactile mechanical mileage feel
  const totalSteps = 10 + Math.max(0, Math.min(9, target));
  const prog = interpolate(frame, [delayFrames, delayFrames + 34], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const translateY = -(prog * totalSteps * DIGIT_HEIGHT);
  const strip = Array.from({ length: 20 }, (_, i) => i % 10);

  return (
    <div
      style={{
        width: 122,
        height: DIGIT_HEIGHT,
        overflow: 'hidden',
        borderRadius: 20,
        background: 'linear-gradient(180deg, #070B12 0%, #131C2B 50%, #070B12 100%)',
        border: `2px solid ${color}66`,
        boxShadow: `inset 0 16px 24px rgba(0,0,0,0.75), inset 0 -16px 24px rgba(0,0,0,0.75), 0 18px 42px rgba(0,0,0,0.65)`,
        position: 'relative',
      }}
    >
      <div style={{ transform: `translateY(${translateY.toFixed(1)}px)` }}>
        {strip.map((d, idx) => (
          <div
            key={idx}
            style={{
              height: DIGIT_HEIGHT,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontFamily: FONT_BEBAS,
              fontSize: 140,
              color: '#FFFFFF',
              textShadow: `0 0 28px ${color}55`,
              lineHeight: 1,
            }}
          >
            {d}
          </div>
        ))}
      </div>
      {/* Center subtle mechanical divider line */}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: '50%',
          height: 1.5,
          backgroundColor: 'rgba(255,255,255,0.12)',
          pointerEvents: 'none',
        }}
      />
    </div>
  );
};

/**
 * Mechanical Rolling Odometer Counter Card:
 * Spins REAL numbers extracted from the spoken script ("21 DÍAS", "90%", "5 MINUTOS")
 * vertically like a physical mileage drum instead of static text.
 */
export const OdometerMetricCard: React.FC<MotionSceneProps> = ({
  themeColor,
  chapterLabel,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();

  const explicitDigits = String(props?.metricNumber ?? '').replace(/[^0-9]/g, '');
  const spokenMatch = String(props?.spokenText ?? '').match(/\b(\d{1,4})\s*(%|minutos?|horas?|d[ií]as?|semanas?|a[nñ]os?|pasos?|veces)\b/i);
  const hasRealMetric = Boolean(explicitDigits || spokenMatch);
  const rawNum = explicitDigits || (spokenMatch ? spokenMatch[1] : '');
  const metricUnit = clampStr(
    props?.metricUnit ?? (spokenMatch ? spokenMatch[2] : ''),
    hasRealMetric ? '' : 'CLAVE',
    18
  ).toUpperCase();
  const headline = clampStr(title ?? props?.title, 'PUNTO CENTRAL', 40);
  const nodes = asNodes(props, []).slice(0, 2);

  const digits = rawNum ? rawNum.split('').map((d) => Number(d)) : [];
  const unitP = snappySpring(frame, fps, 14);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: '84px 96px 240px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          gap: 34,
        }}
      >
        <div
          style={{
            fontFamily: FONT_MONO,
            fontSize: 17,
            fontWeight: 700,
            letterSpacing: '0.16em',
            color: themeColor,
            textTransform: 'uppercase',
          }}
        >
          {clampStr(chapterLabel, hasRealMetric ? 'DATO DEL GUION' : 'IDEA CLAVE', 30)}
        </div>

        {/* Mechanical Odometer Drum Row (only displays numbers when genuinely present in script/props) */}
        {hasRealMetric && digits.length > 0 ? (
          <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
            {digits.map((d, idx) => (
              <OdometerDigit key={idx} target={d} delayFrames={4 + idx * 6} color={themeColor} />
            ))}
            {metricUnit ? (
              <div
                style={{
                  marginLeft: 16,
                  fontFamily: theme.displayFont,
                  fontSize: metricUnit.length > 6 ? 62 : 84,
                  fontWeight: 700,
                  color: themeColor,
                  textShadow: `0 0 32px ${themeColor}55`,
                  opacity: unitP,
                  transform: `translateX(${(1 - unitP) * 24}px)`,
                }}
              >
                {metricUnit}
              </div>
            ) : null}
          </div>
        ) : (
          <div
            style={{
              fontFamily: theme.displayFont,
              fontSize: 64,
              fontWeight: 800,
              color: '#FFFFFF',
              textAlign: 'center',
              maxWidth: 1280,
              lineHeight: 1.1,
              opacity: unitP,
            }}
          >
            {headline}
          </div>
        )}

        {/* Supporting context cards */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: `repeat(${nodes.length}, 1fr)`,
            gap: 24,
            width: '100%',
            maxWidth: 1180,
          }}
        >
          {nodes.map((n, i) => {
            const p = snappySpring(frame, fps, 18 + i * 8);
            return (
              <div
                key={i}
                style={{
                  borderRadius: 20,
                  padding: '22px 28px',
                  background: 'rgba(13, 19, 29, 0.88)',
                  border: `1.5px solid ${i === 0 ? themeColor + '66' : 'rgba(255,255,255,0.12)'}`,
                  opacity: p,
                  transform: `translateY(${(1 - p) * 20}px)`,
                }}
              >
                <div style={{ fontSize: 24, fontWeight: 800, color: '#FFFFFF', marginBottom: 6 }}>
                  {n.label}
                </div>
                {n.sublabel ? (
                  <div style={{ fontSize: 19, color: '#CBD5E1', lineHeight: 1.4 }}>{n.sublabel}</div>
                ) : null}
              </div>
            );
          })}
        </div>
      </div>
    </DarkGridCanvas>
  );
};
