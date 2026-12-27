import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import type { WordTimestamp } from '../../types/master';
import {
  FONT_DISPLAY,
  SceneArtContext,
  FONT_UI,
  type MotionSceneProps,
  fitFontSize,
  snappySpring,
} from './shared';

export const KineticPunchline: React.FC<MotionSceneProps> = ({
  themeColor,
  chapterLabel,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const art = React.useContext(SceneArtContext);
  const displayFont = art.displayFont ?? FONT_DISPLAY;

  const segStartSec = Number(props?.segmentStartSec ?? 0);
  const nowAbsSec = segStartSec + frame / Math.max(1, fps);
  const rawWords = Array.isArray(props?.wordTimestamps)
    ? (props?.wordTimestamps as WordTimestamp[])
    : [];

  const explicit = props?.punchline ?? title ?? props?.title;
  const fallbackStr = String(explicit ?? props?.spokenText ?? '').trim();
  const words: WordTimestamp[] = React.useMemo(() => {
    if (!explicit && rawWords.length > 0) return rawWords;
    const parts = fallbackStr.split(/\s+/).filter(Boolean);
    const interval = Math.min(0.24, durationInFrames / Math.max(1, fps * parts.length * 2));
    return parts.map((text, idx) => ({
      text,
      start_sec: segStartSec + idx * interval,
      end_sec: segStartSec + (idx + 1) * interval,
    }));
  }, [rawWords, explicit, fallbackStr, segStartSec, durationInFrames, fps]);

  const fullText = words.map((w) => w.text).join(' ');
  const fontSize = fitFontSize(fullText, 88, 1420, 4, 22, displayFont);

  // Subtle animated radial glow + film grain pulse
  const glowScale = 1 + Math.sin(frame / 14) * 0.06;
  const grainOffsetX = (frame * 17) % 120;
  const grainOffsetY = (frame * 23) % 120;

  let activeIdx = words.findIndex((w) => nowAbsSec >= w.start_sec && nowAbsSec <= w.end_sec + 0.06);
  if (activeIdx < 0) {
    for (let i = words.length - 1; i >= 0; i--) {
      if (nowAbsSec >= words[i].start_sec) {
        activeIdx = i;
        break;
      }
    }
  }

  return (
    <AbsoluteFill style={{ backgroundColor: '#05070B', overflow: 'hidden', fontFamily: FONT_UI }}>
      {/* Breathing radial aura */}
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 48%, ${themeColor}2A 0%, rgba(5,7,11,0.96) 62%)`,
          transform: `scale(${glowScale.toFixed(3)})`,
        }}
      />

      {/* Subtle animated dark grain texture */}
      <AbsoluteFill
        style={{
          opacity: 0.07,
          backgroundImage:
            'radial-gradient(rgba(255,255,255,0.65) 1px, transparent 0), radial-gradient(rgba(255,255,255,0.35) 1px, transparent 0)',
          backgroundSize: '28px 28px',
          backgroundPosition: `${grainOffsetX}px ${grainOffsetY}px, ${-grainOffsetX}px ${grainOffsetY + 14}px`,
          pointerEvents: 'none',
        }}
      />

      {/* Centered kinetic typography synchronized word-by-word */}
      <AbsoluteFill
        style={{
          padding: '110px 150px 130px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          gap: 28,
        }}
      >
        {chapterLabel ? (
          <div
            style={{
              fontSize: 16,
              fontWeight: 800,
              letterSpacing: '0.2em',
              color: themeColor,
              padding: '6px 18px',
              borderRadius: 999,
              border: `1.5px solid ${themeColor}66`,
              background: `${themeColor}14`,
              textTransform: 'uppercase',
            }}
          >
            {chapterLabel}
          </div>
        ) : null}

        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            justifyContent: 'center',
            alignItems: 'center',
            columnGap: '22px',
            rowGap: '14px',
            maxWidth: 1520,
            textAlign: 'center',
          }}
        >
          {words.map((w, idx) => {
            const appearFrame = Math.max(0, Math.round((w.start_sec - segStartSec) * fps) - 1);
            const p = snappySpring(frame, fps, appearFrame);
            const isActive = idx === activeIdx;
            const isPast = idx < activeIdx;
            const ty = interpolate(p, [0, 1], [32, 0], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            const scale = isActive ? 1.07 : 1.0;

            return (
              <span
                key={`${idx}-${w.text}`}
                style={{
                  fontFamily: displayFont,
                  fontSize,
                  lineHeight: 1.06,
                  letterSpacing: '0.02em',
                  textTransform: 'uppercase',
                  color: isActive ? '#05070B' : isPast ? '#FFFFFF' : 'rgba(255,255,255,0.45)',
                  backgroundColor: isActive ? themeColor : 'transparent',
                  padding: isActive ? '4px 18px' : '4px 4px',
                  borderRadius: isActive ? 12 : 0,
                  boxShadow: isActive ? `0 0 36px ${themeColor}66` : 'none',
                  textShadow: isActive ? 'none' : '0 8px 30px rgba(0,0,0,0.85)',
                  opacity: p,
                  transform: `translateY(${ty.toFixed(1)}px) scale(${scale})`,
                  display: 'inline-block',
                }}
              >
                {w.text}
              </span>
            );
          })}
        </div>

        {/* Minimal glowing accent bar */}
        <div
          style={{
            width: Math.round(220 * snappySpring(frame, fps, 4)),
            height: 5,
            borderRadius: 4,
            backgroundColor: themeColor,
            boxShadow: `0 0 22px ${themeColor}`,
            marginTop: 8,
          }}
        />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
