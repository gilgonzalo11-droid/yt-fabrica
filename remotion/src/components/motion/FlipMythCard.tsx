import React from 'react';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  type MotionSceneProps,
  asNodes,
  explicitStr,
  fitFontSize,
  resolveTransitionFrame,
  snappySpring,
  useThemeSpec,
} from './shared';
import { RoughHandUnderline } from './RoughOverlay';

/**
 * Controlled 3D Flip Card (`rotateY(0deg -> 180deg)`):
 * - Syncs flip timing to explicit `flipAtFrame` / `transitionAtFrame` / WordBoundary `flipWord`.
 * - Supports explicit `frontBadge`, `backBadge`, `initialFace`, `flipDurationFrames`, and `showUnderline`.
 * - Never injects demo fallback strings when directed or explicit props are passed.
 */
export const FlipMythCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const nodes = asNodes(props, []);

  const mythText = explicitStr(props?.myth ?? nodes[0]?.label, strictNoDemo ? '' : 'INSTRUCCIÓN VAGA', strictNoDemo);
  const mythSub = explicitStr(props?.mythSub ?? nodes[0]?.sublabel, '', strictNoDemo);
  const truthText = explicitStr(props?.truth ?? nodes[1]?.label ?? title, strictNoDemo ? '' : 'ACCIÓN CONCRETA', strictNoDemo);
  const truthSub = explicitStr(props?.truthSub ?? nodes[1]?.sublabel, '', strictNoDemo);
  const frontBadge = explicitStr(props?.frontBadge ?? props?.mythTag, '✕ INSTRUCCIÓN VAGA', false);
  const backBadge = explicitStr(props?.backBadge ?? props?.truthTag, '✓ MICRO-PASO CONCRETO', false);
  const initialFace = String(props?.initialFace ?? 'front').trim().toLowerCase();
  const showUnderline = props?.showUnderline !== false;

  const entryP = snappySpring(frame, fps, 2);
  const flipDur = Math.max(10, Math.min(24, Number(props?.flipDurationFrames ?? 16)));
  const flipStart = resolveTransitionFrame(
    props,
    ['flipAtFrame', 'transitionAtFrame'],
    Math.max(14, Math.round(durationInFrames * 0.36)),
    fps,
    durationInFrames,
    ['flipWord', 'transitionWord', 'syncWord']
  );
  const flipDeg =
    initialFace === 'back'
      ? 180
      : interpolate(frame, [flipStart, flipStart + flipDur], [0, 180], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.inOut(Easing.cubic),
        });
  const backRoughProg = interpolate(
    frame,
    [initialFace === 'back' ? 8 : flipStart + flipDur - 2, (initialFace === 'back' ? 8 : flipStart + flipDur - 2) + 20],
    [0, 1],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  const mythFont = fitFontSize(mythText || ' ', 64, 960, 2, 36);
  const truthFont = fitFontSize(truthText || ' ', 64, 960, 2, 36);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: '88px 96px 212px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          perspective: 1600,
        }}
      >
        <div
          style={{
            width: 1180,
            height: 530,
            position: 'relative',
            transformStyle: 'preserve-3d',
            transform: `scale(${(0.92 + 0.08 * Math.min(1, entryP)).toFixed(4)}) rotateY(${flipDeg.toFixed(2)}deg)`,
            opacity: Math.min(1, entryP),
          }}
        >
          {/* FRONT FACE */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backfaceVisibility: 'hidden',
              WebkitBackfaceVisibility: 'hidden',
              borderRadius: 30,
              padding: '50px 66px',
              background: 'linear-gradient(145deg, rgba(35, 14, 22, 0.96), rgba(16, 12, 18, 0.96))',
              border: '2.5px solid rgba(255, 77, 109, 0.72)',
              boxShadow: '0 34px 80px rgba(0, 0, 0, 0.72), 0 0 46px rgba(255, 77, 109, 0.18)',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              textAlign: 'center',
              gap: 22,
            }}
          >
            {frontBadge ? (
              <span
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 16,
                  fontWeight: 700,
                  letterSpacing: '0.18em',
                  color: '#FF4D6D',
                  padding: '7px 18px',
                  borderRadius: 999,
                  background: 'rgba(255, 77, 109, 0.16)',
                  border: '1.5px solid rgba(255, 77, 109, 0.5)',
                }}
              >
                {frontBadge}
              </span>
            ) : null}
            <div
              style={{
                fontFamily: theme.displayFont,
                fontSize: mythFont,
                fontWeight: 700,
                lineHeight: 1.08,
                color: '#FFFFFF',
                textDecoration: flipDeg > 25 ? 'line-through' : 'none',
                textDecorationColor: '#FF4D6D',
              }}
            >
              {mythText}
            </div>
            {mythSub ? (
              <div style={{ fontSize: 25, color: '#FECDD3', lineHeight: 1.4, maxWidth: 880 }}>
                {mythSub}
              </div>
            ) : null}
          </div>

          {/* BACK FACE */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backfaceVisibility: 'hidden',
              WebkitBackfaceVisibility: 'hidden',
              transform: 'rotateY(180deg)',
              borderRadius: 30,
              padding: '50px 66px',
              background: 'linear-gradient(145deg, rgba(11, 29, 34, 0.97), rgba(11, 16, 26, 0.97))',
              border: `2.5px solid ${themeColor}`,
              boxShadow: `0 34px 80px rgba(0, 0, 0, 0.72), 0 0 54px ${themeColor}33`,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              textAlign: 'center',
              gap: 20,
            }}
          >
            {backBadge ? (
              <span
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 16,
                  fontWeight: 700,
                  letterSpacing: '0.18em',
                  color: themeColor,
                  padding: '7px 18px',
                  borderRadius: 999,
                  background: `${themeColor}20`,
                  border: `1.5px solid ${themeColor}88`,
                }}
              >
                {backBadge}
              </span>
            ) : null}
            <div
              style={{
                fontFamily: theme.displayFont,
                fontSize: truthFont,
                fontWeight: 700,
                lineHeight: 1.08,
                color: '#FFFFFF',
              }}
            >
              {truthText}
            </div>
            {showUnderline ? (
              <svg width="560" height="20" viewBox="0 0 560 20">
                <RoughHandUnderline x1={10} y={10} x2={550} color={themeColor} strokeWidth={4.5} progress={backRoughProg} seed={61} />
              </svg>
            ) : null}
            {truthSub ? (
              <div style={{ fontSize: 25, color: '#E2E8F0', lineHeight: 1.4, maxWidth: 880 }}>
                {truthSub}
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </DarkGridCanvas>
  );
};
