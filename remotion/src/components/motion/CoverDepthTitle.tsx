import React from 'react';
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DARK_BG,
  FONT_BEBAS,
  FONT_MONO,
  type MotionSceneProps,
  clampStr,
  fitFontSize,
  snappySpring,
  useThemeSpec,
} from './shared';
import { useVoiceEnergy } from '../VoiceReactiveWave';
import { Wireframe3DObject } from './Wireframe3DObject';

const resolveSrc = (src?: string): string => {
  if (!src) return '';
  if (/^https?:\/\//i.test(src) || src.startsWith('data:')) return src;
  return staticFile(src);
};

/**
 * Magazine Cover Depth-Title Effect ("Texto detrás del personaje"):
 * 3-layer sandwich for major chapter starts:
 *   Layer 1: Blurred darkened atmosphere + voice-reactive radial halo
 *   Layer 2: Giant bold uppercase chapter typography spanning full width
 *   Layer 3: Foreground character pop-out (transparent PNG cutout if available,
 *            otherwise clean feathered portrait depth mask rising in front of the letters)
 */
export const CoverDepthTitle: React.FC<MotionSceneProps> = ({
  themeColor,
  chapterLabel,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();

  const imageSrc = typeof props?.imageSrc === 'string' ? props.imageSrc : '';
  const cutoutSrc = typeof props?.cutoutSrc === 'string' ? props.cutoutSrc : '';
  const segStartSec = Number(props?.segmentStartSec ?? 0);
  const voiceEnergy = useVoiceEnergy(Math.round(segStartSec * fps) + frame);

  const bigTitle = clampStr(title ?? props?.title ?? chapterLabel, '', 38).toUpperCase();
  const tagText = clampStr(chapterLabel, '', 28).toUpperCase();

  const titleP = snappySpring(frame, fps, 3);
  const fgP = snappySpring(frame, fps, 8);
  const driftScale = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [1.02, 1.09], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const giantSize = fitFontSize(bigTitle, 174, 1680, 2, 92);

  return (
    <AbsoluteFill style={{ backgroundColor: DARK_BG, overflow: 'hidden', fontFamily: theme.bodyFont }}>
      {/* LAYER 1: Darkened atmospheric backdrop (hardware-friendly without full-frame blur) */}
      {imageSrc ? (
        <AbsoluteFill style={{ opacity: 0.28, transform: 'scale(1.08)' }}>
          <Img src={resolveSrc(imageSrc)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
        </AbsoluteFill>
      ) : null}

      {/* Voice-reactive ambient rim glow + minimalist rotating 3D wireframe object behind the cover title */}
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 56%, ${themeColor}${Math.round(28 + voiceEnergy * 42).toString(16).padStart(2, '0')} 0%, transparent 56%)`,
          pointerEvents: 'none',
        }}
      />
      <AbsoluteFill
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1,
          pointerEvents: 'none',
        }}
      >
        <Wireframe3DObject
          shape={
            bigTitle.length % 4 === 0
              ? 'hourglass'
              : bigTitle.length % 4 === 1
                ? 'compass'
                : bigTitle.length % 4 === 2
                  ? 'particle_sphere'
                  : 'cube'
          }
          color={themeColor}
          size={620}
          opacity={0.34}
        />
      </AbsoluteFill>

      {/* LAYER 2: GIANT COVER TITLE BEHIND CHARACTER */}
      <AbsoluteFill
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'flex-start',
          paddingTop: 146,
          paddingLeft: 80,
          paddingRight: 80,
          textAlign: 'center',
          zIndex: 2,
          opacity: titleP,
          transform: `translateY(${((1 - titleP) * 44).toFixed(1)}px)`,
        }}
      >
        <div
          style={{
            fontFamily: FONT_MONO,
            fontSize: 18,
            fontWeight: 700,
            letterSpacing: '0.24em',
            color: themeColor,
            padding: '7px 22px',
            borderRadius: 999,
            border: `1.5px solid ${themeColor}88`,
            background: 'rgba(7, 10, 15, 0.62)',
            marginBottom: 22,
          }}
        >
          {tagText}
        </div>
        <div
          style={{
            fontFamily: theme.id === 'stoic' ? theme.displayFont : FONT_BEBAS,
            fontSize: giantSize,
            fontWeight: 800,
            lineHeight: 0.94,
            letterSpacing: '0.02em',
            color: '#F8FAFC',
            textShadow: `0 20px 60px rgba(0, 0, 0, 0.85), 0 0 40px ${themeColor}33`,
            maxWidth: 1720,
          }}
        >
          {bigTitle}
        </div>
      </AbsoluteFill>

      {/* LAYER 3: FOREGROUND CHARACTER POP-OUT OVERLAPPING LOWER LETTERS */}
      {(cutoutSrc || imageSrc) ? (
        <AbsoluteFill
          style={{
            zIndex: 2,
            display: 'flex',
            alignItems: 'flex-end',
            justifyContent: 'center',
            pointerEvents: 'none',
            opacity: fgP,
            transform: `translateY(${((1 - fgP) * 56).toFixed(1)}px) scale(${driftScale.toFixed(4)})`,
          }}
        >
          {cutoutSrc ? (
            <Img
              src={resolveSrc(cutoutSrc)}
              style={{
                height: '76%',
                width: 'auto',
                objectFit: 'contain',
                filter: `drop-shadow(0 0 28px ${themeColor}55) drop-shadow(0 24px 48px rgba(0,0,0,0.85))`,
              }}
            />
          ) : (
            <div
              style={{
                width: 980,
                height: 670,
                overflow: 'hidden',
                WebkitMaskImage:
                  'radial-gradient(ellipse 46% 62% at 50% 54%, #000 54%, rgba(0,0,0,0.82) 70%, transparent 94%)',
                maskImage:
                  'radial-gradient(ellipse 46% 62% at 50% 54%, #000 54%, rgba(0,0,0,0.82) 70%, transparent 94%)',
              }}
            >
              <Img
                src={resolveSrc(imageSrc)}
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'cover',
                  objectPosition: 'center 25%',
                }}
              />
            </div>
          )}
        </AbsoluteFill>
      ) : null}

      {/* Bottom dark fade for clean subtitle readability */}
      <AbsoluteFill
        style={{
          zIndex: 5,
          background: 'linear-gradient(to top, rgba(7,10,15,0.88) 0%, transparent 32%)',
          pointerEvents: 'none',
        }}
      />
    </AbsoluteFill>
  );
};
