import React from 'react';
import { AbsoluteFill, Easing, interpolate } from 'remotion';
import type { TransitionPresentation, TransitionPresentationComponentProps } from '@remotion/transitions';
import { clockWipe } from '@remotion/transitions/clock-wipe';
import { fade } from '@remotion/transitions/fade';
import { flip } from '@remotion/transitions/flip';
import { iris } from '@remotion/transitions/iris';
import { slide } from '@remotion/transitions/slide';
import { wipe } from '@remotion/transitions/wipe';
import type { ExtendedTransitionKind } from './types';

type CustomProps = Record<string, unknown>;

const makePresentation = (
  component: React.FC<TransitionPresentationComponentProps<CustomProps>>,
  props: CustomProps = {}
): TransitionPresentation<CustomProps> => ({
  component,
  props,
});

const DissolvePresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  const p = Easing.inOut(Easing.sin)(presentationProgress);
  const opacity = presentationDirection === 'entering' ? p : 1 - p;
  return <AbsoluteFill style={{ opacity }}>{children}</AbsoluteFill>;
};

const PushPresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  const p = Easing.inOut(Easing.cubic)(presentationProgress);
  const tx = presentationDirection === 'entering' ? (1 - p) * 100 : -p * 100;
  return <AbsoluteFill style={{ transform: `translateX(${tx.toFixed(2)}%)` }}>{children}</AbsoluteFill>;
};

const ZoomPresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  const p = Easing.out(Easing.cubic)(presentationProgress);
  const scale = presentationDirection === 'entering' ? interpolate(p, [0, 1], [1.18, 1]) : interpolate(p, [0, 1], [1, 0.9]);
  const opacity = presentationDirection === 'entering' ? p : 1 - p;
  return <AbsoluteFill style={{ opacity, transform: `scale(${scale.toFixed(4)})` }}>{children}</AbsoluteFill>;
};

const CrossZoomPresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  const p = Easing.inOut(Easing.cubic)(presentationProgress);
  const scale = presentationDirection === 'entering' ? interpolate(p, [0, 1], [0.82, 1]) : interpolate(p, [0, 1], [1, 1.24]);
  const opacity = presentationDirection === 'entering' ? p : 1 - p;
  return <AbsoluteFill style={{ opacity, transform: `scale(${scale.toFixed(4)})` }}>{children}</AbsoluteFill>;
};

const ZoomBlurPresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  const p = Easing.inOut(Easing.cubic)(presentationProgress);
  const peak = Math.sin(p * Math.PI);
  const blurPx = peak * 10; // Selective transition-only blur (never global!)
  const scale = presentationDirection === 'entering' ? interpolate(p, [0, 1], [1.14, 1]) : interpolate(p, [0, 1], [1, 1.14]);
  const opacity = presentationDirection === 'entering' ? p : 1 - p;
  return (
    <AbsoluteFill
      style={{
        opacity,
        transform: `scale(${scale.toFixed(4)})`,
        filter: blurPx > 0.3 ? `blur(${blurPx.toFixed(2)}px)` : undefined,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

const BlurSlidePresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  const p = Easing.inOut(Easing.cubic)(presentationProgress);
  const peak = Math.sin(p * Math.PI);
  const tx = presentationDirection === 'entering' ? (1 - p) * 42 : -p * 42;
  const opacity = presentationDirection === 'entering' ? p : 1 - p;
  return (
    <AbsoluteFill
      style={{
        opacity,
        transform: `translateX(${tx.toFixed(2)}%)`,
        filter: peak > 0.08 ? `blur(${(peak * 8).toFixed(2)}px)` : undefined,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

const FilmBurnPresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  const p = presentationProgress;
  const flash = Math.sin(p * Math.PI);
  const opacity = presentationDirection === 'entering' ? (p > 0.45 ? 1 : 0) : p <= 0.45 ? 1 : 0;
  return (
    <AbsoluteFill style={{ opacity }}>
      {children}
      {presentationDirection === 'entering' && flash > 0.04 ? (
        <AbsoluteFill
          style={{
            pointerEvents: 'none',
            opacity: flash * 0.82,
            background:
              'radial-gradient(circle at 30% 40%, rgba(255,212,0,0.92) 0%, rgba(255,107,0,0.75) 38%, rgba(16,8,4,0.2) 75%)',
            mixBlendMode: 'screen',
          }}
        />
      ) : null}
    </AbsoluteFill>
  );
};

const LightLeakPresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  const p = Easing.inOut(Easing.sin)(presentationProgress);
  const sweep = interpolate(p, [0, 1], [-45, 115]);
  const glow = Math.sin(p * Math.PI);
  const opacity = presentationDirection === 'entering' ? p : 1 - p;
  return (
    <AbsoluteFill style={{ opacity }}>
      {children}
      {presentationDirection === 'entering' && glow > 0.04 ? (
        <AbsoluteFill style={{ pointerEvents: 'none', overflow: 'hidden' }}>
          <div
            style={{
              position: 'absolute',
              top: '-10%',
              bottom: '-10%',
              left: `${sweep.toFixed(1)}%`,
              width: '48%',
              transform: 'skewX(-18deg)',
              background: 'linear-gradient(90deg, transparent, rgba(0,245,212,0.58), rgba(255,212,0,0.45), transparent)',
              opacity: glow * 0.85,
              mixBlendMode: 'screen',
            }}
          />
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  );
};

const WhipPanPresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  const p = Easing.inOut(Easing.exp)(presentationProgress);
  const tx = presentationDirection === 'entering' ? (1 - p) * 100 : -p * 100;
  const peak = Math.sin(presentationProgress * Math.PI);
  return (
    <AbsoluteFill
      style={{
        transform: `translateX(${tx.toFixed(2)}%) skewX(${(-peak * 7).toFixed(2)}deg)`,
        filter: peak > 0.1 ? `blur(${(peak * 7).toFixed(1)}px)` : undefined,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

const ImpactCutPresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  const isIn = presentationDirection === 'entering';
  const show = isIn ? presentationProgress >= 0.35 : presentationProgress < 0.35;
  const flash = isIn ? Math.max(0, 1 - Math.abs(presentationProgress - 0.38) * 5) : 0;
  const scale = isIn ? interpolate(presentationProgress, [0.35, 1], [1.06, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 1;
  return (
    <AbsoluteFill style={{ opacity: show ? 1 : 0, transform: `scale(${scale.toFixed(4)})` }}>
      {children}
      {flash > 0.05 ? (
        <AbsoluteFill style={{ backgroundColor: '#FFFFFF', opacity: flash * 0.35, pointerEvents: 'none' }} />
      ) : null}
    </AbsoluteFill>
  );
};

const MaskRevealPresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  if (presentationDirection !== 'entering') {
    return <AbsoluteFill>{children}</AbsoluteFill>;
  }
  const p = Easing.inOut(Easing.cubic)(presentationProgress);
  const insetRight = Math.max(0, (1 - p) * 100);
  return (
    <AbsoluteFill style={{ clipPath: `inset(0 ${insetRight.toFixed(1)}% 0 0)` }}>
      {children}
    </AbsoluteFill>
  );
};

const MatchCutPresentation: React.FC<TransitionPresentationComponentProps<CustomProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
}) => {
  const p = Easing.inOut(Easing.cubic)(presentationProgress);
  if (presentationDirection === 'entering') {
    const r = interpolate(p, [0, 1], [8, 120]);
    return (
      <AbsoluteFill style={{ clipPath: `circle(${r.toFixed(1)}% at 50% 50%)` }}>
        {children}
      </AbsoluteFill>
    );
  }
  const sc = interpolate(p, [0, 1], [1, 1.08]);
  return <AbsoluteFill style={{ transform: `scale(${sc.toFixed(4)})` }}>{children}</AbsoluteFill>;
};

/**
 * Factory supporting all 16 requested transitions + legacy flip/clockWipe.
 * Returns null for 'none' so direct narrative cuts remain untouched.
 */
export function buildMotionTransition(kind?: ExtendedTransitionKind): TransitionPresentation<CustomProps> | null {
  switch (kind) {
    case 'fade':
      return fade() as unknown as TransitionPresentation<CustomProps>;
    case 'dissolve':
      return makePresentation(DissolvePresentation);
    case 'slide':
      return slide({ direction: 'from-right' }) as unknown as TransitionPresentation<CustomProps>;
    case 'wipe':
      return wipe({ direction: 'from-left' }) as unknown as TransitionPresentation<CustomProps>;
    case 'push':
      return makePresentation(PushPresentation);
    case 'zoom':
      return makePresentation(ZoomPresentation);
    case 'cross_zoom':
      return makePresentation(CrossZoomPresentation);
    case 'zoom_blur':
      return makePresentation(ZoomBlurPresentation);
    case 'blur_slide':
      return makePresentation(BlurSlidePresentation);
    case 'film_burn':
      return makePresentation(FilmBurnPresentation);
    case 'light_leak':
      return makePresentation(LightLeakPresentation);
    case 'whip_pan':
      return makePresentation(WhipPanPresentation);
    case 'impact_cut':
      return makePresentation(ImpactCutPresentation);
    case 'iris':
      return iris({ width: 1920, height: 1080 }) as unknown as TransitionPresentation<CustomProps>;
    case 'mask_reveal':
      return makePresentation(MaskRevealPresentation);
    case 'match_cut':
      return makePresentation(MatchCutPresentation);
    case 'flip':
      return flip({ direction: 'from-left' }) as unknown as TransitionPresentation<CustomProps>;
    case 'clockWipe':
      return clockWipe({ width: 1920, height: 1080 }) as unknown as TransitionPresentation<CustomProps>;
    case 'none':
    default:
      return null;
  }
}

export const ALL_MOTION_TRANSITIONS: readonly ExtendedTransitionKind[] = [
  'fade',
  'dissolve',
  'slide',
  'wipe',
  'push',
  'zoom',
  'cross_zoom',
  'zoom_blur',
  'blur_slide',
  'film_burn',
  'light_leak',
  'whip_pan',
  'impact_cut',
  'iris',
  'mask_reveal',
  'match_cut',
] as const;
