import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  type MotionSceneProps,
  clampStr,
  usePacingConfig,
  usePacingSpring,
  useThemeSpec,
} from './shared';

/**
 * Cumulative Video Progress Checklist ("Checklist acumulada del video"):
 * Brief 2.5-4s milestone card shown when completing a major chapter/principle.
 * Checks off the newly finished principle LIVE with an animated green checkmark & glow burst.
 */
export const ChapterChecklistCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();
  const { springConfig } = usePacingConfig();

  const rawItems = Array.isArray(props?.checklistItems)
    ? (props.checklistItems as string[]).map((x) => clampStr(x, 'Principio del sistema', 44))
    : ['Entender el mecanismo', 'Identificar la señal', 'Rediseñar el entorno', 'Sostener la identidad'];
  const items = rawItems.slice(0, 6);
  const completedIdx = Math.max(0, Math.min(items.length - 1, Number(props?.completedIndex ?? 0)));
  const headline = clampStr(title ?? props?.title, 'AVANCE DEL SISTEMA', 34);

  const headP = usePacingSpring(2);
  const checkDraw = interpolate(frame, [16, 34], [60, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const burstOp = interpolate(frame, [18, 28, 46], [0, 0.85, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const progressPct = Math.round(((completedIdx + 1) / Math.max(1, items.length)) * 100);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: '86px 150px 210px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          gap: 24,
        }}
      >
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'flex-end',
            opacity: headP,
            transform: `translateY(${((1 - headP) * 18).toFixed(1)}px)`,
          }}
        >
          <div>
            <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.18em', color: '#22C55E', marginBottom: 6 }}>
              BLOQUE COMPLETADO · {completedIdx + 1} DE {items.length}
            </div>
            <div style={{ fontFamily: theme.displayFont, fontSize: 52, fontWeight: 800, color: '#FFFFFF', lineHeight: 1.05 }}>
              {headline}
            </div>
          </div>
          <div style={{ fontFamily: FONT_MONO, fontSize: 28, fontWeight: 800, color: '#22C55E' }}>
            {progressPct}%
          </div>
        </div>

        {/* Overall progress bar */}
        <div style={{ width: '100%', height: 10, borderRadius: 99, background: 'rgba(255,255,255,0.10)', overflow: 'hidden' }}>
          <div
            style={{
              width: `${interpolate(frame, [6, 32], [Math.max(0, (completedIdx / Math.max(1, items.length)) * 100), progressPct], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }).toFixed(1)}%`,
              height: '100%',
              background: 'linear-gradient(90deg, #00F5D4, #22C55E)',
              boxShadow: '0 0 18px #22C55E88',
            }}
          />
        </div>

        {/* Cumulative principle checklist */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {items.map((label, idx) => {
            const isPast = idx < completedIdx;
            const isJustDone = idx === completedIdx;
            const isFuture = idx > completedIdx;
            const rowP = spring({ frame: Math.max(0, frame - (4 + idx * 3)), fps, config: springConfig });
            const checkedColor = '#22C55E';

            return (
              <div
                key={idx}
                style={{
                  position: 'relative',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 20,
                  padding: '16px 24px',
                  borderRadius: 18,
                  background: isJustDone ? 'rgba(34, 197, 94, 0.14)' : 'rgba(13, 19, 29, 0.84)',
                  border: `1.5px solid ${isJustDone ? checkedColor : isPast ? 'rgba(34, 197, 94, 0.42)' : 'rgba(255,255,255,0.09)'}`,
                  boxShadow: isJustDone ? `0 16px 38px rgba(0,0,0,0.55), 0 0 ${Math.round(20 + burstOp * 32)}px rgba(34,197,94,0.38)` : 'none',
                  opacity: rowP * (isFuture ? 0.45 : 1),
                  transform: `scale(${isJustDone ? (1 + burstOp * 0.025).toFixed(4) : 1})`,
                }}
              >
                <div
                  style={{
                    width: 40,
                    height: 40,
                    borderRadius: 12,
                    flexShrink: 0,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    backgroundColor: isPast || (isJustDone && frame >= 16) ? checkedColor : 'transparent',
                    border: `2px solid ${isFuture ? 'rgba(255,255,255,0.24)' : checkedColor}`,
                  }}
                >
                  {isPast ? (
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                      <path d="M5 12.5L9.8 17.3L19 7" stroke="#070A0F" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                  ) : isJustDone ? (
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                      <path
                        d="M5 12.5L9.8 17.3L19 7"
                        stroke="#070A0F"
                        strokeWidth="3.2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeDasharray={60}
                        strokeDashoffset={checkDraw}
                      />
                    </svg>
                  ) : (
                    <span style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, color: '#64748B' }}>
                      {idx + 1}
                    </span>
                  )}
                </div>

                <div
                  style={{
                    fontSize: 25,
                    fontWeight: isJustDone ? 800 : 600,
                    color: isFuture ? '#94A3B8' : '#FFFFFF',
                    flex: 1,
                  }}
                >
                  {label}
                </div>

                {isJustDone ? (
                  <span
                    style={{
                      fontFamily: FONT_MONO,
                      fontSize: 16,
                      fontWeight: 800,
                      letterSpacing: '0.14em',
                      color: '#22C55E',
                      padding: '5px 14px',
                      borderRadius: 999,
                      background: 'rgba(34, 197, 94, 0.18)',
                    }}
                  >
                    ✓ LISTO
                  </span>
                ) : null}
              </div>
            );
          })}
        </div>
      </div>
    </DarkGridCanvas>
  );
};
