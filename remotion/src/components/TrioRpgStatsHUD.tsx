import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { CHARACTER_META, FONT_MONO, usePacingConfig } from './motion/shared';
import type { CharacterId, RpgStatsSpec } from '../types/master';

/**
 * RPG Character Stat Bars HUD ("Dopamina · Fricción · Claridad"):
 * Animates smoothly with spring() when El Ahora, El Mañana or El Hoy enters
 * to visualize the measurable neuro-behavioral impact of the decision on screen.
 */
export const TrioRpgStatsHUD: React.FC<{
  charId: CharacterId;
  stats: RpgStatsSpec;
}> = ({ charId, stats }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { springConfig } = usePacingConfig();
  const meta = CHARACTER_META[charId] ?? CHARACTER_META.EL_HOY;

  const entry = spring({ frame, fps, config: springConfig });
  const barP = spring({ frame: Math.max(0, frame - 8), fps, config: { damping: 16, stiffness: 110, mass: 1.0 } });

  const rows = [
    {
      label: 'DOPAMINA',
      from: stats.prevDopamine ?? 50,
      to: stats.dopamine,
      color: '#FFD60A',
    },
    {
      label: 'FRICCIÓN',
      from: stats.prevFriction ?? 50,
      to: stats.friction,
      color: '#FF4D6D',
    },
    {
      label: 'CLARIDAD',
      from: stats.prevClarity ?? 50,
      to: stats.clarity,
      color: '#00F5D4',
    },
  ];

  return (
    <div
      style={{
        position: 'absolute',
        top: 96,
        left: 48,
        width: 344,
        padding: '18px 22px',
        borderRadius: 20,
        background: 'rgba(9, 13, 21, 0.84)',
        backdropFilter: 'blur(12px)',
        WebkitBackdropFilter: 'blur(12px)',
        border: `1.5px solid ${meta.color}77`,
        boxShadow: `0 18px 44px rgba(0,0,0,0.62), 0 0 24px ${meta.color}22`,
        zIndex: 1850,
        pointerEvents: 'none',
        opacity: entry,
        transform: `translateX(${((1 - entry) * -36).toFixed(1)}px)`,
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginBottom: 14,
          paddingBottom: 10,
          borderBottom: '1px solid rgba(255,255,255,0.10)',
        }}
      >
        <span
          style={{
            fontFamily: FONT_MONO,
            fontSize: 13,
            fontWeight: 700,
            letterSpacing: '0.16em',
            color: meta.color,
            textTransform: 'uppercase',
          }}
        >
          ● {meta.name}
        </span>
        <span
          style={{
            fontFamily: FONT_MONO,
            fontSize: 11,
            fontWeight: 700,
            letterSpacing: '0.14em',
            color: '#94A3B8',
          }}
        >
          ESTADO MENTAL
        </span>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 11 }}>
        {rows.map((r) => {
          const val = Math.round(r.from + (r.to - r.from) * barP);
          const delta = r.to - r.from;
          const arrow = delta > 4 ? '▲' : delta < -4 ? '▼' : '•';
          return (
            <div key={r.label}>
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  marginBottom: 4,
                  fontFamily: FONT_MONO,
                  fontSize: 12,
                  fontWeight: 700,
                }}
              >
                <span style={{ color: '#E2E8F0', letterSpacing: '0.1em' }}>{r.label}</span>
                <span style={{ color: r.color }}>
                  {arrow} {val}%
                </span>
              </div>
              <div
                style={{
                  width: '100%',
                  height: 9,
                  borderRadius: 99,
                  backgroundColor: 'rgba(255,255,255,0.10)',
                  overflow: 'hidden',
                }}
              >
                <div
                  style={{
                    width: `${Math.max(4, Math.min(100, val))}%`,
                    height: '100%',
                    borderRadius: 99,
                    background: `linear-gradient(90deg, ${r.color}BB, ${r.color})`,
                    boxShadow: `0 0 12px ${r.color}88`,
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
