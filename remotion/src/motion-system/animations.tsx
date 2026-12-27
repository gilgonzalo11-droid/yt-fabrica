import React from 'react';
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { noise2D } from '@remotion/noise';
import type { TextAnimationKind } from './types';

/** Exact drift-free conversions between milliseconds/seconds and composition frames. */
export const msToFrame = (ms: number, fps: number): number => {
  const safeMs = Number.isFinite(ms) ? Math.max(0, ms) : 0;
  const safeFps = Number.isFinite(fps) && fps > 0 ? fps : 30;
  return Math.max(0, Math.round((safeMs / 1000) * safeFps));
};

export const secToFrame = (sec: number, fps: number): number => {
  const safeSec = Number.isFinite(sec) ? Math.max(0, sec) : 0;
  const safeFps = Number.isFinite(fps) && fps > 0 ? fps : 30;
  return Math.max(0, Math.round(safeSec * safeFps));
};

export const frameToMs = (frame: number, fps: number): number => {
  const safeF = Number.isFinite(frame) ? Math.max(0, frame) : 0;
  const safeFps = Number.isFinite(fps) && fps > 0 ? fps : 30;
  return Math.round((safeF / safeFps) * 1000);
};

/**
 * Compute exact zero-cumulative-drift duration in frames between absolute boundaries.
 * Always derives duration from absolute start/end timestamps rather than summing rounded deltas.
 */
export const spanToFrames = (startMs: number, endMs: number, fps: number, minFrames = 1): number => {
  const fStart = msToFrame(startMs, fps);
  const fEnd = msToFrame(Math.max(startMs, endMs), fps);
  return Math.max(minFrames, fEnd - fStart);
};

export interface TextAnimResult {
  style: React.CSSProperties;
  revealProgress: number; // 0..1 (used by typewriter, underline_draw, highlight_sweep, stroke_reveal)
  clipProgress: number; // 0..1 (used by reveal / mask_reveal)
}

/**
 * Deterministic frame-based library implementing all 21 text animations.
 * Uses pure math on (localFrame, fps) — 100% reproducible on any seek frame.
 */
export function computeTextAnimation(
  kind: TextAnimationKind,
  localFrame: number,
  fps: number,
  options?: {
    intensity?: number;
    durationFrames?: number;
    staggerIndex?: number;
    seed?: number;
  }
): TextAnimResult {
  const intensity = Math.max(0.2, Math.min(1.6, options?.intensity ?? 1));
  const dur = Math.max(4, options?.durationFrames ?? Math.round(fps * 0.36));
  const staggerOffset = (options?.staggerIndex ?? 0) * 2;
  const f = Math.max(0, localFrame - staggerOffset);
  const clamped = Math.min(1, f / dur);
  const smooth = Easing.out(Easing.cubic)(clamped);
  const seed = options?.seed ?? 0;

  switch (kind) {
    case 'pop': {
      const s = spring({ frame: f, fps, config: { damping: 12, stiffness: 240, mass: 0.65 } });
      const scale = interpolate(s, [0, 1], [1 - 0.32 * intensity, 1]);
      return {
        style: { opacity: Math.min(1, s * 1.4), transform: `scale(${scale.toFixed(4)})` },
        revealProgress: s,
        clipProgress: 1,
      };
    }
    case 'bounce': {
      const s = spring({ frame: f, fps, config: { damping: 8, stiffness: 260, mass: 0.55 } });
      const y = interpolate(s, [0, 1], [28 * intensity, 0]);
      const sc = interpolate(s, [0, 1], [0.78, 1]);
      return {
        style: { opacity: Math.min(1, clamped * 2.2), transform: `translateY(${y.toFixed(1)}px) scale(${sc.toFixed(4)})` },
        revealProgress: s,
        clipProgress: 1,
      };
    }
    case 'scale_in': {
      const sc = interpolate(smooth, [0, 1], [1 - 0.24 * intensity, 1]);
      return {
        style: { opacity: smooth, transform: `scale(${sc.toFixed(4)})` },
        revealProgress: smooth,
        clipProgress: 1,
      };
    }
    case 'slide_in': {
      const x = interpolate(smooth, [0, 1], [-42 * intensity, 0]);
      return {
        style: { opacity: smooth, transform: `translateX(${x.toFixed(1)}px)` },
        revealProgress: smooth,
        clipProgress: 1,
      };
    }
    case 'slide_up': {
      const y = interpolate(smooth, [0, 1], [30 * intensity, 0]);
      return {
        style: { opacity: smooth, transform: `translateY(${y.toFixed(1)}px)` },
        revealProgress: smooth,
        clipProgress: 1,
      };
    }
    case 'slide_down': {
      const y = interpolate(smooth, [0, 1], [-30 * intensity, 0]);
      return {
        style: { opacity: smooth, transform: `translateY(${y.toFixed(1)}px)` },
        revealProgress: smooth,
        clipProgress: 1,
      };
    }
    case 'fade': {
      return {
        style: { opacity: smooth },
        revealProgress: smooth,
        clipProgress: 1,
      };
    }
    case 'blur_in': {
      const blurPx = interpolate(smooth, [0, 1], [10 * intensity, 0]);
      const sc = interpolate(smooth, [0, 1], [1.06, 1]);
      return {
        style: {
          opacity: smooth,
          filter: blurPx > 0.2 ? `blur(${blurPx.toFixed(2)}px)` : 'none',
          transform: `scale(${sc.toFixed(4)})`,
        },
        revealProgress: smooth,
        clipProgress: 1,
      };
    }
    case 'reveal': {
      const rightInset = Math.max(0, (1 - smooth) * 100);
      return {
        style: { clipPath: `inset(0 ${rightInset.toFixed(1)}% 0 0)`, opacity: Math.min(1, smooth * 1.6) },
        revealProgress: smooth,
        clipProgress: smooth,
      };
    }
    case 'mask_reveal': {
      const bottomInset = Math.max(0, (1 - smooth) * 100);
      const y = interpolate(smooth, [0, 1], [18 * intensity, 0]);
      return {
        style: {
          clipPath: `inset(0 0 ${bottomInset.toFixed(1)}% 0)`,
          transform: `translateY(${y.toFixed(1)}px)`,
          opacity: Math.min(1, smooth * 1.8),
        },
        revealProgress: smooth,
        clipProgress: smooth,
      };
    }
    case 'typewriter': {
      return {
        style: { opacity: f > 0 ? 1 : 0 },
        revealProgress: clamped,
        clipProgress: clamped,
      };
    }
    case 'letter_stagger': {
      const s = spring({ frame: f, fps, config: { damping: 14, stiffness: 210, mass: 0.7 } });
      const y = interpolate(s, [0, 1], [18 * intensity, 0]);
      return {
        style: { opacity: Math.min(1, s * 1.3), transform: `translateY(${y.toFixed(1)}px)` },
        revealProgress: s,
        clipProgress: 1,
      };
    }
    case 'word_stagger': {
      const s = spring({ frame: f, fps, config: { damping: 15, stiffness: 190, mass: 0.8 } });
      const y = interpolate(s, [0, 1], [24 * intensity, 0]);
      const sc = interpolate(s, [0, 1], [0.92, 1]);
      return {
        style: { opacity: s, transform: `translateY(${y.toFixed(1)}px) scale(${sc.toFixed(4)})` },
        revealProgress: s,
        clipProgress: 1,
      };
    }
    case 'tracking_expansion': {
      const ls = interpolate(smooth, [0, 1], [-0.04, 0.06 * intensity]);
      return {
        style: { opacity: smooth, letterSpacing: `${ls.toFixed(3)}em` },
        revealProgress: smooth,
        clipProgress: 1,
      };
    }
    case 'rotation': {
      const dir = seed % 2 === 0 ? -1 : 1;
      const deg = interpolate(smooth, [0, 1], [dir * 6.5 * intensity, 0]);
      const sc = interpolate(smooth, [0, 1], [0.88, 1]);
      return {
        style: { opacity: smooth, transform: `rotate(${deg.toFixed(2)}deg) scale(${sc.toFixed(4)})` },
        revealProgress: smooth,
        clipProgress: 1,
      };
    }
    case 'spring': {
      const s = spring({ frame: f, fps, config: { damping: 13, stiffness: 170, mass: 0.85 } });
      const sc = interpolate(s, [0, 1], [0.84, 1]);
      return {
        style: { opacity: Math.min(1, s * 1.4), transform: `scale(${sc.toFixed(4)})` },
        revealProgress: s,
        clipProgress: 1,
      };
    }
    case 'punch': {
      const s = spring({ frame: f, fps, config: { damping: 10, stiffness: 320, mass: 0.5 } });
      const sc = interpolate(s, [0, 1], [1.34 * Math.min(1.2, intensity), 1]);
      return {
        style: { opacity: Math.min(1, f / 3), transform: `scale(${sc.toFixed(4)})` },
        revealProgress: s,
        clipProgress: 1,
      };
    }
    case 'focus_reveal': {
      const blurPx = interpolate(smooth, [0, 1], [7 * intensity, 0]);
      const ls = interpolate(smooth, [0, 1], [0.09, 0.01]);
      return {
        style: {
          opacity: smooth,
          filter: blurPx > 0.2 ? `blur(${blurPx.toFixed(2)}px)` : 'none',
          letterSpacing: `${ls.toFixed(3)}em`,
        },
        revealProgress: smooth,
        clipProgress: 1,
      };
    }
    case 'highlight_sweep': {
      return {
        style: { opacity: Math.min(1, clamped * 2.5) },
        revealProgress: smooth,
        clipProgress: smooth,
      };
    }
    case 'underline_draw': {
      return {
        style: { opacity: Math.min(1, clamped * 2.5) },
        revealProgress: smooth,
        clipProgress: smooth,
      };
    }
    case 'stroke_reveal': {
      return {
        style: { opacity: Math.min(1, clamped * 2.2) },
        revealProgress: smooth,
        clipProgress: smooth,
      };
    }
    default:
      return { style: { opacity: 1 }, revealProgress: 1, clipProgress: 1 };
  }
}

export type CameraMotionMode =
  | 'static'
  | 'push_in'
  | 'pull_out'
  | 'pan_left'
  | 'pan_right'
  | 'zoom_pulse'
  | 'handheld_subtle';

/** Reusable procedural camera & controlled impact shake wrapper (zero heavy GPU blur). */
export const CameraMotionRig: React.FC<{
  mode?: CameraMotionMode;
  intensity?: number;
  shakeAtFrame?: number;
  shakeDuration?: number;
  focusBlurInFrames?: number;
  children: React.ReactNode;
  style?: React.CSSProperties;
}> = ({
  mode = 'push_in',
  intensity = 0.85,
  shakeAtFrame,
  shakeDuration = 8,
  focusBlurInFrames = 0,
  children,
  style,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const t = Math.min(1, frame / Math.max(1, durationInFrames - 1));
  const eased = 0.5 - 0.5 * Math.cos(Math.PI * t);
  const k = Math.max(0, Math.min(1.5, intensity));

  let scale = 1;
  let tx = 0;
  let ty = 0;
  if (mode === 'push_in') {
    scale = interpolate(eased, [0, 1], [1.0, 1.0 + 0.08 * k]);
  } else if (mode === 'pull_out') {
    scale = interpolate(eased, [0, 1], [1.0 + 0.08 * k, 1.0]);
  } else if (mode === 'pan_left') {
    scale = 1.04;
    tx = interpolate(eased, [0, 1], [22 * k, -22 * k]);
  } else if (mode === 'pan_right') {
    scale = 1.04;
    tx = interpolate(eased, [0, 1], [-22 * k, 22 * k]);
  } else if (mode === 'zoom_pulse') {
    scale = 1.0 + Math.sin(t * Math.PI) * 0.06 * k;
  } else if (mode === 'handheld_subtle') {
    scale = 1.03;
    tx = noise2D('cam-x', frame * 0.03, 0) * 10 * k;
    ty = noise2D('cam-y', 0, frame * 0.03) * 7 * k;
  }

  if (shakeAtFrame !== undefined && frame >= shakeAtFrame && frame < shakeAtFrame + shakeDuration) {
    const dt = frame - shakeAtFrame;
    const decay = 1 - dt / Math.max(1, shakeDuration);
    tx += Math.sin(dt * 3.1) * 9 * decay * k;
    ty += Math.cos(dt * 4.3) * 6 * decay * k;
  }

  let blurFilter = '';
  if (focusBlurInFrames > 0 && frame < focusBlurInFrames) {
    const b = interpolate(frame, [0, focusBlurInFrames], [6 * k, 0], { extrapolateRight: 'clamp' });
    if (b > 0.25) blurFilter = `blur(${b.toFixed(2)}px)`;
  }

  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        transform: `translate3d(${tx.toFixed(2)}px, ${ty.toFixed(2)}px, 0) scale(${scale.toFixed(4)})`,
        filter: blurFilter || undefined,
        willChange: 'transform',
        ...style,
      }}
    >
      {children}
    </div>
  );
};

/** Depth parallax layer shifting subtly proportional to depth (-1..+1). */
export const ParallaxDepthLayer: React.FC<{
  depth?: number;
  intensity?: number;
  children: React.ReactNode;
  style?: React.CSSProperties;
}> = ({ depth = 0.5, intensity = 1, children, style }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = frame / Math.max(1, durationInFrames - 1);
  const dx = interpolate(p, [0, 1], [-28 * depth * intensity, 28 * depth * intensity]);
  const dy = interpolate(p, [0, 1], [10 * depth * intensity, -10 * depth * intensity]);
  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        transform: `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0)`,
        ...style,
      }}
    >
      {children}
    </div>
  );
};

/** Lightweight ambient particle layer capped strictly at <= 18 particles for fast CPU rendering. */
export const SubtleParticlesLayer: React.FC<{
  color?: string;
  count?: number;
  opacity?: number;
}> = ({ color = '#00F5D4', count = 14, opacity = 0.22 }) => {
  const frame = useCurrentFrame();
  const safeCount = Math.max(0, Math.min(18, Math.round(count)));
  return (
    <svg
      width={1920}
      height={1080}
      viewBox="0 0 1920 1080"
      style={{ position: 'absolute', inset: 0, pointerEvents: 'none', opacity }}
    >
      {Array.from({ length: safeCount }).map((_, i) => {
        const baseX = ((i * 197 + 120) % 1760) + 80;
        const baseY = ((i * 131 + 90) % 900) + 90;
        const dx = Math.sin(frame * 0.02 + i * 1.3) * 24;
        const dy = Math.cos(frame * 0.017 + i * 0.9) * 18;
        const r = 2.2 + (i % 3) * 1.4;
        const a = 0.35 + 0.55 * (0.5 + 0.5 * Math.sin(frame * 0.04 + i));
        return (
          <circle
            key={i}
            cx={(baseX + dx).toFixed(1)}
            cy={(baseY + dy).toFixed(1)}
            r={r}
            fill={color}
            opacity={a.toFixed(2)}
          />
        );
      })}
    </svg>
  );
};
