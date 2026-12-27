import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  MaskReveal,
  SafeAreaFrame,
  type MotionSceneProps,
  asNodes,
  clampStr,
  explicitStr,
  fitFontSize,
  usePacingConfig,
  useThemeSpec,
} from './shared';

/**
 * Visual Open-Loop Locked Cards Deck ("Tarjetas bloqueadas"):
 * - Preview mode (unlockStep < 0, opening 35s): displays all 4-5 keys of the video in a row
 *   as blurred locked cards with padlocks so viewers stay to see every unlock.
 * - Unlock Flash mode (unlockStep >= 0): flashes open padlock #unlockStep in glowing teal,
 *   unblurring that chapter's title while future keys remain locked!
 */
export const LockedCardsDeckCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();
  const { springConfig } = usePacingConfig();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const rawNodes = asNodes(props, []);
  const keys = Array.isArray(props?.deckKeys) && (props.deckKeys as unknown[]).length > 0
    ? (props.deckKeys as unknown[]).map((x) => String(x || '').trim()).filter(Boolean).slice(0, 5)
    : rawNodes.length > 0
      ? rawNodes.map((n) => n.label).filter(Boolean).slice(0, 5)
      : (strictNoDemo ? [] : ['Mecanismo', 'Señal', 'Entorno']);
  const unlockStep = Number(props?.unlockStep ?? -1);
  const headline = explicitStr(
    title ?? props?.title,
    strictNoDemo ? '' : (unlockStep < 0 ? 'MAPA DEL MECANISMO' : `FASE ${unlockStep + 1}`),
    strictNoDemo
  );

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 34 }}>
        <div style={{ textAlign: 'center' }}>
          <MaskReveal delay={2}>
            <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, letterSpacing: '0.2em', color: unlockStep < 0 ? '#FFD60A' : '#00F5D4', marginBottom: 8 }}>
              {unlockStep < 0 ? '🔒 MAPA BLOQUEADO · QUEDATE HASTA LA ÚLTIMA' : `🔓 DESTRABANDO ${unlockStep + 1} DE ${keys.length}`}
            </div>
          </MaskReveal>
          {headline ? (
            <MaskReveal delay={5}>
              <div style={{ fontFamily: theme.displayFont, fontSize: fitFontSize(headline, 48, 1280, 2, 30), fontWeight: 800, color: '#FFFFFF' }}>
                {headline}
              </div>
            </MaskReveal>
          ) : null}
        </div>

        {keys.length > 0 ? (
          <div style={{ display: 'grid', gridTemplateColumns: `repeat(${keys.length}, 1fr)`, gap: 20 }}>
            {keys.map((kLabel, idx) => {
              const isPast = idx < unlockStep;
              const isNow = idx === unlockStep;
              const isLocked = unlockStep >= 0 && idx > unlockStep;
              const entry = spring({ frame: Math.max(0, frame - (4 + idx * 4)), fps, config: springConfig });
              const unlockPop = isNow
                ? spring({ frame: Math.max(0, frame - 12), fps, config: { damping: 9, stiffness: 200, mass: 0.7 } })
                : 0;
              const col = isNow ? '#00F5D4' : isPast ? '#22C55E' : '#FFD60A';

              return (
                <div
                  key={idx}
                  style={{
                    position: 'relative',
                    height: 330,
                    borderRadius: 22,
                    padding: '24px 20px',
                    background: isNow ? 'rgba(0, 245, 212, 0.14)' : 'rgba(13, 19, 29, 0.90)',
                    border: `2px solid ${isNow ? '#00F5D4' : isPast ? 'rgba(34,197,94,0.55)' : 'rgba(255,255,255,0.14)'}`,
                    boxShadow: isNow ? '0 24px 54px rgba(0,0,0,0.68), 0 0 38px rgba(0,245,212,0.34)' : '0 16px 36px rgba(0,0,0,0.5)',
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    textAlign: 'center',
                    opacity: entry,
                    transform: `scale(${(isNow ? 1 + unlockPop * 0.05 : isLocked ? 0.96 : 1).toFixed(3)})`,
                  }}
                >
                  <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: col, letterSpacing: '0.16em' }}>
                    0{idx + 1}
                  </div>

                  <div style={{ fontSize: 44, lineHeight: 1 }}>
                    {isLocked ? '🔒' : isNow ? '🔓' : '●'}
                  </div>

                  <div
                    style={{
                      fontSize: fitFontSize(kLabel, 24, 240, 3, 18),
                      fontWeight: 800,
                      color: '#FFFFFF',
                      lineHeight: 1.26,
                      filter: isLocked ? 'blur(8px)' : 'none',
                      opacity: isLocked ? 0.45 : 1,
                      userSelect: 'none',
                    }}
                  >
                    {clampStr(kLabel, '', 48)}
                  </div>

                  <div
                    style={{
                      fontFamily: FONT_MONO,
                      fontSize: 15,
                      fontWeight: 800,
                      letterSpacing: '0.14em',
                      color: isLocked ? '#94A3B8' : col,
                    }}
                  >
                    {isLocked ? 'PENDIENTE' : isNow ? 'ACTIVA' : 'PRESENTE'}
                  </div>
                </div>
              );
            })}
          </div>
        ) : null}
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
