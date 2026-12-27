import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  type MotionSceneProps,
  clampStr,
  snappySpring,
} from './shared';

export const MythStrikethrough: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const mythTag = clampStr(props?.mythTag, 'CREENCIA QUE TE FRENA', 28);
  const truthTag = clampStr(props?.truthTag, 'LO QUE MUESTRA LA EVIDENCIA', 32);
  const myth = clampStr(props?.myth ?? title ?? props?.title, 'PRIMERO SENTÍ GANAS', 32);
  const truth = clampStr(props?.truth, 'PRIMERO ACTUÁ, DESPUÉS LLEGA EL IMPULSO', 50);

  const strikeP = snappySpring(frame, fps, 14);
  const truthP = snappySpring(frame, fps, 30);
  const lineWidth = `${Math.round(interpolate(strikeP, [0, 1], [0, 104]))}%`;

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48} background="#070A0F">
      <div
        style={{
          height: '100%',
          padding: '88px 84px 208px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          gap: 38,
          textAlign: 'center',
        }}
      >
        <div style={{ fontSize: 18, fontWeight: 800, color: '#9D4EDD', letterSpacing: '0.16em' }}>
          {mythTag}
        </div>

        <div style={{ position: 'relative', display: 'inline-block', padding: '0 16px' }}>
          <span
            style={{
              fontFamily: FONT_DISPLAY,
              fontSize: 82,
              color: strikeP > 0.5 ? '#64748B' : '#FFFFFF',
              letterSpacing: '0.02em',
            }}
          >
            {myth}
          </span>
          <div
            style={{
              position: 'absolute',
              left: '-2%',
              top: '50%',
              height: 12,
              width: lineWidth,
              backgroundColor: '#FFD60A',
              borderRadius: 6,
              transform: 'translateY(-50%) rotate(-1.5deg)',
              boxShadow: '0 0 24px #FFD60AAA',
            }}
          />
        </div>

        <div
          style={{
            borderRadius: 24,
            padding: '26px 38px',
            background: `${themeColor}1A`,
            border: `2px solid ${themeColor}`,
            opacity: truthP,
            transform: `translateY(${(1 - truthP) * 28}px) scale(${0.92 + 0.08 * truthP})`,
            maxWidth: 960,
          }}
        >
          <div style={{ fontSize: 16, fontWeight: 800, color: themeColor, letterSpacing: '0.12em', marginBottom: 6 }}>
            {truthTag}
          </div>
          <div style={{ fontFamily: FONT_DISPLAY, fontSize: 54, color: '#FFFFFF', lineHeight: 1.08 }}>
            {truth}
          </div>
        </div>
      </div>
    </DarkGridCanvas>
  );
};
