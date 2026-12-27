import React from 'react';
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  FONT_BEBAS,
  FONT_MONO,
  clampStr,
  fitFontSize,
  usePacingSpring,
  useThemeSpec,
} from './motion/shared';
import type { IntroVariant, ThemeColor } from '../types/master';

/**
 * 3 Rotated Intro Templates overlaid cleanly across the opening 3.8s (zero dead black cards):
 * - 'trio_conflict': Direct full 3D conflict frame (zero overlay clutter)
 * - 'question_hook': Giant bold opening hook question over subtle atmospheric scrim
 * - 'stat_counter': Rolling kinetic counter hook floating cleanly over the opening shot
 */
export const IntroHookOverlay: React.FC<{
  variant?: IntroVariant;
  hookText?: string;
  accent: ThemeColor;
}> = ({ variant = 'trio_conflict', hookText, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();
  const entry = usePacingSpring(2);

  if (variant === 'trio_conflict') return null;
  const explicitHook = String(hookText || '').trim();
  if (!explicitHook) return null;
  const endFrame = Math.round(fps * 3.8);
  if (frame > endFrame) return null;

  const exitOp = interpolate(frame, [endFrame - 14, endFrame], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  if (variant === 'stat_counter') {
    const numMatch = String(hookText || '').match(/\b(\d{1,3})\s*(%|d[ií]as?|semanas?|minutos?|horas?)/i);
    const targetVal = numMatch ? Math.max(1, Number(numMatch[1])) : 92;
    const unit = numMatch ? numMatch[2].toUpperCase() : '%';
    const curVal = Math.round(
      interpolate(frame, [4, 48], [0, targetVal], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: Easing.out(Easing.cubic),
      })
    );
    const caption = clampStr(hookText, 'EL SISTEMA QUE CAMBIA TU DÍA', 52);

    return (
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          zIndex: 1900,
          justifyContent: 'center',
          alignItems: 'center',
          paddingBottom: 250,
          opacity: entry * exitOp,
          background: 'radial-gradient(circle at 50% 45%, rgba(7,10,15,0.68), rgba(7,10,15,0.28) 70%)',
        }}
      >
        <div
          style={{
            padding: '28px 54px',
            borderRadius: 26,
            background: 'rgba(8, 12, 20, 0.86)',
            border: `2px solid ${accent}`,
            boxShadow: `0 26px 64px rgba(0,0,0,0.72), 0 0 42px ${accent}33`,
            textAlign: 'center',
            transform: `scale(${(0.9 + 0.1 * entry).toFixed(3)})`,
          }}
        >
          <div style={{ fontFamily: FONT_MONO, fontSize: 15, fontWeight: 700, letterSpacing: '0.2em', color: accent }}>
            DATO REAL
          </div>
          <div style={{ fontFamily: FONT_BEBAS, fontSize: 138, lineHeight: 0.98, color: '#FFFFFF' }}>
            {curVal}
            <span style={{ color: accent, marginLeft: 8 }}>{unit}</span>
          </div>
          <div style={{ fontFamily: theme.bodyFont, fontSize: 24, fontWeight: 600, color: '#CBD5E1', marginTop: 6 }}>
            {caption}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  // 'question_hook': Giant high-contrast opening hook question (no extra characters competing)
  const qRaw = clampStr(hookText, '¿POR QUÉ SIEMPRE VOLVÉS AL MISMO HÁBITO?', 58);
  const qText = qRaw.endsWith('?') ? qRaw : `¿${qRaw.replace(/^[¿?]+/, '')}?`;
  const qSize = fitFontSize(qText, 86, 1460, 2, 48);

  return (
    <AbsoluteFill
      style={{
        pointerEvents: 'none',
        zIndex: 1900,
        justifyContent: 'center',
        alignItems: 'center',
        padding: '0 130px 250px',
        textAlign: 'center',
        opacity: entry * exitOp,
        background: 'rgba(7, 10, 15, 0.62)',
        backdropFilter: 'blur(6px)',
      }}
    >
      <div
        style={{
          fontFamily: theme.displayFont,
          fontSize: qSize,
          fontWeight: 800,
          lineHeight: 1.06,
          color: '#FFFFFF',
          textShadow: `0 14px 48px rgba(0,0,0,0.9), 0 0 32px ${accent}33`,
          transform: `translateY(${((1 - entry) * 32).toFixed(1)}px)`,
          maxWidth: 1540,
        }}
      >
        {qText}
      </div>
      <div
        style={{
          width: Math.round(240 * entry),
          height: 5,
          borderRadius: 4,
          backgroundColor: accent,
          marginTop: 24,
          boxShadow: `0 0 22px ${accent}`,
        }}
      />
    </AbsoluteFill>
  );
};
