import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  FONT_DISPLAY,
  FONT_UI,
  SceneArtContext,
  type MotionSceneProps,
  clampStr,
  deriveClausesFromSpoken,
  fitFontSize,
  snappySpring,
  useThemeSpec,
} from './shared';

export const SplitShadowMetaphor: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const art = React.useContext(SceneArtContext);

  const clauses = deriveClausesFromSpoken(props, title, 3, 60);
  const leftTag = clampStr(props?.leftTag, 'TENSIÓN', 18);
  const rightTag = clampStr(props?.rightTag, 'CLARIDAD', 18);
  const leftTitle = clampStr(props?.leftTitle, clauses[0] || 'IMPULSO INICIAL', 32);
  const leftSub = clampStr(props?.leftSub, clauses[1] || '', 68);
  const rightTitle = clampStr(props?.rightTitle, clauses[1] || 'DIRECCIÓN REAL', 32);
  const rightSub = clampStr(props?.rightSub, clauses[2] || '', 68);
  const finale = clampStr(props?.finale ?? title, clauses[clauses.length - 1] || '', 46);

  const pL = snappySpring(frame, fps, 4);
  const pR = snappySpring(frame, fps, 14);
  const endStart = Math.max(45, Math.round(durationInFrames * 0.72));
  const bgFade = finale
    ? interpolate(frame, [endStart, endStart + 12], [1, 0.08], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 1;
  const bgScale = finale
    ? interpolate(frame, [endStart, endStart + 12], [1, 0.96], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 1;
  const endOpacity = finale ? snappySpring(frame, fps, endStart + 4) : 0;

  const baseBg = art.background ?? theme.bg ?? '#070A0F';
  const textMain = art.text ?? '#FFFFFF';
  const textSub = art.muted ?? '#CBD5E1';
  const dispFont = art.displayFont ?? theme.displayFont ?? FONT_DISPLAY;
  const accentRight = themeColor || '#00F5D4';
  const leftSize = fitFontSize(leftTitle, 52, 760, 2, 30, dispFont);
  const rightSize = fitFontSize(rightTitle, 52, 760, 2, 30, dispFont);

  return (
    <AbsoluteFill style={{ backgroundColor: baseBg, fontFamily: art.bodyFont ?? FONT_UI, overflow: 'hidden' }}>
      {/* Horizontal 960px | 960px Split Screen */}
      <AbsoluteFill
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          opacity: bgFade,
          transform: `scale(${bgScale.toFixed(4)})`,
        }}
      >
        {/* Left: Contrast Shadow / Tension */}
        <div
          style={{
            background: `radial-gradient(circle at 50% 45%, #9D4EDD2A 0%, ${baseBg} 75%)`,
            borderRight: `2px solid ${art.border ?? 'rgba(255,255,255,0.12)'}`,
            padding: '92px 64px 240px',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'center',
            textAlign: 'center',
            opacity: pL,
            transform: `translateX(${((1 - pL) * -36).toFixed(1)}px)`,
            minWidth: 0,
          }}
        >
          <span style={{ fontSize: 18, fontWeight: 800, color: '#9D4EDD', letterSpacing: '0.14em' }}>
            {leftTag}
          </span>
          <div style={{ fontFamily: dispFont, fontSize: leftSize, fontWeight: 800, color: textMain, marginTop: 14, lineHeight: 1.08, wordBreak: 'break-word' }}>
            {leftTitle}
          </div>
          {leftSub ? (
            <div style={{ fontSize: 22, fontWeight: 600, color: textSub, marginTop: 18, maxWidth: 480, lineHeight: 1.38, wordBreak: 'break-word' }}>
              {leftSub}
            </div>
          ) : null}
        </div>

        {/* Right: Resolution / Clarity */}
        <div
          style={{
            background: `radial-gradient(circle at 50% 45%, ${accentRight}2A 0%, ${baseBg} 75%)`,
            padding: '92px 64px 240px',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'center',
            textAlign: 'center',
            opacity: pR,
            transform: `translateX(${((1 - pR) * 36).toFixed(1)}px)`,
            minWidth: 0,
          }}
        >
          <span style={{ fontSize: 18, fontWeight: 800, color: accentRight, letterSpacing: '0.14em' }}>
            {rightTag}
          </span>
          <div style={{ fontFamily: dispFont, fontSize: rightSize, fontWeight: 800, color: textMain, marginTop: 14, lineHeight: 1.08, wordBreak: 'break-word' }}>
            {rightTitle}
          </div>
          {rightSub ? (
            <div style={{ fontSize: 22, fontWeight: 600, color: textSub, marginTop: 18, maxWidth: 480, lineHeight: 1.38, wordBreak: 'break-word' }}>
              {rightSub}
            </div>
          ) : null}
        </div>
      </AbsoluteFill>

      {/* Finale punch overlay */}
      {finale && endOpacity > 0.02 ? (
        <AbsoluteFill
          style={{
            display: 'grid',
            placeItems: 'center',
            paddingBottom: 160,
            opacity: endOpacity,
          }}
        >
          <div
            style={{
              padding: '28px 46px',
              borderRadius: art.cardRadius ?? 22,
              background: art.isLight ? 'rgba(255, 255, 255, 0.96)' : 'rgba(9, 13, 22, 0.96)',
              border: `2px solid ${accentRight}`,
              boxShadow: `0 24px 60px rgba(0,0,0,0.45)`,
              fontFamily: dispFont,
              fontSize: fitFontSize(finale, 58, 1280, 2, 32, dispFont),
              fontWeight: 800,
              color: textMain,
              textAlign: 'center',
              maxWidth: 1360,
            }}
          >
            {finale}
          </div>
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  );
};
