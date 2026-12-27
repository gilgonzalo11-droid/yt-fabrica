import React from 'react';
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DARK_BG,
  FONT_DISPLAY,
  FONT_MONO,
  type MotionSceneProps,
  asNodes,
  clampStr,
  fitFontSize,
  snappySpring,
  useThemeSpec,
} from './shared';
import { RoughHandArrow, RoughHandCircle } from './RoughOverlay';

const resolveSrc = (src?: string): string => {
  if (!src) return '';
  if (/^https?:\/\//i.test(src) || src.startsWith('data:')) return src;
  return staticFile(src);
};

/**
 * Freeze-Frame + Hand-Drawn RoughJS Annotation Pattern Interrupt:
 * Locks the 3D scene onto grayscale high-contrast with a brief shutter flash,
 * draws a red roughjs hand-drawn circle + curved arrow pointing to the mistake,
 * and stamps an editorial callout badge.
 */
export const FreezeFrameAnnotation: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();

  const imageSrc = typeof props?.imageSrc === 'string' ? props.imageSrc : '';
  const nodes = asNodes(props, [
    { step: 1, label: 'Acá es donde perdés el día', sublabel: 'El piloto automático decide antes que vos.' },
  ]);
  const callout = clampStr(title ?? props?.title ?? nodes[0]?.label, 'ACÁ ES DONDE PERDÉS EL DÍA', 36);
  const subNote = clampStr(nodes[0]?.sublabel, 'Congelá este instante: el impulso actúa sin pedir permiso.', 68);

  // First 5 frames: live color; frame 6: shutter flash -> grayscale freeze lock
  const freezeProg = interpolate(frame, [4, 9], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const flashOp = interpolate(frame, [5, 7, 12], [0, 0.55, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const zoomLock = interpolate(frame, [0, 12], [1.03, 1.09], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  const circleProg = interpolate(frame, [10, 32], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const arrowProg = interpolate(frame, [18, 42], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const badgeP = snappySpring(frame, fps, 14);
  const calloutSize = fitFontSize(callout, 48, 520, 2, 28);

  return (
    <AbsoluteFill style={{ backgroundColor: DARK_BG, overflow: 'hidden', fontFamily: theme.bodyFont }}>
      {/* Frozen 3D image snapping to high-contrast monochrome */}
      {imageSrc ? (
        <Img
          src={resolveSrc(imageSrc)}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            transform: `scale(${zoomLock.toFixed(4)})`,
            filter: `grayscale(${Math.round(freezeProg * 100)}%) contrast(${(1 + freezeProg * 0.22).toFixed(2)}) brightness(${(1 - freezeProg * 0.16).toFixed(2)})`,
          }}
        />
      ) : (
        <AbsoluteFill
          style={{
            background: `radial-gradient(circle at 42% 48%, rgba(255, 59, 92, 0.24), #090C12 72%)`,
          }}
        />
      )}

      {/* Dark vignette for high annotation legibility */}
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(circle at 40% 48%, transparent 28%, rgba(5, 7, 11, 0.72) 100%)',
        }}
      />

      {/* Hand-drawn roughjs marker circle + curved arrow */}
      <svg
        width="1920"
        height="1080"
        viewBox="0 0 1920 1080"
        style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}
      >
        <RoughHandCircle cx={740} cy={475} rx={215} ry={175} color="#FF3B5C" strokeWidth={5.5} progress={circleProg} seed={19} />
        <RoughHandArrow x1={1220} y1={315} x2={955} y2={425} color="#FF3B5C" strokeWidth={6} progress={arrowProg} seed={29} />
      </svg>

      {/* Top-left VCR PAUSE stamp */}
      <div
        style={{
          position: 'absolute',
          top: 96,
          left: 72,
          display: 'inline-flex',
          alignItems: 'center',
          gap: 12,
          padding: '8px 18px',
          borderRadius: 10,
          background: 'rgba(10, 12, 18, 0.84)',
          border: '1.5px solid rgba(255, 59, 92, 0.75)',
          fontFamily: FONT_MONO,
          fontSize: 16,
          fontWeight: 700,
          letterSpacing: '0.16em',
          color: '#FF3B5C',
          opacity: freezeProg,
        }}
      >
        <span style={{ display: 'inline-block', width: 10, height: 10, borderRadius: 99, background: '#FF3B5C' }} />
        PAUSA · PUNTO CRÍTICO
      </div>

      {/* Right hand-annotated editorial callout card */}
      <div
        style={{
          position: 'absolute',
          right: 84,
          top: 220,
          width: 610,
          padding: '30px 34px',
          borderRadius: 20,
          background: 'rgba(12, 14, 20, 0.92)',
          border: '2px solid #FF3B5C',
          boxShadow: '0 24px 64px rgba(0, 0, 0, 0.78), 0 0 32px rgba(255, 59, 92, 0.25)',
          transform: `rotate(-1.4deg) scale(${(0.86 + 0.14 * badgeP).toFixed(3)})`,
          opacity: badgeP,
        }}
      >
        <div
          style={{
            fontFamily: FONT_MONO,
            fontSize: 16,
            fontWeight: 700,
            letterSpacing: '0.14em',
            color: '#FF3B5C',
            marginBottom: 10,
          }}
        >
          DETALLE DETECTADO
        </div>
        <div
          style={{
            fontFamily: FONT_DISPLAY,
            fontSize: calloutSize,
            lineHeight: 1.06,
            color: '#FFFFFF',
            textTransform: 'uppercase',
            marginBottom: 14,
          }}
        >
          {callout}
        </div>
        <div
          style={{
            fontSize: 22,
            lineHeight: 1.42,
            color: '#CBD5E1',
            borderLeft: `3px solid ${themeColor}`,
            paddingLeft: 14,
          }}
        >
          {subNote}
        </div>
      </div>

      {/* Brief camera shutter flash */}
      {flashOp > 0.01 ? (
        <AbsoluteFill style={{ backgroundColor: '#FFFFFF', opacity: flashOp, pointerEvents: 'none' }} />
      ) : null}
    </AbsoluteFill>
  );
};
