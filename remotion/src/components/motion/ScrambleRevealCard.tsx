import React from 'react';
import { interpolate, random, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  SafeAreaFrame,
  type MotionSceneProps,
  asNodes,
  explicitStr,
  fitFontSize,
  resolveTransitionFrame,
  usePacingSpring,
  useThemeSpec,
  useVideoSeed,
} from './shared';
import { ImpactFlashOverlay } from '../ImpactFxOverlay';

const GLYPHS = 'ABCDEFGHJKLMNPQRSTUVWXYZ0123456789·—';

/**
 * Controlled Scramble Reveal / Erase Metaphor:
 * - `mode: 'decode'` (default): reveals a phrase left-to-right.
 * - `mode: 'erase'` / `'dissolve'`: shows a clear fragile draft that progressively erases/fades
 *   at WordBoundary `transitionAtFrame` (NEVER stamps "CLAVE DESBLOQUEADA" on an erasure beat!).
 */
export const ScrambleRevealCard: React.FC<MotionSceneProps> = ({
  themeColor,
  chapterLabel,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const videoSeed = useVideoSeed();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const nodes = asNodes(props, []);
  const rawMode = String(props?.mode ?? props?.direction ?? 'decode').trim().toLowerCase();
  const isErase = rawMode === 'erase' || rawMode === 'dissolve' || rawMode === 'fade';

  const targetText = explicitStr(title ?? props?.title ?? nodes[0]?.label, '', strictNoDemo).toUpperCase();
  const subText = explicitStr(props?.sublabel ?? nodes[0]?.sublabel, '', strictNoDemo);
  const showFlash = typeof props?.showFlash === 'boolean' ? props.showFlash : !isErase;

  const transitionStart = resolveTransitionFrame(
    props,
    ['transitionAtFrame', 'eraseAtFrame', 'decodeAtFrame'],
    isErase ? Math.max(18, Math.round(durationInFrames * 0.42)) : 10,
    fps,
    durationInFrames
  );
  const transitionEnd = Math.min(
    durationInFrames - 8,
    Math.max(transitionStart + 18, Math.round(durationInFrames * (isErase ? 0.84 : 0.56)))
  );

  let displayText = targetText;
  let completed = false;
  if (isErase) {
    const erasedChars = Math.floor(
      interpolate(frame, [transitionStart, transitionEnd], [0, targetText.length], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    );
    completed = erasedChars >= targetText.length;
    displayText = targetText
      .split('')
      .map((ch, idx) => {
        if (ch === ' ') return ' ';
        const remainIdx = targetText.length - 1 - idx;
        if (remainIdx >= erasedChars) return ch;
        if (erasedChars - remainIdx > 4) return '·';
        const rIdx = Math.floor(random(`${videoSeed}-er-${idx}-${Math.floor(frame / 3)}`) * GLYPHS.length);
        return GLYPHS[rIdx % GLYPHS.length];
      })
      .join('');
  } else {
    const revealChars = Math.floor(
      interpolate(frame, [transitionStart, transitionEnd], [0, targetText.length], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    );
    completed = revealChars >= targetText.length;
    displayText = targetText
      .split('')
      .map((ch, idx) => {
        if (ch === ' ') return ' ';
        if (idx < revealChars) return ch;
        const rIdx = Math.floor(random(`${videoSeed}-scr-${idx}-${Math.floor(frame / 2)}`) * GLYPHS.length);
        return GLYPHS[rIdx % GLYPHS.length];
      })
      .join('');
  }

  const badgeText = isErase
    ? explicitStr(
        completed ? props?.erasedBadge ?? props?.unlockedBadge : props?.initialBadge ?? props?.lockedBadge,
        completed ? 'HILO BORRADO' : 'BORRADOR FRÁGIL',
        false
      )
    : explicitStr(
        completed ? props?.unlockedBadge : props?.lockedBadge,
        '',
        strictNoDemo
      );

  const subP = isErase
    ? interpolate(frame, [4, 16], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
    : usePacingSpring(transitionEnd - 4);
  const boxOpacity = isErase
    ? interpolate(frame, [transitionStart, transitionEnd], [1, 0.42], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 1;
  const accentColor = isErase ? '#FFD400' : (completed ? '#00F5D4' : '#FFD400');
  const mainFont = fitFontSize(targetText || ' ', 74, 1340, 2, 42);
  const cleanChapter = explicitStr(props?.badgeSuffix ?? chapterLabel, '', true);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center', gap: 26 }}>
        {badgeText ? (
          <div
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 12,
              padding: '9px 24px',
              borderRadius: 999,
              background: `${accentColor}1C`,
              border: `2px solid ${accentColor}`,
              fontFamily: FONT_MONO,
              fontSize: 16,
              fontWeight: 800,
              letterSpacing: '0.18em',
              color: accentColor,
            }}
          >
            <span>{badgeText}</span>
            {cleanChapter ? <span style={{ opacity: 0.7 }}>· {cleanChapter}</span> : null}
          </div>
        ) : null}

        {displayText ? (
          <div
            style={{
              padding: '40px 56px',
              borderRadius: 26,
              background: 'rgba(10, 15, 24, 0.92)',
              border: `2px solid ${isErase ? 'rgba(255, 212, 0, 0.45)' : (completed ? '#00F5D4' : 'rgba(255, 212, 0, 0.55)')}`,
              boxShadow: isErase
                ? '0 24px 56px rgba(0,0,0,0.65)'
                : completed
                  ? '0 28px 66px rgba(0,0,0,0.72), 0 0 46px rgba(0,245,212,0.24)'
                  : '0 24px 56px rgba(0,0,0,0.65)',
              maxWidth: 1440,
              opacity: boxOpacity,
            }}
          >
            <div
              style={{
                fontFamily: isErase ? FONT_MONO : (completed ? theme.displayFont : FONT_MONO),
                fontSize: mainFont,
                fontWeight: 800,
                letterSpacing: isErase ? '0.06em' : (completed ? '0.03em' : '0.08em'),
                color: isErase ? (completed ? '#94A3B8' : '#FFFFFF') : (completed ? '#FFFFFF' : '#FFD400'),
                lineHeight: 1.08,
              }}
            >
              {displayText}
            </div>
          </div>
        ) : null}

        {subText ? (
          <div
            style={{
              fontSize: 26,
              lineHeight: 1.4,
              color: '#CBD5E1',
              maxWidth: 960,
              opacity: subP,
              transform: `translateY(${((1 - subP) * 16).toFixed(1)}px)`,
            }}
          >
            {subText}
          </div>
        ) : null}
      </SafeAreaFrame>
      {showFlash ? <ImpactFlashOverlay triggerFrame={transitionEnd} peakOpacity={0.12} /> : null}
    </DarkGridCanvas>
  );
};
