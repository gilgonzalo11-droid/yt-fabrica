import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import type { TextureOverlayId } from '../types/master';

/**
 * Ultra-lightweight reusable texture overlays rotated per video:
 * - film_grain: subtle animated analog film grain (mix-blend-mode: overlay)
 * - light_leak: drifting warm corner optical light leak (mix-blend-mode: screen)
 * - paper_wrinkle: subtle organic paper fiber vignette (mix-blend-mode: overlay)
 */
export const TextureOverlayLayer: React.FC<{ variant?: TextureOverlayId }> = ({
  variant = 'film_grain',
}) => {
  const frame = useCurrentFrame();

  if (variant === 'light_leak') {
    const driftX = Math.sin(frame / 75) * 4;
    const driftY = Math.cos(frame / 90) * 3;
    const alpha = 0.11 + Math.sin(frame / 55) * 0.035;
    return (
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          zIndex: 2300,
          mixBlendMode: 'screen',
          background: `
            radial-gradient(ellipse 46% 38% at ${(92 + driftX).toFixed(1)}% ${(8 + driftY).toFixed(1)}%, rgba(255, 162, 66, ${alpha.toFixed(3)}) 0%, rgba(255, 77, 109, ${(alpha * 0.45).toFixed(3)}) 38%, transparent 74%),
            radial-gradient(ellipse 32% 28% at ${(6 - driftX).toFixed(1)}% ${(94 - driftY).toFixed(1)}%, rgba(0, 245, 212, ${(alpha * 0.45).toFixed(3)}) 0%, transparent 70%)
          `,
        }}
      />
    );
  }

  if (variant === 'paper_wrinkle') {
    return (
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          zIndex: 2300,
          opacity: 0.06,
          backgroundImage:
            'repeating-linear-gradient(12deg, rgba(255,255,255,0.08) 0px, rgba(255,255,255,0.08) 1px, transparent 1px, transparent 18px), radial-gradient(ellipse at center, transparent 58%, rgba(0,0,0,0.45) 100%)',
        }}
      />
    );
  }

  // P2.3 fast cinematic micro-grain (replaces expensive full-screen CPU SVG <feTurbulence> filter while preserving subtle texture)
  const grainStep = Math.floor(frame / 3) % 8;
  const posX = (grainStep * 29) % 64;
  const posY = (grainStep * 47) % 64;
  return (
    <AbsoluteFill
      style={{
        pointerEvents: 'none',
        zIndex: 2300,
        opacity: 0.045,
        backgroundImage:
          'radial-gradient(rgba(255,255,255,0.45) 0.75px, transparent 0.75px), radial-gradient(rgba(255,255,255,0.28) 0.75px, transparent 0.75px)',
        backgroundSize: '24px 24px, 32px 32px',
        backgroundPosition: `${posX}px ${posY}px, ${64 - posX}px ${64 - posY}px`,
      }}
    />
  );
};
