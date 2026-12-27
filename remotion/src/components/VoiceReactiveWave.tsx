import React from 'react';
import { visualizeAudio } from '@remotion/media-utils';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { VoiceAudioDataContext } from './motion/shared';

/**
 * Returns a normalized 0..1 voice energy value synced to the real narrator voice track
 * via @remotion/media-utils (with a safe deterministic fallback when rendering stills).
 */
export const useVoiceEnergy = (absoluteFrame?: number): number => {
  const localFrame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const audioData = React.useContext(VoiceAudioDataContext);
  const f = absoluteFrame ?? localFrame;

  if (!audioData) {
    return 0.25 + 0.18 * Math.abs(Math.sin(f / 7));
  }
  try {
    const samples = visualizeAudio({
      fps,
      frame: Math.max(0, f),
      audioData,
      numberOfSamples: 16,
    });
    const avg = samples.reduce((a, b) => a + b, 0) / Math.max(1, samples.length);
    return Math.min(1, Math.max(0.05, avg * 3.4));
  } catch {
    return 0.25 + 0.18 * Math.abs(Math.sin(f / 7));
  }
};

/**
 * Minimalist voice-reactive equalizer wave driven by real narrator audio amplitude.
 */
export const VoiceReactiveWave: React.FC<{
  color?: string;
  bars?: number;
  height?: number;
  barWidth?: number;
  gap?: number;
  absoluteFrame?: number;
  label?: string;
}> = ({
  color = '#00F5D4',
  bars = 16,
  height = 34,
  barWidth = 4,
  gap = 4,
  absoluteFrame,
  label,
}) => {
  const localFrame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const audioData = React.useContext(VoiceAudioDataContext);
  const f = absoluteFrame ?? localFrame;

  let levels: number[] = [];
  if (audioData) {
    try {
      const sampleCount = bars <= 16 ? 16 : 32;
      const raw = visualizeAudio({
        fps,
        frame: Math.max(0, f),
        audioData,
        numberOfSamples: sampleCount,
      });
      levels = Array.from({ length: bars }, (_, idx) => {
        const v = raw[idx % raw.length] ?? 0;
        return Math.min(1, Math.max(0.12, Math.pow(v * 3.2, 0.85)));
      });
    } catch {
      levels = [];
    }
  }

  if (levels.length === 0) {
    levels = Array.from({ length: bars }, (_, idx) => {
      const wave = Math.abs(Math.sin(f * 0.24 + idx * 0.72)) * 0.65 + 0.2;
      return Math.min(1, Math.max(0.14, wave));
    });
  }

  return (
    <div style={{ display: 'inline-flex', alignItems: 'center', gap: 12 }}>
      {label ? (
        <span
          style={{
            fontSize: 12,
            fontWeight: 700,
            letterSpacing: '0.14em',
            textTransform: 'uppercase',
            color,
            opacity: 0.88,
          }}
        >
          {label}
        </span>
      ) : null}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap,
          height,
        }}
      >
        {levels.map((lvl, idx) => (
          <div
            key={idx}
            style={{
              width: barWidth,
              height: Math.max(4, Math.round(lvl * height)),
              borderRadius: 99,
              backgroundColor: color,
              opacity: 0.45 + lvl * 0.55,
              boxShadow: lvl > 0.6 ? `0 0 8px ${color}88` : 'none',
            }}
          />
        ))}
      </div>
    </div>
  );
};
