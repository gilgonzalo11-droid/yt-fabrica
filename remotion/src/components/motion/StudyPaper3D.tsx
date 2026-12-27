import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  BOTTOM_SAFE,
  DarkGridCanvas,
  FONT_MONO,
  FONT_SERIF,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  fitFontSize,
  safeText,
  snappySpring,
  useThemeSpec,
} from './shared';
import { RoughHandUnderline } from './RoughOverlay';
import { VoiceReactiveWave } from '../VoiceReactiveWave';

/**
 * Lightweight CSS 3D Research / Editorial Paper Card:
 * Perspective-tilted editorial paper sheet that gently zooms into the real cited insight
 * while a translucent marker highlights it alongside a hand-drawn underline.
 */
export const StudyPaper3D: React.FC<MotionSceneProps> = ({
  themeColor,
  chapterLabel,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();

  const clauses = deriveClausesFromSpoken(props, title, 3, 120);
  const headline = safeText(title ?? props?.title ?? clauses[0], 42, 'NOTA EDITORIAL');
  const nodes = asNodes(props, []).slice(0, 3);

  const mainExcerpt = safeText(
    props?.excerpt ??
      (nodes[0]?.sublabel && nodes[0].sublabel !== nodes[0].label
        ? `${nodes[0].label}. ${nodes[0].sublabel}`
        : nodes[0]?.label) ??
      clauses[0] ??
      headline,
    136,
    headline
  );
  const secondNote = safeText(
    props?.footnote ??
      nodes[1]?.sublabel ??
      nodes[1]?.label ??
      (clauses.length > 1 ? clauses[1] : ''),
    116
  );
  const segStartSec = Number(props?.segmentStartSec ?? 0);
  const absFrame = Math.round(segStartSec * fps) + frame;

  const entryP = snappySpring(frame, fps, 4);
  const zoomScale = interpolate(frame, [0, Math.max(45, durationInFrames)], [0.97, 1.06], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const rotY = interpolate(frame, [0, Math.max(45, durationInFrames)], [-8.5, -4.0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const markerW = interpolate(frame, [14, 46], [0, 100], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const roughProg = interpolate(frame, [26, 56], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const excerptFont = fitFontSize(mainExcerpt, 42, 980, 3, 26);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: `84px 96px ${BOTTOM_SAFE}px`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          perspective: 1200,
          boxSizing: 'border-box',
        }}
      >
        <div
          style={{
            width: 1320,
            backgroundColor: '#F7F3EA',
            color: '#18181B',
            borderRadius: 16,
            padding: '50px 72px 54px',
            boxShadow:
              '0 38px 84px rgba(0, 0, 0, 0.68), -14px 18px 0 rgba(232, 224, 206, 0.28), 0 0 0 1px rgba(255,255,255,0.2)',
            transform: `rotateY(${rotY.toFixed(2)}deg) rotateX(2deg) scale(${(zoomScale * (0.92 + 0.08 * entryP)).toFixed(4)})`,
            opacity: entryP,
            position: 'relative',
            backgroundImage:
              'repeating-linear-gradient(to bottom, transparent 0px, transparent 43px, rgba(24, 24, 27, 0.06) 44px)',
          }}
        >
          <div
            style={{
              position: 'absolute',
              left: 48,
              top: 0,
              bottom: 0,
              width: 2,
              backgroundColor: 'rgba(220, 38, 38, 0.22)',
            }}
          />

          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              borderBottom: '1.5px solid rgba(24, 24, 27, 0.14)',
              paddingBottom: 16,
              marginBottom: 26,
            }}
          >
            <div>
              <div
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 16,
                  fontWeight: 700,
                  letterSpacing: '0.14em',
                  color: '#64748B',
                  textTransform: 'uppercase',
                }}
              >
                ARCHIVO · {safeText(chapterLabel, 28, 'REFERENCIA CLAVE')}
              </div>
              <div
                style={{
                  fontFamily: theme.displayFont,
                  fontSize: 34,
                  fontWeight: 700,
                  color: '#0F172A',
                  marginTop: 4,
                }}
              >
                {headline}
              </div>
            </div>
            <VoiceReactiveWave color="#0F766E" bars={14} height={32} absoluteFrame={absFrame} label="CITA" />
          </div>

          <div style={{ position: 'relative', padding: '14px 18px', marginBottom: 22 }}>
            <div
              style={{
                position: 'absolute',
                left: 0,
                top: 8,
                bottom: 8,
                width: `${markerW.toFixed(1)}%`,
                background: 'linear-gradient(90deg, rgba(253, 224, 71, 0.56), rgba(45, 212, 191, 0.36))',
                borderRadius: 8,
                zIndex: 0,
              }}
            />
            <div
              style={{
                position: 'relative',
                zIndex: 1,
                fontFamily: FONT_SERIF,
                fontStyle: 'italic',
                fontSize: excerptFont,
                fontWeight: 600,
                lineHeight: 1.32,
                color: '#111827',
              }}
            >
              “{mainExcerpt}”
            </div>
          </div>

          <svg width="780" height="22" viewBox="0 0 780 22" style={{ display: 'block', marginBottom: 18 }}>
            <RoughHandUnderline x1={8} y={11} x2={760} color="#D97706" strokeWidth={4.5} progress={roughProg} seed={47} />
          </svg>

          {secondNote && secondNote !== mainExcerpt ? (
            <div
              style={{
                fontFamily: theme.bodyFont,
                fontSize: 23,
                lineHeight: 1.44,
                color: '#334155',
                paddingLeft: 16,
                borderLeft: '3px solid #0F766E',
              }}
            >
              {secondNote}
            </div>
          ) : null}
        </div>
      </div>
    </DarkGridCanvas>
  );
};
