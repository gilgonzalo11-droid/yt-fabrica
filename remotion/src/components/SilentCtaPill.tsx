import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { FONT_MONO } from './motion/shared';

/**
 * Silent Retention-Friendly Micro-CTA Pill:
 * Slides cleanly into the bottom-right for 3.6 seconds around minute 5-6
 * without interrupting the narrator's speech or flow.
 */
export const SilentCtaPill: React.FC<{ triggerSec?: number; handle?: string }> = ({
  triggerSec,
  handle = '@ReiniciaHoy',
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (!triggerSec || triggerSec <= 30) return null;

  const startF = Math.round(triggerSec * fps);
  const durF = Math.round(3.6 * fps);
  const dt = frame - startF;
  if (dt < 0 || dt > durF) return null;

  const enterP = spring({ frame: dt, fps, config: { damping: 14, stiffness: 160, mass: 0.85 } });
  const exitOp = interpolate(dt, [durF - 14, durF], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const dotPulse = 0.55 + Math.sin(dt / 6) * 0.45;

  return (
    <div
      style={{
        position: 'absolute',
        right: 44,
        bottom: 250,
        zIndex: 2240,
        pointerEvents: 'none',
        opacity: enterP * exitOp,
        transform: `translateY(${((1 - enterP) * 28).toFixed(1)}px)`,
      }}
    >
      <div
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 12,
          padding: '10px 20px',
          borderRadius: 999,
          background: 'rgba(10, 15, 24, 0.88)',
          backdropFilter: 'blur(12px)',
          border: '1.5px solid rgba(0, 245, 212, 0.72)',
          boxShadow: '0 14px 36px rgba(0,0,0,0.6), 0 0 22px rgba(0,245,212,0.25)',
          fontFamily: FONT_MONO,
          fontSize: 15,
          fontWeight: 800,
          color: '#FFFFFF',
        }}
      >
        <span
          style={{
            width: 10,
            height: 10,
            borderRadius: 99,
            backgroundColor: '#00F5D4',
            opacity: dotPulse,
            boxShadow: '0 0 12px #00F5D4',
          }}
        />
        <span>{handle}</span>
        <span
          style={{
            padding: '4px 12px',
            borderRadius: 99,
            backgroundColor: '#00F5D4',
            color: '#070A0F',
            fontSize: 12,
            letterSpacing: '0.14em',
          }}
        >
          SUSCRIBITE
        </span>
      </div>
    </div>
  );
};
