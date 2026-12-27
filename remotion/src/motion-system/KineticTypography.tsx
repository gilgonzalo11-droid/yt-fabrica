import React from 'react';
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { computeTextAnimation } from './animations';
import { REINICIA_BRAND_PALETTE, resolveFontFamily } from './presets';
import type { FontFamilyKey, TextAnimationKind } from './types';

/** 1. Giant central hero word occupying visual focus with optional single-letter accent. */
export const GiantHeroWord: React.FC<{
  word: string;
  accentColor?: string;
  highlightLetterIndex?: number;
  font?: FontFamilyKey;
  fontSize?: number;
  animation?: TextAnimationKind;
  delayFrames?: number;
}> = ({
  word,
  accentColor = REINICIA_BRAND_PALETTE.EL_HOY,
  highlightLetterIndex = 0,
  font = 'anton',
  fontSize = 156,
  animation = 'punch',
  delayFrames = 0,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const anim = computeTextAnimation(animation, Math.max(0, frame - delayFrames), fps);
  const chars = Array.from(word.toUpperCase());

  return (
    <div
      style={{
        fontFamily: resolveFontFamily(font),
        fontSize,
        lineHeight: 0.96,
        letterSpacing: '0.03em',
        color: '#FFFFFF',
        textShadow: `0 16px 48px rgba(0,0,0,0.82), 0 0 42px ${accentColor}33`,
        ...anim.style,
      }}
    >
      {chars.map((ch, i) => (
        <span key={i} style={i === highlightLetterIndex ? { color: accentColor } : undefined}>
          {ch}
        </span>
      ))}
    </div>
  );
};

/** 2. Mixed-scale composition: giant central focal word flanked by small lateral/support words. */
export const SplitScaleHeadline: React.FC<{
  leftSmall?: string;
  centerGiant: string;
  rightSmall?: string;
  supportLine?: string;
  accentColor?: string;
  delayFrames?: number;
}> = ({
  leftSmall,
  centerGiant,
  rightSmall,
  supportLine,
  accentColor = REINICIA_BRAND_PALETTE.EL_AHORA,
  delayFrames = 0,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const f = Math.max(0, frame - delayFrames);
  const mainAnim = computeTextAnimation('scale_in', f, fps, { durationFrames: 14 });
  const sideAnim = computeTextAnimation('fade', Math.max(0, f - 6), fps, { durationFrames: 12 });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 14, textAlign: 'center' }}>
      <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'center', gap: 28, flexWrap: 'wrap' }}>
        {leftSmall ? (
          <span
            style={{
              fontFamily: resolveFontFamily('space_grotesk'),
              fontSize: 30,
              fontWeight: 600,
              letterSpacing: '0.14em',
              textTransform: 'uppercase',
              color: '#94A3B8',
              ...sideAnim.style,
            }}
          >
            {leftSmall}
          </span>
        ) : null}
        <span
          style={{
            fontFamily: resolveFontFamily('anton'),
            fontSize: 132,
            lineHeight: 0.96,
            color: accentColor,
            textShadow: `0 12px 40px rgba(0,0,0,0.85), 0 0 36px ${accentColor}44`,
            ...mainAnim.style,
          }}
        >
          {centerGiant.toUpperCase()}
        </span>
        {rightSmall ? (
          <span
            style={{
              fontFamily: resolveFontFamily('space_grotesk'),
              fontSize: 30,
              fontWeight: 600,
              letterSpacing: '0.14em',
              textTransform: 'uppercase',
              color: '#94A3B8',
              ...sideAnim.style,
            }}
          >
            {rightSmall}
          </span>
        ) : null}
      </div>
      {supportLine ? (
        <div
          style={{
            fontFamily: resolveFontFamily('inter'),
            fontSize: 34,
            fontWeight: 600,
            color: '#E2E8F0',
            maxWidth: 1280,
            ...sideAnim.style,
          }}
        >
          {supportLine}
        </div>
      ) : null}
    </div>
  );
};

/** 3. Individual letters entering from distinct alternating directions with per-letter highlight. */
export const DirectionalLetterReveal: React.FC<{
  text: string;
  accentColor?: string;
  highlightIndices?: number[];
  fontSize?: number;
  delayFrames?: number;
}> = ({
  text,
  accentColor = REINICIA_BRAND_PALETTE.EL_HOY,
  highlightIndices = [0],
  fontSize = 96,
  delayFrames = 0,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const hiSet = new Set(highlightIndices);
  const chars = Array.from(text);

  return (
    <div
      style={{
        display: 'inline-flex',
        flexWrap: 'wrap',
        justifyContent: 'center',
        fontFamily: resolveFontFamily('space_grotesk'),
        fontSize,
        fontWeight: 800,
        letterSpacing: '0.04em',
        color: '#FFFFFF',
      }}
    >
      {chars.map((ch, idx) => {
        const localF = Math.max(0, frame - delayFrames - idx * 2);
        const s = spring({ frame: localF, fps, config: { damping: 14, stiffness: 210, mass: 0.7 } });
        const dir = idx % 4;
        const dx = dir === 0 ? -36 * (1 - s) : dir === 1 ? 36 * (1 - s) : 0;
        const dy = dir === 2 ? -36 * (1 - s) : dir === 3 ? 36 * (1 - s) : 0;
        return (
          <span
            key={idx}
            style={{
              display: 'inline-block',
              whiteSpace: ch === ' ' ? 'pre' : undefined,
              color: hiSet.has(idx) ? accentColor : '#FFFFFF',
              opacity: Math.min(1, s * 1.4),
              transform: `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0)`,
              textShadow: hiSet.has(idx) ? `0 0 24px ${accentColor}66` : '0 6px 20px rgba(0,0,0,0.75)',
            }}
          >
            {ch}
          </span>
        );
      })}
    </div>
  );
};

/** 4. Progressive multi-block phrase builder (blocks stagger cleanly into view). */
export const ProgressivePhraseBlocks: React.FC<{
  blocks: Array<{ label?: string; text: string; emphasize?: boolean }>;
  accentColor?: string;
  staggerFrames?: number;
}> = ({ blocks, accentColor = REINICIA_BRAND_PALETTE.EL_HOY, staggerFrames = 14 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18, maxWidth: 1380, width: '100%' }}>
      {blocks.map((blk, i) => {
        const localF = Math.max(0, frame - i * staggerFrames);
        const anim = computeTextAnimation('mask_reveal', localF, fps, { durationFrames: 14 });
        return (
          <div
            key={i}
            style={{
              padding: '18px 28px',
              borderRadius: 14,
              background: blk.emphasize ? `${accentColor}1A` : 'rgba(13, 19, 29, 0.84)',
              border: `1px solid ${blk.emphasize ? accentColor : 'rgba(255,255,255,0.12)'}`,
              borderLeft: `5px solid ${blk.emphasize ? accentColor : '#64748B'}`,
              ...anim.style,
            }}
          >
            {blk.label ? (
              <div
                style={{
                  fontFamily: resolveFontFamily('jetbrains_mono'),
                  fontSize: 16,
                  fontWeight: 700,
                  letterSpacing: '0.14em',
                  color: blk.emphasize ? accentColor : '#94A3B8',
                  marginBottom: 6,
                  textTransform: 'uppercase',
                }}
              >
                {blk.label}
              </div>
            ) : null}
            <div
              style={{
                fontFamily: resolveFontFamily('space_grotesk'),
                fontSize: blk.emphasize ? 44 : 34,
                fontWeight: blk.emphasize ? 800 : 600,
                color: '#FFFFFF',
                lineHeight: 1.2,
              }}
            >
              {blk.text}
            </div>
          </div>
        );
      })}
    </div>
  );
};

/** 5. Masked text reveal with accent wiping bar. */
export const MaskedTextReveal: React.FC<{
  text: string;
  accentColor?: string;
  fontSize?: number;
  delayFrames?: number;
  fontFamily?: string;
}> = ({ text, accentColor = REINICIA_BRAND_PALETTE.EL_HOY, fontSize = 68, delayFrames = 0, fontFamily = resolveFontFamily('space_grotesk') }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const delay = Math.min(delayFrames, Math.floor(durationInFrames * 0.15));
  const f = Math.max(0, frame - delay) * Math.max(1, 28 / Math.max(1, durationInFrames - delay - 1));
  const p = interpolate(f, [0, 16], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) });
  const barX = interpolate(f, [0, 10, 22], [0, 0, 102], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const barW = interpolate(f, [0, 10, 22], [0, 100, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <div style={{ position: 'relative', display: 'inline-block', maxWidth: '100%', flexShrink: 0, boxSizing: 'border-box', overflow: 'hidden', lineHeight: 1.2, padding: '10px 10px 14px' }}>
      <span
        style={{
          fontFamily,
          fontSize,
          lineHeight: 1.12,
          overflowWrap: 'anywhere',
          fontWeight: 800,
          color: '#FFFFFF',
          opacity: p > 0.35 ? 1 : 0,
        }}
      >
        {text}
      </span>
      <div
        style={{
          position: 'absolute',
          top: 0,
          bottom: 0,
          left: `${barX.toFixed(1)}%`,
          width: `${barW.toFixed(1)}%`,
          backgroundColor: accentColor,
          borderRadius: 6,
        }}
      />
    </div>
  );
};

/** 6. Visual text transformation (cross-morphing old belief -> new clarity). */
export const MorphingHeadline: React.FC<{
  beforeText: string;
  afterText: string;
  switchAtFrame?: number;
  accentColor?: string;
}> = ({
  beforeText,
  afterText,
  switchAtFrame = 42,
  accentColor = REINICIA_BRAND_PALETTE.EL_HOY,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = interpolate(frame, [switchAtFrame - 8, switchAtFrame + 8], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const afterSpring = spring({
    frame: Math.max(0, frame - switchAtFrame),
    fps,
    config: { damping: 13, stiffness: 200, mass: 0.7 },
  });

  return (
    <div style={{ position: 'relative', width: '100%', maxWidth: 1520, minHeight: 148, display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center' }}>
      <div
        style={{
          position: 'absolute',
          width: '100%',
          fontFamily: resolveFontFamily('space_grotesk'),
          fontSize: beforeText.length > 26 ? 56 : 66,
          fontWeight: 700,
          lineHeight: 1.15,
          color: '#94A3B8',
          textDecoration: t > 0.2 ? 'line-through' : 'none',
          opacity: 1 - t,
          transform: `translateY(${(-26 * t).toFixed(1)}px) scale(${(1 - 0.1 * t).toFixed(3)})`,
        }}
      >
        {beforeText}
      </div>
      <div
        style={{
          position: 'absolute',
          width: '100%',
          fontFamily: resolveFontFamily('anton'),
          fontSize: afterText.length > 24 ? 72 : 84,
          lineHeight: 1.08,
          letterSpacing: '0.03em',
          color: accentColor,
          opacity: t,
          transform: `translateY(${(26 * (1 - afterSpring)).toFixed(1)}px) scale(${(0.92 + 0.08 * afterSpring).toFixed(3)})`,
          textShadow: `0 10px 34px ${accentColor}44`,
        }}
      >
        {afterText.toUpperCase()}
      </div>
    </div>
  );
};

/** 7. Verified numerical stat callout (explicitly supports conceptual/verified source footnote). */
export const StatCalloutText: React.FC<{
  value: number;
  prefix?: string;
  suffix?: string;
  label: string;
  sourceNote?: string;
  accentColor?: string;
}> = ({
  value,
  prefix = '',
  suffix = '',
  label,
  sourceNote,
  accentColor = REINICIA_BRAND_PALETTE.EL_HOY,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame, fps, config: { damping: 18, stiffness: 120, mass: 0.9 } });
  const current = Math.round(value * p);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', gap: 10 }}>
      <div
        style={{
          fontFamily: resolveFontFamily('anton'),
          fontSize: 136,
          lineHeight: 0.95,
          color: accentColor,
          textShadow: `0 14px 44px ${accentColor}38`,
        }}
      >
        {`${prefix}${current.toLocaleString('es-AR')}${suffix}`}
      </div>
      <div style={{ fontFamily: resolveFontFamily('space_grotesk'), fontSize: 36, fontWeight: 700, color: '#FFFFFF', maxWidth: 960 }}>
        {label}
      </div>
      {sourceNote ? (
        <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 18, color: '#94A3B8' }}>
          {sourceNote}
        </div>
      ) : null}
    </div>
  );
};

/** 8. Editorial quote block with animated vertical bar & attribution. */
export const KineticQuoteBlock: React.FC<{
  quote: string;
  author?: string;
  accentColor?: string;
}> = ({ quote, author, accentColor = REINICIA_BRAND_PALETTE.EL_AHORA }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const anim = computeTextAnimation('focus_reveal', frame, fps, { durationFrames: 18 });
  const barH = interpolate(frame, [0, 18], [0, 100], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <div style={{ display: 'flex', alignItems: 'stretch', gap: 28, maxWidth: 1320 }}>
      <div style={{ width: 7, borderRadius: 6, background: `linear-gradient(180deg, ${accentColor} ${barH}%, transparent ${barH}%)` }} />
      <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        <div
          style={{
            fontFamily: resolveFontFamily('playfair'),
            fontStyle: 'italic',
            fontSize: 54,
            lineHeight: 1.24,
            color: '#F8FAFC',
            ...anim.style,
          }}
        >
          “{quote}”
        </div>
        {author ? (
          <div style={{ fontFamily: resolveFontFamily('space_grotesk'), fontSize: 24, fontWeight: 700, letterSpacing: '0.12em', color: accentColor, textTransform: 'uppercase' }}>
            — {author}
          </div>
        ) : null}
      </div>
    </div>
  );
};

/** 9. Fullscreen bold single-word impact statement. */
export const FullscreenImpactWord: React.FC<{
  word: string;
  eyebrow?: string;
  accentColor?: string;
}> = ({ word, eyebrow, accentColor = REINICIA_BRAND_PALETTE.EL_AHORA }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const anim = computeTextAnimation('punch', frame, fps, { intensity: 1.1 });

  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '0 80px 100px',
        textAlign: 'center',
      }}
    >
      {eyebrow ? (
        <div
          style={{
            fontFamily: resolveFontFamily('jetbrains_mono'),
            fontSize: 22,
            fontWeight: 700,
            letterSpacing: '0.2em',
            color: accentColor,
            textTransform: 'uppercase',
            marginBottom: 32,
          }}
        >
          {eyebrow}
        </div>
      ) : null}
      <div
        style={{
          fontFamily: resolveFontFamily('anton'),
          fontSize: word.length > 12 ? 132 : 186,
          lineHeight: 1.12,
          letterSpacing: '0.03em',
          color: '#FFFFFF',
          textShadow: `0 22px 60px rgba(0,0,0,0.85), 0 0 54px ${accentColor}44`,
          ...anim.style,
        }}
      >
        {word.toUpperCase()}
      </div>
    </div>
  );
};
