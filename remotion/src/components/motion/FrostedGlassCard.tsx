import React from 'react';
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  FONT_DISPLAY,
  FONT_UI,
  SceneArtContext,
  type MotionSceneProps,
  asNodes,
  clampStr,
  deriveClausesFromSpoken,
  fitFontSize,
  snappySpring,
  useThemeSpec,
} from './shared';

export const FrostedGlassCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const art = React.useContext(SceneArtContext);

  const bgSrc = typeof props?.imageSrc === 'string' && props.imageSrc ? props.imageSrc : '';
  const spokenClauses = deriveClausesFromSpoken(props, title, 3, 62);
  const headline = clampStr(title ?? props?.title, spokenClauses[0] || '', 44);
  const cards = asNodes(props, spokenClauses.slice(0, 3).map((cl, idx) => ({
    step: idx + 1,
    label: cl,
    sublabel: '',
  }))).slice(0, 3);

  const bgScale = interpolate(frame, [0, Math.max(30, durationInFrames)], [1.0, 1.06], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const bgColor = art.background ?? theme.bg ?? '#070A0F';
  const cardBg = art.isLight ? 'rgba(255, 255, 255, 0.92)' : 'linear-gradient(155deg, rgba(16, 24, 39, 0.92), rgba(10, 15, 25, 0.96))';
  const textMain = art.text ?? '#FFFFFF';
  const textSub = art.muted ?? '#CBD5E1';
  const headFont = fitFontSize(headline || ' ', 64, 1480, 2, 34, art.displayFont ?? theme.displayFont ?? FONT_DISPLAY);

  return (
    <AbsoluteFill style={{ backgroundColor: bgColor, overflow: 'hidden', fontFamily: art.bodyFont ?? FONT_UI }}>
      {bgSrc ? (
        <AbsoluteFill style={{ transform: `scale(${bgScale.toFixed(4)})`, opacity: 0.34 }}>
          <Img
            src={bgSrc.startsWith('http') ? bgSrc : staticFile(bgSrc)}
            style={{ width: '100%', height: '100%', objectFit: 'cover' }}
          />
        </AbsoluteFill>
      ) : (
        <AbsoluteFill
          style={{
            background: `radial-gradient(circle at 50% 38%, ${themeColor}24 0%, ${bgColor} 72%)`,
          }}
        />
      )}

      <AbsoluteFill
        style={{
          padding: '88px 84px 240px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          gap: 28,
        }}
      >
        {headline ? (
          <div
            style={{
              fontFamily: art.displayFont ?? theme.displayFont ?? FONT_DISPLAY,
              fontSize: headFont,
              fontWeight: 800,
              color: textMain,
              letterSpacing: '0.02em',
              textAlign: 'center',
              lineHeight: 1.08,
              maxWidth: 1480,
              textShadow: art.isLight ? 'none' : '0 8px 30px rgba(0,0,0,0.65)',
            }}
          >
            {headline}
          </div>
        ) : null}

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: `repeat(${Math.max(1, cards.length)}, minmax(0, 1fr))`,
            gap: 24,
            width: '100%',
            maxWidth: 1380,
          }}
        >
          {cards.map((c, idx) => {
            const p = snappySpring(frame, fps, 6 + idx * 6);
            const floatY = art.static ? 0 : Math.sin((frame + idx * 14) / 30) * 3.5;
            return (
              <div
                key={idx}
                style={{
                  borderRadius: art.cardRadius ?? 24,
                  padding: '28px 26px',
                  background: cardBg,
                  border: `1.5px solid ${themeColor}66`,
                  boxShadow: art.isLight ? '0 18px 42px rgba(15,23,42,0.12)' : '0 22px 54px rgba(0,0,0,0.52)',
                  opacity: p,
                  transform: `translateY(${((1 - p) * 34 + floatY).toFixed(1)}px)`,
                }}
              >
                <div
                  style={{
                    width: 46,
                    height: 46,
                    borderRadius: 12,
                    background: `${themeColor}22`,
                    border: `1.5px solid ${themeColor}`,
                    display: 'grid',
                    placeItems: 'center',
                    marginBottom: 16,
                  }}
                >
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                    <path
                      d="M12 3L20 7.5V16.5L12 21L4 16.5V7.5L12 3Z"
                      stroke={themeColor}
                      strokeWidth="2.2"
                    />
                  </svg>
                </div>
                <div style={{ fontSize: 26, fontWeight: 800, color: textMain, lineHeight: 1.2 }}>{c.label}</div>
                {c.sublabel ? (
                  <div style={{ fontSize: 20, fontWeight: 600, color: textSub, marginTop: 10, lineHeight: 1.4 }}>
                    {c.sublabel}
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
