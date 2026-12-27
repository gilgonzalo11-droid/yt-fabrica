import React from 'react';
import { AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DARK_BG,
  FONT_MONO,
  type MotionSceneProps,
  asNodes,
  clampStr,
} from './shared';

const resolveSrc = (src?: string): string => {
  if (!src) return '';
  if (/^https?:\/\//i.test(src) || src.startsWith('data:')) return src;
  return staticFile(src);
};

/**
 * X-Ray / Magnifying Loupe Effect (`clipPath: circle(...)`):
 * Sweeps a glowing diagnostic circle across a 3D character frame; ONLY inside the circle
 * an alternative X-Ray layer reveals jammed gears, overload warnings, and the hidden root cause.
 */
export const XRayLoupeCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const imageSrc = typeof props?.imageSrc === 'string' ? props.imageSrc : '';
  const nodes = asNodes(props, [
    { step: 1, label: 'SOBRECARGA PREFRONTAL', sublabel: 'Engranaje trabado por micro-distracciones' },
  ]);
  const causeLabel = clampStr(title ?? props?.title ?? nodes[0]?.label, 'CAUSA OCULTA: SATURACIÓN', 32).toUpperCase();
  const causeSub = clampStr(nodes[0]?.sublabel, 'Por fuera parece pereza; por dentro el circuito está colapsado.', 68);

  const sweepP = interpolate(frame, [6, Math.max(46, durationInFrames - 12)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.sin),
  });
  // Circle loupe glides smoothly across the character's head/torso area
  const lx = interpolate(sweepP, [0, 0.5, 1], [640, 970, 890]);
  const ly = interpolate(sweepP, [0, 0.5, 1], [430, 390, 445]);
  const radius = 215;
  const gearRot = frame * 1.4;

  return (
    <AbsoluteFill style={{ backgroundColor: DARK_BG, overflow: 'hidden' }}>
      {/* BASE LAYER: Normal 3D Character Scene */}
      {imageSrc ? (
        <Img
          src={resolveSrc(imageSrc)}
          style={{ width: '100%', height: '100%', objectFit: 'cover', filter: 'brightness(0.72)' }}
        />
      ) : (
        <AbsoluteFill style={{ background: 'radial-gradient(circle at 50% 45%, #1E293B, #070A0F 75%)' }} />
      )}

      {/* X-RAY LAYER: Clipped STRICTLY inside the moving magnifying loupe circle! */}
      <AbsoluteFill
        style={{
          clipPath: `circle(${radius}px at ${lx.toFixed(1)}px ${ly.toFixed(1)}px)`,
          WebkitClipPath: `circle(${radius}px at ${lx.toFixed(1)}px ${ly.toFixed(1)}px)`,
          backgroundColor: '#1A0710',
        }}
      >
        {imageSrc ? (
          <Img
            src={resolveSrc(imageSrc)}
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              filter: 'invert(1) hue-rotate(155deg) contrast(1.45) brightness(0.85)',
              opacity: 0.65,
            }}
          />
        ) : null}

        {/* Internal Jammed Gears + Red Diagnostic Grid visible ONLY through X-Ray */}
        <svg width="1920" height="1080" viewBox="0 0 1920 1080" style={{ position: 'absolute', inset: 0 }}>
          <g transform={`translate(${lx.toFixed(1)}, ${ly.toFixed(1)})`}>
            {/* Outer jammed gear */}
            <g transform={`rotate(${gearRot.toFixed(1)})`}>
              <circle cx="-48" cy="-24" r="66" fill="none" stroke="#FF3B5C" strokeWidth="6" strokeDasharray="14 10" />
              <circle cx="-48" cy="-24" r="24" fill="rgba(255,59,92,0.28)" stroke="#FF3B5C" strokeWidth="4" />
            </g>
            {/* Counter-rotating smaller gear */}
            <g transform={`rotate(${(-gearRot * 1.6).toFixed(1)})`}>
              <circle cx="56" cy="36" r="46" fill="none" stroke="#FFD60A" strokeWidth="5" strokeDasharray="10 8" />
              <circle cx="56" cy="36" r="14" fill="rgba(255,214,10,0.35)" stroke="#FFD60A" strokeWidth="3" />
            </g>
            {/* Crosshair reticle */}
            <line x1="-180" y1="0" x2="180" y2="0" stroke="rgba(255,59,92,0.5)" strokeWidth="1.5" strokeDasharray="6 6" />
            <line x1="0" y1="-180" x2="0" y2="180" stroke="rgba(255,59,92,0.5)" strokeWidth="1.5" strokeDasharray="6 6" />
          </g>
        </svg>
      </AbsoluteFill>

      {/* Glowing Loupe Rim + Diagnostic Red Tag Tracking the Loupe */}
      <svg width="1920" height="1080" viewBox="0 0 1920 1080" style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
        <circle cx={lx} cy={ly} r={radius} fill="none" stroke="#FF3B5C" strokeWidth="5" />
        <circle cx={lx} cy={ly} r={radius + 10} fill="none" stroke="rgba(255,59,92,0.45)" strokeWidth="2" strokeDasharray="12 10" />
        <line x1={lx + radius * 0.72} y1={ly - radius * 0.68} x2={lx + radius + 90} y2={ly - radius - 20} stroke="#FF3B5C" strokeWidth="3" />
      </svg>

      {/* Red Root-Cause Callout Box attached to the X-Ray scanner */}
      <div
        style={{
          position: 'absolute',
          left: Math.min(1320, Math.round(lx + radius + 55)),
          top: Math.max(96, Math.round(ly - radius - 78)),
          width: 490,
          padding: '20px 24px',
          borderRadius: 16,
          background: 'rgba(18, 7, 12, 0.94)',
          border: '2px solid #FF3B5C',
          boxShadow: '0 20px 52px rgba(0,0,0,0.75), 0 0 28px rgba(255,59,92,0.35)',
        }}
      >
        <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, letterSpacing: '0.16em', color: '#FF3B5C', marginBottom: 6 }}>
          ● ESCÁNER RAYOS X · CAUSA REAL
        </div>
        <div style={{ fontSize: 25, fontWeight: 800, color: '#FFFFFF', lineHeight: 1.2, marginBottom: 6 }}>
          {causeLabel}
        </div>
        <div style={{ fontSize: 17, color: '#FECDD3', lineHeight: 1.38 }}>{causeSub}</div>
      </div>
    </AbsoluteFill>
  );
};
