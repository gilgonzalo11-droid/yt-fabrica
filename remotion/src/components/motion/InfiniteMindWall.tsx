import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  SceneArtContext,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  safeText,
  smoothCamera,
} from './shared';

const NODE_COORDS = [
  { x: 520, y: 540 },
  { x: 1460, y: 420 },
  { x: 2420, y: 760 },
  { x: 3320, y: 480 },
];

export const InfiniteMindWall: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const art = React.useContext(SceneArtContext);

  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const mutedInk = art.muted ?? (isLight ? '#526071' : '#94A3B8');
  const cardBg = art.surface ?? (isLight ? '#FFFFFF' : '#0D131D');
  const cardRadius = art.cardRadius ?? 24;
  const displayFont = art.displayFont ?? FONT_DISPLAY;

  const spokenClauses = deriveClausesFromSpoken(props, title, 4, 72);
  const header = safeText(title ?? props?.title ?? spokenClauses[0], 34, 'MAPA CONCEPTUAL');
  const rawNodes = asNodes(props, []);

  const derivedNodes =
    rawNodes.length >= 2
      ? rawNodes.slice(0, 4)
      : spokenClauses.slice(0, 4).map((cl, idx) => ({
          step: idx + 1,
          label: safeText(cl, 34),
          sublabel: cl.length > 34 ? safeText(cl, 76) : '',
        }));

  const nodes =
    derivedNodes.length >= 2
      ? derivedNodes
      : [
          { step: 1, label: safeText(header, 32, 'Idea central'), sublabel: '' },
          { step: 2, label: safeText(spokenClauses[1] ?? spokenClauses[0], 32, 'Desarrollo'), sublabel: '' },
        ];

  const overviewStart = Math.round(durationInFrames * 0.72);
  const overviewP = smoothCamera(frame, fps, overviewStart);
  const segFrames = Math.max(15, Math.floor(overviewStart / Math.max(1, nodes.length - 1)));
  const segIdx = Math.min(Math.max(0, nodes.length - 2), Math.floor(frame / segFrames));
  const camP = smoothCamera(frame, fps, segIdx * segFrames);

  const curPt = NODE_COORDS[segIdx];
  const nxtPt = NODE_COORDS[Math.min(nodes.length - 1, segIdx + 1)];
  const focusX = interpolate(camP, [0, 1], [curPt.x, nxtPt.x]);
  const focusY = interpolate(camP, [0, 1], [curPt.y, nxtPt.y]);

  const zoomedScale = Math.min(width / 1920, height / 1080) * 1.1;
  const fullScale = Math.min(width / 4000, (height - 260) / 1400) * 0.94;
  const camScale = interpolate(overviewP, [0, 1], [zoomedScale, fullScale]);
  const camCenterX = interpolate(overviewP, [0, 1], [focusX, 1950]);
  const camCenterY = interpolate(overviewP, [0, 1], [focusY, 580]);

  const tx = width / 2 - camCenterX * camScale;
  const ty = (height - 220) / 2 + 40 - camCenterY * camScale;

  const dashDraw = interpolate(
    frame,
    [0, Math.max(30, overviewStart)],
    [3200, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          position: 'absolute',
          top: 84,
          left: 64,
          zIndex: 10,
          padding: '10px 22px',
          borderRadius: 999,
          background: isLight ? '#FFFFFF' : 'rgba(13,19,29,0.92)',
          border: `1.5px solid ${themeColor}77`,
          fontFamily: displayFont,
          fontSize: 30,
          fontWeight: 800,
          color: ink,
          boxShadow: isLight ? '0 8px 20px rgba(15,23,42,0.10)' : '0 8px 24px rgba(0,0,0,0.55)',
        }}
      >
        {header}
      </div>

      <div
        style={{
          position: 'absolute',
          width: 4000,
          height: 2500,
          transformOrigin: '0 0',
          transform: `translate(${tx}px, ${ty}px) scale(${camScale})`,
        }}
      >
        <svg width="4000" height="2500" style={{ position: 'absolute', top: 0, left: 0 }}>
          <path
            d="M 520 540 C 980 280, 1020 460, 1460 420 C 1920 380, 1980 780, 2420 760 C 2860 740, 2940 520, 3320 480"
            fill="none"
            stroke={themeColor}
            strokeWidth="8"
            strokeDasharray="24 18"
            strokeDashoffset={dashDraw}
            strokeLinecap="round"
          />
        </svg>

        {nodes.map((node, i) => {
          const pt = NODE_COORDS[i];
          return (
            <div
              key={i}
              style={{
                position: 'absolute',
                left: pt.x - 210,
                top: pt.y - 120,
                width: 420,
                borderRadius: cardRadius,
                padding: '28px 30px',
                background: cardBg,
                border: `2.5px solid ${themeColor}`,
                boxShadow: isLight
                  ? '0 20px 44px rgba(15,23,42,0.14)'
                  : `0 24px 60px rgba(0,0,0,0.72), 0 0 32px ${themeColor}33`,
              }}
            >
              <div style={{ fontFamily: FONT_DISPLAY, fontSize: 34, color: themeColor }}>
                NODO 0{node.step ?? i + 1}
              </div>
              <div style={{ fontSize: 30, fontWeight: 800, color: ink, marginTop: 6, lineHeight: 1.2 }}>
                {safeText(node.label, 38, `Punto ${i + 1}`)}
              </div>
              {node.sublabel && node.sublabel !== node.label ? (
                <div style={{ fontSize: 20, fontWeight: 600, color: mutedInk, marginTop: 8, lineHeight: 1.35 }}>
                  {safeText(node.sublabel, 80)}
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
    </DarkGridCanvas>
  );
};
