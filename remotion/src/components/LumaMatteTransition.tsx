import React from 'react';
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from 'remotion';
import type { ThemeColor } from '../types/master';

/**
 * Artisanal Ink / Paper Luma Matte Act Transition:
 * Organic expanding ink-wash sweep + textured light matte across 14 frames
 * between major acts so chapter breaks feel crafted rather than cold digital cuts.
 */
export const LumaMatteTransition: React.FC<{ accent: ThemeColor }> = ({ accent }) => {
  const frame = useCurrentFrame();
  if (frame > 14) return null;

  const p = interpolate(frame, [0, 14], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const radiusPct = interpolate(p, [0, 1], [0, 145]);
  const ringOpacity = interpolate(p, [0, 0.35, 1], [0.92, 0.75, 0]);

  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 1820, overflow: 'hidden' }}>
      {/* Organic radial ink matte opening from center */}
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 50%, transparent ${Math.max(0, radiusPct - 24).toFixed(1)}%, ${accent}44 ${Math.max(0, radiusPct - 8).toFixed(1)}%, #05070B ${radiusPct.toFixed(1)}%)`,
          opacity: ringOpacity,
        }}
      />
      {/* Subtle tactile paper grain sweep */}
      <svg width="100%" height="100%" style={{ opacity: ringOpacity * 0.25 }}>
        <filter id="lumaMattePaper">
          <feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="3" seed="11" />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="100%" height="100%" filter="url(#lumaMattePaper)" />
      </svg>
    </AbsoluteFill>
  );
};
