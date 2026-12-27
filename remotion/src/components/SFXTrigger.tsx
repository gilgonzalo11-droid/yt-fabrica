import React from 'react';
import { Audio, Sequence, staticFile } from 'remotion';

export interface SFXTriggerProps {
  atFrame: number;
  sound: string;
  volume?: number; // linear [0..1] OR dB (e.g. -14)
  durationInFrames?: number;
}

export const dbToLinear = (value: number | undefined, fallback = 0.22): number => {
  if (typeof value !== 'number' || !Number.isFinite(value)) return fallback;
  if (value <= 0) {
    return Math.min(1, Math.max(0.01, Math.pow(10, value / 20)));
  }
  return Math.min(1, Math.max(0, value));
};

export const SFXTrigger: React.FC<SFXTriggerProps> = ({
  atFrame,
  sound,
  volume = -16,
  durationInFrames = 45,
}) => {
  if (!sound) return null;
  const cleanName = sound.replace(/^sfx[\\/]/i, '');
  const src =
    /^https?:\/\//i.test(sound) || sound.startsWith('/')
      ? sound
      : staticFile(`sfx/${cleanName}`);
  const from = Math.max(0, Math.round(atFrame));
  const linearVol = dbToLinear(volume, 0.22);

  return (
    <Sequence from={from} durationInFrames={Math.max(15, Math.round(durationInFrames))}>
      <Audio src={src} volume={linearVol} />
    </Sequence>
  );
};
