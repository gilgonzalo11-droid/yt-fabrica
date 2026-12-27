import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';

/**
 * Computes physical micro camera shake (3-5px decaying oscillation over 6 frames)
 * for script punches, landing stamps, big numbers, and dramatic hits.
 */
export function getCameraShakeStyle(
  localFrame: number,
  triggerFrame = 0,
  durationFrames = 6,
  amplitudePx = 4.5
): React.CSSProperties {
  const dt = localFrame - triggerFrame;
  if (dt < 0 || dt >= durationFrames) return {};
  const decay = 1 - dt / durationFrames;
  const dx = Math.sin(dt * 2.8) * amplitudePx * decay;
  const dy = Math.cos(dt * 3.5) * (amplitudePx * 0.72) * decay;
  return {
    transform: `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px)`,
  };
}

/**
 * 2-frame crisp white optical flash (12-15% opacity) on hard transitions or impact hits.
 */
export const ImpactFlashOverlay: React.FC<{ triggerFrame?: number; peakOpacity?: number }> = ({
  triggerFrame = 0,
  peakOpacity = 0.14,
}) => {
  const frame = useCurrentFrame();
  const dt = frame - triggerFrame;
  if (dt < 0 || dt > 2) return null;
  const op = dt === 0 ? peakOpacity : dt === 1 ? peakOpacity * 0.65 : peakOpacity * 0.22;
  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#FFFFFF',
        opacity: op,
        pointerEvents: 'none',
        zIndex: 2350,
      }}
    />
  );
};
