import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  SceneArtContext,
  fitFontSize,
  FONT_UI,
  type MotionSceneProps,
  asNodes,
  clampStr,
  snappySpring,
} from './shared';

export const BlueprintStepLayout: React.FC<MotionSceneProps> = ({
  themeColor,
  chapterLabel,
  title,
  stepNumber,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const art = React.useContext(SceneArtContext);
  const displayFont = art.displayFont || FONT_DISPLAY;

  const cap = clampStr(chapterLabel ?? props?.chapter, '', 38);
  const headline = clampStr(title ?? props?.title, '', 28);
  const numStr = String(stepNumber ?? props?.stepNumber ?? '');
  const nodes = asNodes(props, []);

  const headWords = headline.split(/\s+/).filter(Boolean);
  const boxWordIdx = Math.max(0, headWords.length - 1);
  const headlineSize = fitFontSize(headline, 96, 1580, 3, 28, displayFont);
  const maxDelay = Math.floor(durationInFrames * 0.35);
  const spinDeg = art.static ? 0 : (frame * 2.4) % 360;
  const ghostIn = snappySpring(frame, fps, 2);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48} background="#080B10">
      {/* Giant ghost number on far right with thin outline */}
      {numStr ? <div data-f13-role="decorative"
        style={{
          position: 'absolute',
          right: 48,
          bottom: 40,
          fontFamily: FONT_DISPLAY,
          fontSize: 460,
          lineHeight: 0.84,
          color: 'transparent',
          WebkitTextStroke: `2px ${themeColor}38`,
          opacity: interpolate(ghostIn, [0, 1], [0, 0.85]),
          transform: `translateY(${interpolate(ghostIn, [0, 1], [40, 0])}px)`,
          pointerEvents: 'none',
          userSelect: 'none',
        }}
      >
        {numStr}
      </div> : null}

      {/* Fixed top bar + content stack */}
      <div
        style={{
          position: 'relative',
          zIndex: 2,
          height: '100%',
          padding: height > width ? `84px 68px ${height * .32}px` : '84px 68px 225px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
        }}
      >
        {/* Top chapter strip */}
        {cap ? <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            borderBottom: '1px solid rgba(255,255,255,0.10)',
            paddingBottom: 16,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <span
              style={{
                width: 12,
                height: 12,
                borderRadius: 6,
                backgroundColor: themeColor,
                boxShadow: `0 0 18px ${themeColor}`,
              }}
            />
            <span
              style={{
                fontFamily: FONT_UI,
                fontSize: 20,
                fontWeight: 800,
                letterSpacing: '0.14em',
                color: themeColor,
                textTransform: 'uppercase',
              }}
            >
              {cap}
            </span>
          </div>

          {/* Geometric rotating asterisk */}
          <svg
            width="46"
            height="46"
            viewBox="0 0 46 46"
            style={{ transform: `rotate(${spinDeg}deg)` }}
          >
            {[0, 60, 120].map((deg) => (
              <rect
                key={deg}
                x="20"
                y="4"
                width="6"
                height="38"
                rx="3"
                fill={themeColor}
                transform={`rotate(${deg} 23 23)`}
              />
            ))}
          </svg>
        </div> : null}

        {/* Condensed Anton 96px title mixing clean white + rotated pill box */}
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            columnGap: '0.3em', fontSize: headlineSize,
            rowGap: '10px',
            marginTop: 18,
          }}
        >
          {headWords.map((word, idx) => {
            const p = snappySpring(frame, fps, Math.min(maxDelay, 4 + idx * 3));
            const isBox = idx === boxWordIdx && headWords.length > 1;
            return (
              <span
                key={`${idx}-${word}`}
                style={{
                  fontFamily: displayFont,
                  fontSize: headlineSize,
                  lineHeight: 0.98,
                  letterSpacing: '0.02em',
                  textTransform: 'uppercase',
                  color: isBox ? '#070A0F' : '#FFFFFF',
                  backgroundColor: isBox ? themeColor : 'transparent',
                  padding: isBox ? '4px 22px' : '0',
                  borderRadius: isBox ? 12 : 0,
                  opacity: p,
                  transform: `translateY(${(1 - p) * 20}px) ${isBox ? 'rotate(-1.8deg)' : ''}`,
                  display: 'inline-block',
                }}
              >
                {word}
              </span>
            );
          })}
        </div>

        {/* Structured nodes */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18, maxWidth: 860 }}>
          {nodes.map((node, i) => {
            const np = snappySpring(frame, fps, Math.min(maxDelay, 14 + i * 7));
            return (
              <div
                key={i}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 20,
                  padding: '18px 24px',
                  borderRadius: 18,
                  background: 'rgba(13, 19, 29, 0.86)',
                  border: `1px solid ${i === 0 ? themeColor + '66' : 'rgba(255,255,255,0.10)'}`,
                  opacity: np,
                  transform: `translateX(${(1 - np) * 32}px)`,
                }}
              >
                <div
                  style={{
                    minWidth: 48,
                    height: 48,
                    borderRadius: 12,
                    background: `${themeColor}22`,
                    border: `2px solid ${themeColor}`,
                    display: 'grid',
                    placeItems: 'center',
                    fontFamily: FONT_DISPLAY,
                    fontSize: 28,
                    color: themeColor,
                  }}
                >
                  {node.step ?? i + 1}
                </div>
                <div>
                  <div style={{ fontSize: 26, fontWeight: 800, color: '#FFFFFF' }}>{node.label}</div>
                  {node.sublabel ? (
                    <div style={{ fontSize: 19, fontWeight: 600, color: '#94A3B8', marginTop: 2 }}>
                      {node.sublabel}
                    </div>
                  ) : null}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </DarkGridCanvas>
  );
};
