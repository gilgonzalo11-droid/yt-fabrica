import React from 'react';
import { Easing, interpolate, random, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  SafeAreaFrame,
  type MotionSceneProps,
  clampStr,
  usePacingSpring,
  useThemeSpec,
  useVideoSeed,
} from './shared';

/**
 * GitHub-Style Habit Streak Heatmap ("Mapa de calor de racha"):
 * 91 daily tiles (13 weeks x 7 days) lighting up in glowing mint at accelerating compound
 * speed — demonstrating visually that ONE single red miss day never breaks the year.
 */
export const StreakHeatmapCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const videoSeed = useVideoSeed();

  const headline = clampStr(title ?? props?.title, 'INTERÉS COMPUESTO EN 90 DÍAS', 34);
  const headP = usePacingSpring(2);

  const totalCells = 91; // 13 cols x 7 rows
  const missIdx = 44; // One isolated red day right in the middle
  const fillEnd = Math.max(40, Math.round(durationInFrames * 0.72));
  const litProgress = interpolate(frame, [8, fillEnd], [0, totalCells], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.in(Easing.quad), // Accelerating compound momentum!
  });
  const litCount = Math.floor(litProgress);
  const showMissBadge = litCount >= missIdx + 4;

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', opacity: headP }}>
          <div>
            <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.18em', color: '#00F5D4', marginBottom: 6 }}>
              MAPA DE CONSISTENCIA · 13 SEMANAS
            </div>
            <div style={{ fontFamily: theme.displayFont, fontSize: 52, fontWeight: 800, color: '#FFFFFF' }}>
              {headline}
            </div>
          </div>
          <div style={{ textAlign: 'right' }}>
            <div style={{ fontFamily: FONT_MONO, fontSize: 44, fontWeight: 800, color: '#00F5D4', lineHeight: 1 }}>
              {Math.max(0, litCount - (litCount > missIdx ? 1 : 0))} / 91
            </div>
            <div style={{ fontFamily: FONT_MONO, fontSize: 16, color: '#94A3B8', letterSpacing: '0.14em' }}>
              DÍAS CUMPLIDOS
            </div>
          </div>
        </div>

        {/* 13 x 7 GitHub-style Matrix */}
        <div
          style={{
            padding: '32px 36px',
            borderRadius: 26,
            background: 'rgba(13, 19, 29, 0.90)',
            border: '1.5px solid rgba(255,255,255,0.12)',
            boxShadow: '0 26px 64px rgba(0,0,0,0.65)',
            display: 'grid',
            gridTemplateColumns: 'repeat(13, 62px)',
            gap: 12,
          }}
        >
          {Array.from({ length: totalCells }, (_, idx) => {
            const isLit = idx < litCount;
            const isMiss = idx === missIdx;
            const intensity = 0.55 + random(`${videoSeed}-hm-${idx}`) * 0.45;
            const bg = !isLit
              ? 'rgba(255,255,255,0.06)'
              : isMiss
                ? '#FF4D6D'
                : `rgba(0, 245, 212, ${intensity.toFixed(2)})`;
            return (
              <div
                key={idx}
                style={{
                  width: 62,
                  height: 48,
                  borderRadius: 10,
                  backgroundColor: bg,
                  border: isMiss && isLit ? '2px solid #FFFFFF' : '1px solid rgba(255,255,255,0.08)',
                  boxShadow: isLit ? (isMiss ? '0 0 22px rgba(255,77,109,0.85)' : '0 0 12px rgba(0,245,212,0.32)') : 'none',
                }}
              />
            );
          })}
        </div>

        {/* Compound lesson callout */}
        <div
          style={{
            padding: '14px 28px',
            borderRadius: 999,
            background: showMissBadge ? 'rgba(255, 77, 109, 0.14)' : 'rgba(255,255,255,0.06)',
            border: `1.5px solid ${showMissBadge ? '#FF4D6D' : 'rgba(255,255,255,0.12)'}`,
            fontFamily: FONT_MONO,
            fontSize: 17,
            fontWeight: 700,
            color: showMissBadge ? '#FECDD3' : '#CBD5E1',
            opacity: showMissBadge ? 1 : 0.65,
          }}
        >
          <span style={{ color: '#FF4D6D', marginRight: 10 }}>■</span>
          1 día fallado en rojo NO arruina tu sistema — lo que importa es nunca fallar dos veces seguidas
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
