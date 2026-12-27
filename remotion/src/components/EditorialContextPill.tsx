import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { FONT_MONO } from './motion/shared';
import type { EditorialTag, SceneSegment } from '../types/master';

const TAG_COLOR: Record<EditorialTag, string> = {
  NEUROCIENCIA: '#00F5D4',
  'ERROR COMÚN': '#FF4D6D',
  'CASO REAL': '#FFD60A',
  'ACCIÓN HOY': '#22C55E',
  SISTEMA: '#9D4EDD',
};

/**
 * Compact Editorial Context Pill top-left ("NEUROCIENCIA", "ERROR COMÚN", "CASO REAL", "ACCIÓN HOY"):
 * Silently orients the viewer without adding heavy chrome.
 */
export const EditorialContextPill: React.FC<{ segments: SceneSegment[] }> = ({ segments }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowSec = frame / Math.max(1, fps);

  if (nowSec < 14.0) return null;
  const activeSeg = segments.find((s) => nowSec >= s.start_sec && nowSec <= s.end_sec + 0.05);
  if (
    !activeSeg?.editorial_tag ||
    activeSeg.is_title_card ||
    activeSeg.letterbox ||
    activeSeg.remotion_component === 'OutroEndScreen' ||
    activeSeg.remotion_component === 'CoverDepthTitle' ||
    activeSeg.remotion_component === 'FreezeFrameAnnotation'
  ) {
    return null;
  }

  const tag = activeSeg.editorial_tag;
  const col = TAG_COLOR[tag] || '#00F5D4';
  const localSec = nowSec - activeSeg.start_sec;
  const op = interpolate(localSec, [0, 0.25], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <div
      style={{
        position: 'absolute',
        top: 22,
        left: 42,
        zIndex: 2220,
        pointerEvents: 'none',
        opacity: op,
      }}
    >
      <div
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 10,
          padding: '7px 16px',
          borderRadius: 999,
          background: 'rgba(7, 10, 15, 0.78)',
          backdropFilter: 'blur(10px)',
          WebkitBackdropFilter: 'blur(10px)',
          border: `1.5px solid ${col}88`,
          boxShadow: '0 8px 24px rgba(0,0,0,0.45)',
          fontFamily: FONT_MONO,
          fontSize: 13,
          fontWeight: 800,
          letterSpacing: '0.16em',
          color: col,
        }}
      >
        <span style={{ width: 8, height: 8, borderRadius: 99, backgroundColor: col, boxShadow: `0 0 8px ${col}` }} />
        {tag}
      </div>
    </div>
  );
};
