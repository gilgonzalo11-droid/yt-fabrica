import React from 'react';
import { AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { CHARACTER_META, FONT_MONO } from './motion/shared';
import type { PeekAvatarSpec, ThemeColor } from '../types/master';

const resolveSrc = (src: string): string =>
  /^https?:\/\//i.test(src) || src.startsWith('data:') ? src : staticFile(src);

/**
 * 1. Geometric Match Cut Overlay (10 frames):
 * Expanding circle or solid vertical bar sweeps cleanly out to reveal the new block.
 */
export const MatchCutOverlay: React.FC<{ kind: 'circle' | 'bar'; accent: ThemeColor }> = ({
  kind,
  accent,
}) => {
  const frame = useCurrentFrame();
  if (frame > 10) return null;
  const p = interpolate(frame, [0, 10], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  if (kind === 'bar') {
    const w = interpolate(p, [0, 0.45, 1], [100, 38, 0]);
    return (
      <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 1860 }}>
        <div
          style={{
            position: 'absolute',
            left: `${((100 - w) / 2).toFixed(1)}%`,
            top: 0,
            bottom: 0,
            width: `${w.toFixed(1)}%`,
            backgroundColor: accent,
            opacity: interpolate(p, [0, 1], [0.9, 0]),
            boxShadow: `0 0 60px ${accent}`,
          }}
        />
      </AbsoluteFill>
    );
  }

  // 'circle': expanding ring iris wipe
  const r = interpolate(p, [0, 1], [4, 145]);
  return (
    <AbsoluteFill
      style={{
        pointerEvents: 'none',
        zIndex: 1860,
        background: `radial-gradient(circle at 50% 50%, transparent ${Math.max(0, r - 12).toFixed(1)}%, ${accent} ${r.toFixed(1)}%, #05070B ${(r + 8).toFixed(1)}%)`,
        opacity: interpolate(p, [0, 0.7, 1], [0.95, 0.65, 0]),
      }}
    />
  );
};

/**
 * 2. Brief RGB Chromatic Aberration Glitch (5 frames):
 * Fires cleanly on anxiety, temptation, or mental short-circuit peaks.
 */
export const RgbGlitchOverlay: React.FC<{ triggerFrame?: number }> = ({ triggerFrame = 2 }) => {
  const frame = useCurrentFrame();
  const dt = frame - triggerFrame;
  if (dt < 0 || dt > 5) return null;
  const shift = (dt % 2 === 0 ? 1 : -1) * (8 - dt * 1.1);
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 2340, overflow: 'hidden' }}>
      <AbsoluteFill
        style={{
          backgroundColor: 'rgba(255, 40, 80, 0.14)',
          mixBlendMode: 'screen',
          transform: `translateX(${shift.toFixed(1)}px)`,
        }}
      />
      <AbsoluteFill
        style={{
          backgroundColor: 'rgba(0, 245, 212, 0.14)',
          mixBlendMode: 'screen',
          transform: `translateX(${(-shift).toFixed(1)}px)`,
        }}
      />
      {/* Sharp horizontal glitch scan tear */}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: `${24 + dt * 13}%`,
          height: 22,
          background: 'rgba(255, 255, 255, 0.12)',
          transform: `translateX(${(shift * 2.2).toFixed(1)}px)`,
        }}
      />
    </AbsoluteFill>
  );
};

/**
 * 3. Moving Flashlight Spotlight Overlay:
 * Smoothly sweeps a radial-gradient illumination cone across the frame while dimming the periphery 70%.
 */
export const MovingSpotlightOverlay: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = interpolate(frame, [0, Math.max(30, durationInFrames)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const cx = 42 + Math.sin(p * Math.PI) * 18;
  const cy = 44 + Math.cos(p * Math.PI * 1.2) * 8;
  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle 430px at ${cx.toFixed(1)}% ${cy.toFixed(1)}%, transparent 0%, rgba(5, 7, 11, 0.42) 52%, rgba(5, 7, 11, 0.80) 100%)`,
        pointerEvents: 'none',
        zIndex: 1680,
      }}
    />
  );
};

/**
 * 4. Corner Peeking Trio Avatar ("Avatares reactivos en los bordes"):
 * Pops a character quickly from the bottom-left or bottom-right corner with elastic spring()
 * to react to a line or point upward at data — zero Veo credits spent!
 * Supports drop-in transparent pose PNGs (assets/avatars/) or cleanly masked Trio portrait fallback.
 */
export const TrioPeekAvatar: React.FC<{ spec: PeekAvatarSpec }> = ({ spec }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const meta = CHARACTER_META[spec.charId] ?? CHARACTER_META.EL_HOY;
  const isLeft = spec.side === 'left';
  const isPngCutout = spec.imageSrc.toLowerCase().includes('avatar_pose_') && spec.imageSrc.toLowerCase().endsWith('.png');

  const enterP = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 10, stiffness: 195, mass: 0.78 } });
  const exitP = interpolate(frame, [Math.max(24, durationInFrames - 12), durationInFrames], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const bob = Math.sin(frame / 15) * 4;

  return (
    <div
      style={{
        position: 'absolute',
        bottom: 204,
        ...(isLeft ? { left: 36 } : { right: 36 }),
        zIndex: 1970,
        pointerEvents: 'none',
        opacity: enterP * exitP,
        transform: `translateY(${((1 - enterP) * 95 + bob).toFixed(1)}px) rotate(${isLeft ? 3 : -3}deg)`,
        display: 'flex',
        flexDirection: 'column',
        alignItems: isLeft ? 'flex-start' : 'flex-end',
        gap: 6,
      }}
    >
      {spec.reactionLabel ? (
        <div
          style={{
            padding: '6px 14px',
            borderRadius: 12,
            background: 'rgba(8, 12, 20, 0.92)',
            border: `1.5px solid ${meta.color}`,
            fontFamily: FONT_MONO,
            fontSize: 13,
            fontWeight: 800,
            color: meta.color,
            boxShadow: '0 10px 24px rgba(0,0,0,0.6)',
          }}
        >
          {spec.reactionLabel}
        </div>
      ) : null}

      {isPngCutout ? (
        <Img
          src={resolveSrc(spec.imageSrc)}
          style={{
            height: 230,
            width: 'auto',
            objectFit: 'contain',
            filter: `drop-shadow(0 12px 24px rgba(0,0,0,0.75)) drop-shadow(0 0 14px ${meta.color}55)`,
          }}
        />
      ) : (
        <div
          style={{
            width: 178,
            height: 178,
            borderRadius: '50% 50% 24px 24px',
            overflow: 'hidden',
            border: `3.5px solid ${meta.color}`,
            boxShadow: `0 18px 40px rgba(0,0,0,0.72), 0 0 24px ${meta.color}55`,
            backgroundColor: '#0B0F19',
          }}
        >
          <Img
            src={resolveSrc(spec.imageSrc)}
            style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: 'center 20%' }}
          />
        </div>
      )}
    </div>
  );
};
