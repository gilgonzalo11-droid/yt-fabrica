import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import type { SceneSpec } from './types';

const clamp = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' } as const;

const QuoteCard: React.FC<{ s: SceneSpec }> = ({ s }) => (
  <AbsoluteFill
    style={{
      background: 'linear-gradient(135deg, #12121f, #2a1b3d)',
      justifyContent: 'center',
      alignItems: 'center',
      padding: '0 140px',
      textAlign: 'center',
      fontFamily: 'system-ui, -apple-system, Segoe UI, Roboto, sans-serif',
    }}
  >
    <div
      style={{
        width: 96,
        height: 5,
        borderRadius: 999,
        backgroundColor: '#f5c542',
        marginBottom: 40,
      }}
    />
    <p
      style={{
        margin: 0,
        color: '#ffffff',
        fontSize: 78,
        fontWeight: 700,
        lineHeight: 1.24,
        textShadow: '0 10px 30px rgba(0, 0, 0, 0.65)',
      }}
    >
      {s.quoteText ?? s.keyword ?? ''}
    </p>
    {s.quoteAuthor ? (
      <span
        style={{
          marginTop: 34,
          color: '#f5c542',
          fontSize: 34,
          fontWeight: 600,
          letterSpacing: '0.04em',
        }}
      >
        — {s.quoteAuthor}
      </span>
    ) : null}
  </AbsoluteFill>
);

const Media: React.FC<{ s: SceneSpec; style?: React.CSSProperties }> = ({ s, style }) => {
  const { fps } = useVideoConfig();
  const st: React.CSSProperties = { width: '100%', height: '100%', objectFit: 'cover', ...style };
  if (s.kind === 'quote') {
    return <QuoteCard s={s} />;
  }
  if (s.kind === 'video') {
    const rate = s.techniques.includes('speedRamp') && s.ramp ? Math.max(0.25, s.ramp.rate) : 1;
    const trimBefore = Math.max(0, Math.round((s.offset ?? 0) * fps));
    return (
      <OffthreadVideo
        src={staticFile(s.src)}
        style={st}
        muted
        playbackRate={rate}
        trimBefore={trimBefore}
      />
    );
  }
  return <Img src={staticFile(s.src)} style={st} />;
};

const cam = (c: SceneSpec['camera'], t: number, f: number): string => {
  switch (c) {
    case 'pullOut':
      return `scale(${1.15 - 0.15 * t})`;
    case 'panL':
      return `scale(1.12) translateX(${2 - 4 * t}%)`;
    case 'panR':
      return `scale(1.12) translateX(${-2 + 4 * t}%)`;
    case 'handheld':
      return `scale(1.06) translate(${Math.sin(f / 9) * 0.6}%, ${Math.cos(f / 7) * 0.5}%)`;
    default:
      return `scale(${1 + 0.15 * t})`;
  }
};

const Parallax: React.FC<{ s: SceneSpec; t: number }> = ({ s, t }) => {
  if (s.kind === 'quote') return <QuoteCard s={s} />;
  if (s.layers && s.layers.length >= 2) {
    const speeds = [0.4, 1, 1.8];
    return (
      <AbsoluteFill>
        {s.layers.map((l, i) => (
          <AbsoluteFill
            key={l}
            style={{
              transform: `scale(${1.08 + 0.03 * i}) translateX(${(t - 0.5) * 3 * speeds[Math.min(i, 2)]}%)`,
            }}
          >
            <Img src={staticFile(l)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
          </AbsoluteFill>
        ))}
      </AbsoluteFill>
    );
  }
  const mask = 'radial-gradient(ellipse 60% 65% at 50% 50%, #000 60%, transparent 100%)';
  return (
    <AbsoluteFill>
      <AbsoluteFill
        style={{
          transform: `scale(${1.25 + 0.04 * t}) translateX(${-1.5 * t}%)`,
          filter: 'blur(10px) brightness(.85)',
        }}
      >
        <Media s={s} />
      </AbsoluteFill>
      <AbsoluteFill
        style={{
          transform: `scale(${1 + 0.1 * t}) translateX(${2 * t}%)`,
          WebkitMaskImage: mask,
          maskImage: mask,
        }}
      >
        <Media s={s} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Framed: React.FC<{ s: SceneSpec }> = ({ s }) => {
  const f = useCurrentFrame();
  if (s.kind === 'quote') return <QuoteCard s={s} />;
  const enter = interpolate(f, [0, 14], [0, 1], {
    ...clamp,
    easing: Easing.out(Easing.back(1.4)),
  });
  const k = s.frameStyle ?? 'polaroid';
  const baseRotate = k === 'polaroid' ? `rotate(${-3 * enter}deg) ` : '';
  const box: React.CSSProperties =
    k === 'polaroid'
      ? { width: 760, padding: '18px 18px 80px', background: '#fff' }
      : k === 'window'
        ? { width: 1100, background: '#1c1c1e', borderRadius: 14, paddingTop: 44, position: 'relative' }
        : { width: 1000, border: '14px solid #111', borderRadius: 28, overflow: 'hidden' };

  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ filter: 'blur(12px) brightness(.55)', transform: 'scale(1.2)' }}>
        <Media s={s} />
      </AbsoluteFill>
      <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center' }}>
        <div
          style={{
            ...box,
            boxShadow: '0 30px 80px rgba(0,0,0,.6)',
            transform: `${baseRotate}translateY(${(1 - enter) * 120}px) scale(${0.85 + 0.15 * enter})`,
            opacity: enter,
          }}
        >
          {k === 'window' && (
            <div style={{ position: 'absolute', top: 14, left: 16, display: 'flex', gap: 8 }}>
              {['#ff5f57', '#febc2e', '#28c840'].map((c) => (
                <i key={c} style={{ width: 14, height: 14, borderRadius: 7, background: c }} />
              ))}
            </div>
          )}
          <div style={{ width: '100%', height: k === 'polaroid' ? 660 : 620, overflow: 'hidden' }}>
            <Media s={s} />
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Kinetic: React.FC<{ text: string; total: number }> = ({ text, total }) => {
  const f = useCurrentFrame();
  const words = text.trim().split(/\s+/).filter(Boolean).slice(0, 5);
  if (words.length === 0) return null;

  const end = Math.max(7, Math.min(total - 2, 75));
  const outStart = Math.max(1, end - 6);
  const outEnd = Math.max(outStart + 1, end);
  const out = interpolate(f, [outStart, outEnd], [1, 0], clamp);

  return (
    <AbsoluteFill
      style={{
        justifyContent: 'flex-end',
        alignItems: 'center',
        paddingBottom: 170,
        opacity: out,
        pointerEvents: 'none',
      }}
    >
      <div style={{ display: 'flex', gap: 28, flexWrap: 'wrap', justifyContent: 'center', maxWidth: 1600 }}>
        {words.map((w, i) => {
          const a = interpolate(f, [6 + i * 3, 12 + i * 3], [0, 1], {
            ...clamp,
            easing: Easing.out(Easing.back(1.8)),
          });
          return (
            <span
              key={i}
              style={{
                fontFamily: 'Impact, Arial Black, sans-serif',
                fontSize: 130,
                color: '#fff',
                textTransform: 'uppercase',
                WebkitTextStroke: '3px #000',
                textShadow: '0 8px 24px rgba(0,0,0,.7)',
                transform: `scale(${0.7 + 0.3 * a})`,
                opacity: a,
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const Scene: React.FC<{ s: SceneSpec }> = ({ s }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const total = Math.max(1, Math.round(s.dur * fps));
  const t = Easing.inOut(Easing.quad)(Math.min(1, f / total));
  const has = (x: SceneSpec['techniques'][number]) => s.techniques.includes(x);

  let punch = 1;
  if (has('zoomPunch')) {
    for (const p of s.punchAt ?? []) {
      const f0 = Math.round(p * fps);
      punch = Math.max(
        punch,
        interpolate(f, [f0, f0 + 6, f0 + 18], [1, 1.18, 1], {
          ...clamp,
          easing: Easing.out(Easing.cubic),
        })
      );
    }
  }

  let wrap: React.CSSProperties = {};
  if (has('transition') && s.transitionOut === 'whipPan') {
    const k = interpolate(f, [Math.max(0, total - 6), total + 10], [0, 1], clamp);
    wrap = { transform: `translateX(${-105 * k}%)`, filter: `blur(${24 * k}px)` };
  } else if (has('transition') && s.transitionOut === 'circleMask') {
    const radius = interpolate(f, [Math.max(0, total - 4), total + 10], [150, 0], clamp);
    wrap = { clipPath: `circle(${radius}% at 50% 50%)` };
  }

  const content =
    s.kind === 'quote' ? (
      <QuoteCard s={s} />
    ) : has('frame') ? (
      <Framed s={s} />
    ) : has('parallax') ? (
      <Parallax s={s} t={t} />
    ) : (
      <Media s={s} />
    );
  const p0 = s.punchAt?.[0];
  const sfx = s.sfx ?? [];

  return (
    <AbsoluteFill style={wrap}>
      <AbsoluteFill style={{ transform: `${has('camera') ? cam(s.camera, t, f) : ''} scale(${punch})` }}>
        {content}
      </AbsoluteFill>
      {has('kinetic') && s.keyword && s.kind !== 'quote' ? <Kinetic text={s.keyword} total={total} /> : null}
      {s.audio ? <Audio src={staticFile(s.audio)} /> : null}
      {sfx.includes('whoosh') && (
        <Sequence from={0}>
          <Audio src={staticFile('sfx/whoosh.wav')} volume={0.5} />
        </Sequence>
      )}
      {sfx.includes('riser') && p0 !== undefined && (
        <Sequence from={Math.max(0, Math.round((p0 - 1.5) * fps))}>
          <Audio src={staticFile('sfx/riser.wav')} volume={0.4} />
        </Sequence>
      )}
      {sfx.includes('hit') && p0 !== undefined && (
        <Sequence from={Math.max(0, Math.round(p0 * fps))}>
          <Audio src={staticFile('sfx/hit.wav')} volume={0.6} />
        </Sequence>
      )}
    </AbsoluteFill>
  );
};
