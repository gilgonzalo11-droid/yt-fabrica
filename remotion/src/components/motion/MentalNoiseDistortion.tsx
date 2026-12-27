import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_BEBAS,
  FONT_MONO,
  SafeAreaFrame,
  type MotionSceneProps,
  asNodes,
  explicitStr,
  fitFontSize,
  resolveTransitionFrame,
  usePacingSpring,
  useThemeSpec,
} from './shared';
import { ImpactFlashOverlay } from '../ImpactFxOverlay';

/**
 * Controlled SVG Displacement Filter ("Ruido mental" / opcionalmente "Ruido -> Claridad"):
 * Never forces an unsolicited transition into "SEÑAL LIMPIA · SOLUCIÓN".
 * Modes:
 * - 'noise' (default when no explicit clean transition is requested): stays in disruption/noise state.
 * - 'clean': stays sharp and clear.
 * - 'transition': cuts from noise to clean at explicit `transitionAtFrame` / WordBoundary.
 */
export const MentalNoiseDistortion: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const nodes = asNodes(props, []);
  const rawMode = String(props?.mode ?? props?.state ?? '').trim().toLowerCase();
  const mode: 'noise' | 'clean' | 'transition' =
    rawMode === 'clean' || rawMode === 'clear'
      ? 'clean'
      : rawMode === 'transition' || rawMode === 'resolve'
        ? 'transition'
        : 'noise';

  const cutFrame = resolveTransitionFrame(
    props,
    ['transitionAtFrame', 'cutAtFrame'],
    Math.max(30, Math.round(durationInFrames * 0.48)),
    fps,
    durationInFrames
  );
  const isClean = mode === 'clean' || (mode === 'transition' && frame >= cutFrame);
  const cleanP = mode === 'clean' ? 1 : usePacingSpring(cutFrame);
  const showFlash =
    typeof props?.showFlash === 'boolean' ? props.showFlash : mode === 'transition';

  const chaosTitle = explicitStr(
    props?.chaosTitle ?? title ?? props?.title ?? nodes[0]?.label,
    '',
    strictNoDemo
  ).toUpperCase();
  const cleanTitle = explicitStr(
    props?.cleanTitle ?? nodes[1]?.label ?? title ?? props?.title,
    chaosTitle,
    strictNoDemo
  ).toUpperCase();
  const chaosSub = explicitStr(
    props?.chaosSublabel ?? nodes[0]?.sublabel,
    '',
    strictNoDemo
  );
  const cleanSub = explicitStr(
    props?.cleanSublabel ?? nodes[1]?.sublabel ?? nodes[0]?.sublabel,
    '',
    strictNoDemo
  );
  const chaosBadge = explicitStr(
    props?.chaosBadge ?? props?.statusLabel,
    '⚠ HILO INTERRUMPIDO',
    false
  );
  const cleanBadge = explicitStr(
    props?.cleanBadge,
    '✓ ENFOQUE RECUPERADO',
    strictNoDemo
  );

  // Lightweight CPU-friendly chromatic tension jitter (avoids per-frame feTurbulence CPU stalls on iGPU)
  const jitterX = isClean ? 0 : Math.sin(frame * 0.48) * 2.2;
  const jitterY = isClean ? 0 : Math.cos(frame * 0.37) * 1.4;
  const chromaSplit = isClean ? 0 : 2.5 + Math.abs(Math.sin(frame * 0.22)) * 2.0;
  const activeTitle = isClean ? cleanTitle : chaosTitle;
  const activeSub = isClean ? cleanSub : chaosSub;
  const activeBadge = isClean ? cleanBadge : chaosBadge;
  const titleFont = fitFontSize(activeTitle || ' ', 108, 1460, 2, 56);
  const badgeColor = isClean ? '#00F5D4' : '#FFD400';

  return (
    <DarkGridCanvas accent={isClean ? '#00F5D4' : themeColor || '#9D4EDD'} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center', gap: 26 }}>
        {activeBadge ? (
          <span
            style={{
              fontFamily: FONT_MONO,
              fontSize: 18,
              fontWeight: 800,
              letterSpacing: '0.2em',
              color: badgeColor,
              padding: '7px 20px',
              borderRadius: 999,
              border: `1.5px solid ${badgeColor}`,
              background: isClean ? 'rgba(0,245,212,0.14)' : 'rgba(255,212,0,0.12)',
            }}
          >
            {activeBadge}
          </span>
        ) : null}

        {activeTitle ? (
          <div
            style={{
              fontFamily: isClean ? theme.displayFont : FONT_BEBAS,
              fontSize: titleFont,
              fontWeight: 800,
              lineHeight: 1.04,
              color: '#FFFFFF',
              maxWidth: 1460,
              textShadow: isClean
                ? '0 14px 44px rgba(0, 245, 212, 0.25)'
                : `${(-chromaSplit).toFixed(1)}px 0 rgba(255,212,0,0.52), ${chromaSplit.toFixed(1)}px 0 rgba(157,78,221,0.52)`,
              transform: isClean
                ? `scale(${(0.95 + 0.05 * cleanP).toFixed(3)})`
                : `translate(${jitterX.toFixed(1)}px, ${jitterY.toFixed(1)}px)`,
            }}
          >
            {activeTitle}
          </div>
        ) : null}

        {activeSub ? (
          <div
            style={{
              fontSize: 27,
              lineHeight: 1.4,
              color: isClean ? '#E2E8F0' : '#CBD5E1',
              maxWidth: 980,
              opacity: isClean
                ? cleanP
                : interpolate(frame, [0, 12], [0, 0.92], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }),
            }}
          >
            {activeSub}
          </div>
        ) : null}
      </SafeAreaFrame>

      {showFlash ? <ImpactFlashOverlay triggerFrame={cutFrame} peakOpacity={0.12} /> : null}
    </DarkGridCanvas>
  );
};
