import React from 'react';
import { AbsoluteFill, Img, Loop, OffthreadVideo, staticFile, useVideoConfig } from 'remotion';
import { useThemeSpec } from './motion/shared';
import type { VideoThemeId } from '../types/master';

// SVG feColorMatrix values mapping luminance smoothly from theme shadow -> theme highlight
const DUOTONE_MATRICES: Record<VideoThemeId, string> = {
  // Deep midnight #0B0F19 -> luminous mint teal #00F5D4
  focus: '0.02 0 0 0 0.04   0.52 0.38 0.12 0 0.06   0.46 0.34 0.18 0 0.09   0 0 0 1 0',
  // Warm charcoal #121110 -> amber gold #F59E0B
  stoic: '0.58 0.34 0.10 0 0.07   0.38 0.24 0.08 0 0.06   0.06 0.04 0.04 0 0.05   0 0 0 1 0',
  // Deep violet #130B1E -> neon purple #9D4EDD
  dopamine: '0.38 0.22 0.10 0 0.08   0.18 0.12 0.06 0 0.04   0.52 0.32 0.16 0 0.12   0 0 0 1 0',
  // Engineering blue #0A2540 -> crisp cyan blueprint #38BDF8
  blueprint: '0.08 0.06 0.04 0 0.04   0.38 0.32 0.14 0 0.14   0.54 0.38 0.22 0 0.24   0 0 0 1 0',
  // Matte chalkboard #161B1A -> soft chalk white #E2E8F0
  chalkboard: '0.42 0.32 0.14 0 0.08   0.44 0.34 0.14 0 0.09   0.42 0.32 0.14 0 0.09   0 0 0 1 0',
};

const isVideoPath = (src: string): boolean => /\.(?:mp4|webm|mov|m4v)(?:\?|$)/i.test(src);

const resolveSrc = (src: string): string =>
  /^https?:\/\//i.test(src) || src.startsWith('data:') ? src : staticFile(src);

/**
 * Real B-Roll Stock Layer with Theme-Locked SVG Duotone Filter:
 * Uses <OffthreadVideo muted loop> (never <Video>) so FFmpeg decodes off the main thread
 * without frame desync, tinted strictly into the active video theme palette.
 */
export const DuotoneBrollLayer: React.FC<{
  src?: string;
  opacity?: number;
}> = ({ src, opacity = 0.34 }) => {
  const theme = useThemeSpec();
  const { fps } = useVideoConfig();
  if (!src) return null;

  const filterId = `reiniciaDuotone_${theme.id}`;
  const matrix = DUOTONE_MATRICES[theme.id] ?? DUOTONE_MATRICES.focus;
  const resolved = resolveSrc(src);

  return (
    <AbsoluteFill style={{ pointerEvents: 'none', overflow: 'hidden', opacity }}>
      <svg width="0" height="0" style={{ position: 'absolute' }}>
        <defs>
          <filter id={filterId}>
            <feColorMatrix type="saturate" values="0" result="gray" />
            <feColorMatrix in="gray" type="matrix" values={matrix} />
          </filter>
        </defs>
      </svg>
      <AbsoluteFill style={{ filter: `url(#${filterId}) contrast(1.12)` }}>
        {isVideoPath(src) ? (
          <Loop durationInFrames={Math.max(30, Math.round(fps * 12))}>
            <OffthreadVideo
              src={resolved}
              muted
              style={{ width: '100%', height: '100%', objectFit: 'cover' }}
            />
          </Loop>
        ) : (
          <Img src={resolved} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
        )}
      </AbsoluteFill>
      <AbsoluteFill
        style={{
          background: 'radial-gradient(ellipse at center, transparent 35%, rgba(7, 10, 15, 0.78) 100%)',
        }}
      />
    </AbsoluteFill>
  );
};
