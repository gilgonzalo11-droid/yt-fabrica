import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  FONT_MONO,
  FONT_UI,
  type MotionSceneProps,
  asNodes,
  clampStr,
  explicitStr,
  fitFontSize,
  snappySpring,
} from './shared';

/**
 * Editorial Highlight Note Card (REINICIA Dark Theme — Zero Luminance Flash):
 * Preserves the tactile editorial note & animated highlighter sweep inside the
 * cohesive REINICIA dark visual system (#070A0F canvas + warm slate-paper card),
 * eliminating the harsh white/cream full-screen luminance jump.
 */
export const PaperHighlightCard: React.FC<MotionSceneProps> = ({
  themeColor,
  chapterLabel,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const tone = String(props?.tone ?? 'neutral').toLowerCase();
  const isAlert = tone === 'alert';
  const headline = explicitStr(title ?? props?.title, strictNoDemo ? '' : 'SÍNTESIS', strictNoDemo);
  const nodes = asNodes(props, []).slice(0, 3);

  const mainNode = nodes[0];
  const restNodes = nodes.slice(1);
  const explicitQuote = explicitStr(props?.quote, '', strictNoDemo);
  const quoteText = explicitQuote || (mainNode?.sublabel
    ? `${mainNode.label}: ${mainNode.sublabel}`
    : mainNode?.label || headline);
  const tagText = explicitStr(chapterLabel ?? props?.eyebrow, '', strictNoDemo);

  const headP = snappySpring(frame, fps, 4);
  const highlightWidth = interpolate(frame, [10, 34], [0, 100], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const strokeDraw = interpolate(frame, [20, 48], [640, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const breatheScale = 1 + interpolate(frame, [0, Math.max(30, durationInFrames)], [0, 0.02], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const swayY = Math.sin(frame / 42) * 2.5;

  const accent = isAlert ? '#FF4D6D' : themeColor || '#00F5D4';
  const markerBg = isAlert
    ? 'rgba(255, 77, 109, 0.28)'
    : accent === '#FFD60A' || accent === '#FFD400'
      ? 'rgba(255, 212, 0, 0.26)'
      : accent === '#9D4EDD'
        ? 'rgba(157, 78, 221, 0.30)'
        : 'rgba(0, 245, 212, 0.24)';
  const quoteFont = fitFontSize(quoteText, 56, 1280, 3, 34);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          position: 'relative',
          zIndex: 2,
          height: '100%',
          padding: '92px 110px 268px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          gap: 28,
          fontFamily: FONT_UI,
          transform: `translateY(${swayY.toFixed(1)}px) scale(${breatheScale.toFixed(4)})`,
        }}
      >
        {/* Top editorial tag (only when explicitly supplied) */}
        {tagText ? (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 12,
              opacity: headP,
              transform: `translateY(${(1 - headP) * 14}px)`,
            }}
          >
            <span
              style={{
                padding: '8px 22px',
                borderRadius: 999,
                backgroundColor: `${accent}1F`,
                border: `1.5px solid ${accent}88`,
                color: accent,
                fontFamily: FONT_MONO,
                fontSize: 18,
                fontWeight: 800,
                letterSpacing: '0.14em',
                textTransform: 'uppercase',
              }}
            >
              {tagText}
            </span>
          </div>
        ) : null}

        {/* Main highlighted editorial note card (only rendered when real text exists) */}
        {quoteText ? (
          <div
            style={{
              position: 'relative',
              maxWidth: 1380,
              width: '100%',
              padding: '44px 56px',
              borderRadius: 24,
              background: 'linear-gradient(155deg, rgba(20, 27, 40, 0.96) 0%, rgba(13, 18, 28, 0.96) 100%)',
              border: `2px solid ${accent}55`,
              boxShadow: `0 24px 64px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(244, 241, 234, 0.14)`,
              opacity: headP,
              transform: `scale(${0.95 + 0.05 * headP})`,
            }}
          >
          {headline ? (
            <div
              style={{
                fontFamily: FONT_DISPLAY,
                fontSize: 42,
                letterSpacing: '0.03em',
                color: accent,
                textTransform: 'uppercase',
                marginBottom: 14,
              }}
            >
              {headline}
            </div>
          ) : null}

          <div
            style={{
              position: 'relative',
              display: 'inline-block',
              fontFamily: 'Georgia, "Times New Roman", serif',
              fontSize: quoteFont,
              fontWeight: 700,
              lineHeight: 1.24,
              color: '#F4F1EA',
            }}
          >
            <span style={{ position: 'relative', zIndex: 2 }}>{quoteText}</span>
            {/* Animated highlighter marker sweep behind key line */}
            <div
              style={{
                position: 'absolute',
                left: -8,
                bottom: 4,
                height: '44%',
                width: `${highlightWidth}%`,
                backgroundColor: markerBg,
                borderRadius: 8,
                zIndex: 1,
                transform: 'rotate(-0.6deg)',
              }}
            />
          </div>

          {/* Hand-drawn animated SVG underline / emphasis stroke */}
          <svg
            width="440"
            height="28"
            viewBox="0 0 440 28"
            style={{ display: 'block', marginTop: 14 }}
          >
            <path
              d="M 6 18 Q 110 4, 220 15 T 432 10"
              fill="none"
              stroke={accent}
              strokeWidth="5"
              strokeLinecap="round"
              strokeDasharray="640"
              strokeDashoffset={strokeDraw}
            />
          </svg>

          {restNodes.length > 0 ? (
            <div
              style={{
                marginTop: 26,
                paddingTop: 22,
                borderTop: '1.5px dashed rgba(244, 241, 234, 0.22)',
                display: 'grid',
                gridTemplateColumns: `repeat(${restNodes.length}, minmax(0, 1fr))`,
                gap: 24,
              }}
            >
              {restNodes.map((n, idx) => {
                const p = snappySpring(frame, fps, 16 + idx * 8);
                return (
                  <div key={idx} style={{ opacity: p, transform: `translateY(${(1 - p) * 16}px)` }}>
                    <div style={{ fontSize: 24, fontWeight: 800, color: '#F4F1EA' }}>
                      → {n.label}
                    </div>
                    {n.sublabel ? (
                      <div style={{ fontSize: 20, fontWeight: 600, color: '#CBD5E1', marginTop: 6, lineHeight: 1.38 }}>
                        {n.sublabel}
                      </div>
                    ) : null}
                  </div>
                );
              })}
            </div>
          ) : null}
        </div>
        ) : null}
      </div>
    </DarkGridCanvas>
  );
};
