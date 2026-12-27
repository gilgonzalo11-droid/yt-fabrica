import React from 'react';
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_INTER_VAR,
  FONT_MONO,
  MaskReveal,
  SafeAreaFrame,
  VariableWeightText,
  type MotionSceneProps,
  asNodes,
  explicitStr,
  fitFontSize,
  resolveTransitionFrame,
} from './shared';
import { RoughHandUnderline } from './RoughOverlay';

/**
 * Controlled Psychological Reframing ("Tachado y reemplazo en vivo"):
 * - Supports independent `oldPrefix` and `newPrefix` so negative prefixes ("No es")
 *   NEVER remain glued in front of the new thesis ("contexto perdido").
 * - Cleanly retires the old phrase (`opacity: 0` when replaced) so ZERO ghost text
 *   bleeds behind or overlaps the new reframed phrase.
 * - Syncs strike and replacement transitions to explicit frames / WordBoundary timestamps.
 */
export const LiveReframingCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const nodes = asNodes(props, []);

  // Separate oldPrefix & newPrefix so "No es mala memoria" cleanly reframes to "Es contexto perdido"
  const rawLegacyPrefix = props?.reframePrefix;
  const oldPrefix = explicitStr(
    props?.oldPrefix ?? rawLegacyPrefix,
    strictNoDemo ? '' : 'No es',
    strictNoDemo
  );
  const inferPositivePrefix = (oldPfx: string): string => {
    const low = oldPfx.trim().toLowerCase();
    if (low === 'no es') return 'Es';
    if (low === 'no te falta') return 'Te falta';
    if (low === 'no son') return 'Son';
    if (low === 'no tenés' || low === 'no tienes') return low.replace(/^no\s+/i, '').replace(/^./, (c) => c.toUpperCase());
    return oldPfx;
  };
  const newPrefix = explicitStr(
    props?.newPrefix,
    oldPrefix ? inferPositivePrefix(oldPrefix) : '',
    false
  );

  const oldEnding = explicitStr(
    props?.oldBelief ?? nodes[0]?.label,
    strictNoDemo ? '' : 'mala memoria',
    strictNoDemo
  );
  const newEnding = explicitStr(
    props?.newBelief ?? nodes[0]?.sublabel ?? title,
    strictNoDemo ? '' : 'contexto perdido',
    strictNoDemo
  );
  const sublabel = explicitStr(props?.sublabel ?? props?.explicitSubtext, '', false);
  const oldBadge = explicitStr(props?.oldBadge, '✕ IDEA EQUIVOCADA', false);
  const newBadge = explicitStr(props?.newBadge, '✓ CAUSA REAL', false);
  const hideOldAfterDrop = props?.hideOldAfterDrop !== false;

  const strikeFrame = resolveTransitionFrame(
    props,
    ['strikeAtFrame'],
    Math.max(16, Math.round(durationInFrames * 0.28)),
    fps,
    durationInFrames,
    ['strikeWord']
  );
  const dropFrame = resolveTransitionFrame(
    props,
    ['dropAtFrame', 'transitionAtFrame'],
    Math.min(durationInFrames - 18, strikeFrame + 14),
    fps,
    durationInFrames,
    ['transitionWord', 'syncWord']
  );

  const strikeP = interpolate(frame, [strikeFrame, strikeFrame + 12], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const dropP = frame >= dropFrame
    ? spring({
        frame: Math.max(0, frame - dropFrame),
        fps,
        config: { damping: 14, stiffness: 165, mass: 0.85 },
      })
    : 0;
  const clampedDrop = Math.max(0, Math.min(1, dropP));
  const oldExitP = interpolate(frame, [dropFrame - 2, dropFrame + 8], [1, hideOldAfterDrop ? 0 : 0.22], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  const isReframed = frame >= dropFrame;
  const activePrefix = isReframed ? newPrefix : oldPrefix;
  const longestLine =
    `${oldPrefix} ${oldEnding}`.length >= `${newPrefix} ${newEnding}`.length
      ? `${oldPrefix} ${oldEnding}`
      : `${newPrefix} ${newEnding}`;
  const mainSize = fitFontSize(longestLine.trim() || ' ', 78, 1380, 2, 46);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center', gap: 28 }}>
        {(isReframed ? newBadge : oldBadge) ? (
          <MaskReveal delay={2}>
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 16,
                fontWeight: 800,
                letterSpacing: '0.2em',
                color: isReframed ? '#00F5D4' : '#FFD400',
                padding: '7px 20px',
                borderRadius: 999,
                border: `1.5px solid ${isReframed ? '#00F5D4' : '#FFD400'}`,
                background: isReframed ? 'rgba(0,245,212,0.12)' : 'rgba(255,212,0,0.12)',
              }}
            >
              {isReframed ? newBadge : oldBadge}
            </span>
          </MaskReveal>
        ) : null}

        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 22,
            maxWidth: 1520,
            minHeight: 150,
            paddingTop: 24,
            paddingBottom: 24,
          }}
        >
          {activePrefix ? (
            <span
              style={{
                fontFamily: FONT_INTER_VAR,
                fontSize: mainSize,
                fontWeight: isReframed ? 600 : 400,
                color: isReframed ? '#00F5D4' : '#CBD5E1',
                letterSpacing: '-0.02em',
              }}
            >
              {activePrefix}
            </span>
          ) : null}

          <div style={{ position: 'relative', display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}>
            {isReframed ? (
              <div
                style={{
                  position: 'relative',
                  zIndex: 3,
                  transform: `translateY(${((1 - clampedDrop) * -52).toFixed(1)}px) scale(${(0.94 + 0.06 * clampedDrop).toFixed(3)})`,
                  opacity: Math.min(1, clampedDrop * 1.5),
                  padding: '8px 28px',
                  borderRadius: 18,
                  background: 'rgba(0, 245, 212, 0.14)',
                  border: '2.5px solid #00F5D4',
                  boxShadow: '0 20px 48px rgba(0,0,0,0.6), 0 0 30px rgba(0,245,212,0.28)',
                }}
              >
                <VariableWeightText
                  text={newEnding}
                  startFrame={dropFrame}
                  durationFrames={16}
                  minWeight={500}
                  maxWeight={850}
                  style={{
                    fontSize: mainSize,
                    color: '#FFFFFF',
                    letterSpacing: '-0.02em',
                    lineHeight: 1.08,
                  }}
                />
              </div>
            ) : null}

            {oldExitP > 0.01 ? (
              <div
                style={{
                  position: isReframed ? 'absolute' : 'relative',
                  pointerEvents: 'none',
                  zIndex: 1,
                  opacity: oldExitP,
                  transform: isReframed ? `translateY(${(clampedDrop * 44).toFixed(1)}px) scale(0.9)` : 'none',
                }}
              >
                <span
                  style={{
                    fontFamily: FONT_INTER_VAR,
                    fontSize: mainSize,
                    fontWeight: 700,
                    color: strikeP > 0.4 ? '#94A3B8' : '#FFFFFF',
                    letterSpacing: '-0.02em',
                  }}
                >
                  {oldEnding}
                </span>
                <svg
                  width="100%"
                  height="28"
                  viewBox="0 0 640 28"
                  preserveAspectRatio="none"
                  style={{ position: 'absolute', left: -8, right: -8, top: '44%', pointerEvents: 'none' }}
                >
                  <RoughHandUnderline x1={0} y={14} x2={640} color="#FF3B5C" strokeWidth={7} progress={strikeP} seed={77} />
                </svg>
              </div>
            ) : null}
          </div>
        </div>

        {sublabel ? (
          <div
            style={{
              fontSize: 26,
              fontWeight: 500,
              color: '#CBD5E1',
              maxWidth: 960,
              lineHeight: 1.4,
              opacity: interpolate(frame, [6, 18], [0, 0.92], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }),
            }}
          >
            {sublabel}
          </div>
        ) : null}
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
