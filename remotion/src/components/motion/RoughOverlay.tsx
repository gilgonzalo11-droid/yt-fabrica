import React from 'react';
import rough from 'roughjs';
import type { Drawable } from 'roughjs/bin/core';

const gen = rough.generator();

function drawableToPaths(drawable: Drawable): Array<{ d: string; stroke: string; strokeWidth: number; fill: string }> {
  const info = gen.toPaths(drawable);
  return info.map((p) => ({
    d: p.d,
    stroke: p.stroke || 'none',
    strokeWidth: p.strokeWidth || 3,
    fill: p.fill || 'none',
  }));
}

export const RoughSvgPaths: React.FC<{
  drawable: Drawable;
  progress?: number; // 0..1 stroke draw progress
  maxLen?: number;
}> = ({ drawable, progress = 1, maxLen = 1400 }) => {
  const paths = React.useMemo(() => drawableToPaths(drawable), [drawable]);
  const clamped = Math.max(0, Math.min(1, progress));
  const dashOffset = maxLen * (1 - clamped);
  return (
    <>
      {paths.map((p, idx) => (
        <path
          key={idx}
          d={p.d}
          stroke={p.stroke}
          strokeWidth={p.strokeWidth}
          fill={p.fill}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeDasharray={maxLen}
          strokeDashoffset={dashOffset}
        />
      ))}
    </>
  );
};

export const RoughHandArrow: React.FC<{
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  color?: string;
  strokeWidth?: number;
  progress?: number;
  seed?: number;
}> = ({ x1, y1, x2, y2, color = '#FF3B5C', strokeWidth = 5, progress = 1, seed = 17 }) => {
  const { shaft, head1, head2 } = React.useMemo(() => {
    const mx = (x1 + x2) / 2 + (y2 - y1) * 0.12;
    const my = (y1 + y2) / 2 - (x2 - x1) * 0.14;
    const angle = Math.atan2(y2 - my, x2 - mx);
    const hl = 26;
    const a1x = x2 - hl * Math.cos(angle - 0.52);
    const a1y = y2 - hl * Math.sin(angle - 0.52);
    const a2x = x2 - hl * Math.cos(angle + 0.52);
    const a2y = y2 - hl * Math.sin(angle + 0.52);
    const opts = { stroke: color, strokeWidth, roughness: 2.1, bowing: 1.8, seed };
    return {
      shaft: gen.curve(
        [
          [x1, y1],
          [mx, my],
          [x2, y2],
        ],
        opts
      ),
      head1: gen.line(x2, y2, a1x, a1y, { ...opts, seed: seed + 1 }),
      head2: gen.line(x2, y2, a2x, a2y, { ...opts, seed: seed + 2 }),
    };
  }, [x1, y1, x2, y2, color, strokeWidth, seed]);

  const headProg = Math.max(0, Math.min(1, (progress - 0.55) / 0.45));
  return (
    <g>
      <RoughSvgPaths drawable={shaft} progress={Math.min(1, progress / 0.72)} maxLen={900} />
      <RoughSvgPaths drawable={head1} progress={headProg} maxLen={120} />
      <RoughSvgPaths drawable={head2} progress={headProg} maxLen={120} />
    </g>
  );
};

export const RoughHandCircle: React.FC<{
  cx: number;
  cy: number;
  rx: number;
  ry: number;
  color?: string;
  strokeWidth?: number;
  progress?: number;
  seed?: number;
}> = ({ cx, cy, rx, ry, color = '#FF3B5C', strokeWidth = 4.5, progress = 1, seed = 23 }) => {
  const drawable = React.useMemo(
    () =>
      gen.ellipse(cx, cy, rx * 2, ry * 2, {
        stroke: color,
        strokeWidth,
        roughness: 2.4,
        bowing: 1.6,
        seed,
      }),
    [cx, cy, rx, ry, color, strokeWidth, seed]
  );
  return <RoughSvgPaths drawable={drawable} progress={progress} maxLen={1800} />;
};

export const RoughHandBox: React.FC<{
  x: number;
  y: number;
  w: number;
  h: number;
  color?: string;
  strokeWidth?: number;
  progress?: number;
  seed?: number;
}> = ({ x, y, w, h, color = '#00F5D4', strokeWidth = 3.5, progress = 1, seed = 31 }) => {
  const drawable = React.useMemo(
    () =>
      gen.rectangle(x, y, w, h, {
        stroke: color,
        strokeWidth,
        roughness: 2.0,
        bowing: 1.5,
        seed,
      }),
    [x, y, w, h, color, strokeWidth, seed]
  );
  return <RoughSvgPaths drawable={drawable} progress={progress} maxLen={2200} />;
};

export const RoughHandUnderline: React.FC<{
  x1: number;
  y: number;
  x2: number;
  color?: string;
  strokeWidth?: number;
  progress?: number;
  seed?: number;
}> = ({ x1, y, x2, color = '#F59E0B', strokeWidth = 4.5, progress = 1, seed = 41 }) => {
  const drawable = React.useMemo(
    () =>
      gen.line(x1, y, x2, y - 2, {
        stroke: color,
        strokeWidth,
        roughness: 2.2,
        bowing: 1.8,
        seed,
      }),
    [x1, y, x2, color, strokeWidth, seed]
  );
  return <RoughSvgPaths drawable={drawable} progress={progress} maxLen={1200} />;
};
