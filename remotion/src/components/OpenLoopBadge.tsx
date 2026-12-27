import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { FONT_MONO, clampStr } from './motion/shared';
import type { OpenLoopSpec } from '../types/master';

/**
 * Open Loop Curiosity Anchor ("Indicador de Bucle Abierto"):
 * Displays a discreet locked mini-pill in the bottom-left during the build-up
 * between startSec and unlockSec, then animates a glowing green UNLOCK burst
 * for 3.6s right when the payoff arrives!
 */
export const OpenLoopBadge: React.FC<{ openLoop?: OpenLoopSpec }> = ({ openLoop }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (!openLoop) return null;

  const nowSec = frame / Math.max(1, fps);
  const { startSec, unlockSec, label } = openLoop;
  const endShowSec = unlockSec + 3.6;
  if (nowSec < startSec || nowSec > endShowSec) return null;

  const isUnlocked = nowSec >= unlockSec;
  const unlockLocalF = Math.max(0, frame - Math.round(unlockSec * fps));
  const unlockPop = isUnlocked
    ? spring({ frame: unlockLocalF, fps, config: { damping: 10, stiffness: 200, mass: 0.7 } })
    : 0;

  // Keep locked indicator super discreet (pulses softly on 22s intervals or transitions so it never annoys)
  const lockedPulse = 0.72 + Math.sin(frame / 28) * 0.14;
  const fadeOut = isUnlocked
    ? interpolate(nowSec, [endShowSec - 0.6, endShowSec], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
    : interpolate(nowSec, [startSec, startSec + 0.5], [0, lockedPulse], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  const col = isUnlocked ? '#00F5D4' : '#FFD60A';

  return (
    <div
      style={{
        position: 'absolute',
        left: 42,
        bottom: 250,
        zIndex: 2210,
        pointerEvents: 'none',
        opacity: fadeOut,
        transform: `scale(${(isUnlocked ? 0.94 + 0.1 * unlockPop : 1).toFixed(3)})`,
      }}
    >
      <div
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 10,
          padding: '8px 18px',
          borderRadius: 999,
          background: isUnlocked ? 'rgba(0, 245, 212, 0.18)' : 'rgba(10, 14, 22, 0.80)',
          backdropFilter: 'blur(10px)',
          border: `1.5px solid ${col}${isUnlocked ? 'EE' : '77'}`,
          boxShadow: isUnlocked ? `0 0 28px ${col}66` : '0 10px 26px rgba(0,0,0,0.45)',
          fontFamily: FONT_MONO,
          fontSize: 13,
          fontWeight: 800,
          letterSpacing: '0.14em',
          color: col,
        }}
      >
        <span>{isUnlocked ? '🔓 DESTRABADO:' : '🔒 PENDIENTE:'}</span>
        <span style={{ color: '#FFFFFF' }}>{clampStr(label, 'LA CLAVE FINAL', 24)}</span>
      </div>
    </div>
  );
};
