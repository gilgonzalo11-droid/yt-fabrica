import React from 'react';
import { AbsoluteFill, Composition, Img, staticFile } from 'remotion';
import {
  DARK_BG,
  FONT_BEBAS,
  FONT_DISPLAY,
  FONT_MONO,
  FONT_SERIF,
  clampStr,
  fitFontSize,
} from './components/motion/shared';
import { RoughHandArrow, RoughHandUnderline } from './components/motion/RoughOverlay';
import type { ThemeColor } from './types/master';

export interface ReiniciaThumbnailProps {
  headline: string;
  subtag?: string;
  imageSrc?: string;
  accent?: ThemeColor;
  variant?: 0 | 1 | 2;
}

const resolveSrc = (src?: string): string => {
  if (!src) return '';
  if (/^https?:\/\//i.test(src) || src.startsWith('data:')) return src;
  return staticFile(src);
};

/**
 * 1-Frame Native YouTube Thumbnail Generator (1280x720) for `remotion still`:
 * Reuses Reinicia's exact fonts, El Trío colors, and roughjs marker strokes
 * to output 3 distinct high-CTR thumbnail styles automatically:
 *   variant 0: Contraste Trío (giant punchy left title + glowing 3D character right + rough arrow)
 *   variant 1: Expediente Shock (classified dark red/yellow alert banner + bold stamp typography)
 *   variant 2: Editorial Minimal (clean cream/charcoal serif + high-contrast badge)
 */
export const ReiniciaThumbnail: React.FC<ReiniciaThumbnailProps> = ({
  headline = 'ROMPÉ EL BUCLE HOY',
  subtag = 'MÉTODO REINICIA',
  imageSrc = '',
  accent = '#00F5D4',
  variant = 0,
}) => {
  const titleText = clampStr(headline, 'ROMPÉ EL BUCLE HOY', 34).toUpperCase();
  const tagText = clampStr(subtag, 'REINICIA', 22).toUpperCase();

  // VARIANT 2: EDITORIAL HIGH-CONTRAST PAPER / MINIMAL
  if (variant === 2) {
    const sz = fitFontSize(titleText, 92, 620, 3, 52);
    return (
      <AbsoluteFill style={{ backgroundColor: '#F4F1EA', overflow: 'hidden', display: 'grid', gridTemplateColumns: '0.56fr 0.44fr' }}>
        <div style={{ padding: '64px 56px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 20 }}>
          <span
            style={{
              alignSelf: 'flex-start',
              padding: '8px 18px',
              borderRadius: 8,
              backgroundColor: '#141413',
              color: '#FFD60A',
              fontFamily: FONT_MONO,
              fontSize: 18,
              fontWeight: 800,
              letterSpacing: '0.16em',
            }}
          >
            {tagText}
          </span>
          <div style={{ fontFamily: FONT_SERIF, fontWeight: 800, fontSize: sz, lineHeight: 1.0, color: '#111827' }}>
            {titleText}
          </div>
          <svg width="460" height="24" viewBox="0 0 460 24">
            <RoughHandUnderline x1={6} y={12} x2={448} color="#DC2626" strokeWidth={7} progress={1} seed={88} />
          </svg>
        </div>
        <div style={{ position: 'relative', overflow: 'hidden', borderLeft: '6px solid #141413' }}>
          {imageSrc ? (
            <Img src={resolveSrc(imageSrc)} style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: 'center 25%' }} />
          ) : (
            <AbsoluteFill style={{ background: `linear-gradient(135deg, ${accent}, #0B0F19)` }} />
          )}
        </div>
      </AbsoluteFill>
    );
  }

  // VARIANT 1: EXPEDIENTE SHOCK (High-contrast alert yellow/red over darkened full-bleed character)
  if (variant === 1) {
    const sz = fitFontSize(titleText, 124, 1100, 2, 72);
    return (
      <AbsoluteFill style={{ backgroundColor: DARK_BG, overflow: 'hidden' }}>
        {imageSrc ? (
          <Img
            src={resolveSrc(imageSrc)}
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              filter: 'contrast(1.18) brightness(0.62) saturate(1.2)',
              transform: 'scale(1.08)',
            }}
          />
        ) : null}
        <AbsoluteFill style={{ background: 'linear-gradient(to top, rgba(7,10,15,0.95) 0%, rgba(7,10,15,0.22) 55%, rgba(7,10,15,0.65) 100%)' }} />
        <div style={{ position: 'absolute', top: 38, left: 48, padding: '10px 24px', borderRadius: 10, backgroundColor: '#FF3B5C', color: '#FFFFFF', fontFamily: FONT_MONO, fontSize: 22, fontWeight: 800, letterSpacing: '0.16em', transform: 'rotate(-2deg)' }}>
          ⚠ {tagText}
        </div>
        <div style={{ position: 'absolute', bottom: 48, left: 52, right: 52, textAlign: 'center' }}>
          <div style={{ fontFamily: FONT_DISPLAY, fontSize: sz, lineHeight: 0.96, color: '#FFD60A', textShadow: '0 10px 36px rgba(0,0,0,0.95), 0 0 28px rgba(0,0,0,0.85)' }}>
            {titleText}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  // VARIANT 0 (DEFAULT): CONTRASTE TRÍO (Bold Left Typography + Right 3D Character + RoughJS Arrow)
  const sz = fitFontSize(titleText, 114, 620, 3, 62);
  return (
    <AbsoluteFill style={{ backgroundColor: '#070A0F', overflow: 'hidden' }}>
      {imageSrc ? (
        <Img
          src={resolveSrc(imageSrc)}
          style={{
            position: 'absolute',
            right: 0,
            top: 0,
            width: '62%',
            height: '100%',
            objectFit: 'cover',
            objectPosition: 'center 22%',
          }}
        />
      ) : null}
      {/* Dramatic left-to-right gradient mask */}
      <AbsoluteFill
        style={{
          background: `linear-gradient(90deg, #070A0F 0%, #070A0F 44%, rgba(7,10,15,0.82) 58%, transparent 86%)`,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: 52,
          top: 64,
          bottom: 64,
          width: 630,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          gap: 18,
        }}
      >
        <span
          style={{
            alignSelf: 'flex-start',
            padding: '8px 20px',
            borderRadius: 999,
            background: `${accent}24`,
            border: `2px solid ${accent}`,
            color: accent,
            fontFamily: FONT_MONO,
            fontSize: 18,
            fontWeight: 800,
            letterSpacing: '0.16em',
          }}
        >
          {tagText}
        </span>
        <div
          style={{
            fontFamily: FONT_BEBAS,
            fontSize: sz,
            lineHeight: 0.95,
            color: '#FFFFFF',
            textShadow: `0 12px 34px rgba(0,0,0,0.92), 0 0 24px ${accent}33`,
          }}
        >
          {titleText}
        </div>
      </div>

      {/* Hand-drawn roughjs arrow pointing cleanly toward the character */}
      <svg width="1280" height="720" viewBox="0 0 1280 720" style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
        <RoughHandArrow x1={590} y1={520} x2={815} y2={415} color="#FFD60A" strokeWidth={7} progress={1} seed={93} />
      </svg>
    </AbsoluteFill>
  );
};

export const ReiniciaThumbnailComposition: React.FC = () => (
  <Composition
    id="ReiniciaThumbnail"
    component={ReiniciaThumbnail as unknown as React.FC<Record<string, unknown>>}
    width={1280}
    height={720}
    fps={30}
    durationInFrames={1}
    defaultProps={{
      headline: 'ROMPÉ EL BUCLE HOY',
      subtag: 'SISTEMA REINICIA',
      imageSrc: '',
      accent: '#00F5D4',
      variant: 0,
    }}
  />
);
