import React from 'react';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  SafeAreaFrame,
  SceneArtContext,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  fitFontSize,
  safeText,
  useThemeSpec,
} from './shared';

/**
 * Onion-Layer Camera Tunnel Zoom:
 * Camera physically flies THROUGH nested concentric layers from outer surface down to the root cause.
 */
export const OnionLayersZoomCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const art = React.useContext(SceneArtContext);

  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const displayFont = art.displayFont ?? theme.displayFont;

  const spokenClauses = deriveClausesFromSpoken(props, title, 4, 68);
  const headline = safeText(title ?? props?.title ?? spokenClauses[0], 38, 'CAPA POR CAPA');
  const rawNodes = asNodes(props, []);

  const layerDefaults = [
    { tag: 'CAPA 01 · SUPERFICIE', fallback: 'LO VISIBLE', color: '#64748B', baseScale: 1.0 },
    { tag: 'CAPA 02 · PATRÓN', fallback: 'LA DINÁMICA', color: '#FFD400', baseScale: 0.62 },
    { tag: 'CAPA 03 · ORIGEN', fallback: 'EL MECANISMO', color: '#9D4EDD', baseScale: 0.36 },
    { tag: 'CAPA 04 · NÚCLEO', fallback: 'LA RAÍZ REAL', color: '#00F5D4', baseScale: 0.19 },
  ];

  const layers = layerDefaults.map((def, idx) => {
    const n = rawNodes[idx];
    const cl = spokenClauses[idx];
    const label = safeText(n?.label ?? cl, 26, def.fallback);
    const sub = safeText(n?.sublabel ?? (cl && cl !== label ? cl : ''), 68);
    return {
      ...def,
      label,
      sub,
    };
  });

  const zoomEnd = Math.max(54, Math.round(durationInFrames * 0.78));
  const camZoom = interpolate(frame, [6, zoomEnd], [1.0, 5.15], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, letterSpacing: '0.18em', color: isLight ? ink : themeColor }}>
          CAUSA RAÍZ · {headline}
        </div>

        <div style={{ position: 'relative', width: 1460, height: 600, overflow: 'hidden', borderRadius: 28, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          {layers.map((ly, idx) => {
            const effScale = ly.baseScale * camZoom;
            const op =
              effScale > 1.35
                ? interpolate(effScale, [1.35, 2.25], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
                : interpolate(effScale, [0.16, 0.55], [0.45, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
            const isActive = effScale >= 0.68 && effScale <= 1.42;
            const lblFont = fitFontSize(ly.label, idx === 3 ? 66 : 48, 860, 1, 30);

            return (
              <div
                key={idx}
                style={{
                  position: 'absolute',
                  width: 980,
                  height: 450,
                  borderRadius: 34,
                  border: `${isActive ? 4 : 2.5}px solid ${ly.color}`,
                  background: isLight
                    ? 'rgba(255, 255, 255, 0.94)'
                    : 'radial-gradient(circle at center, rgba(11,15,25,0.78), rgba(7,10,15,0.94))',
                  boxShadow: isActive ? `0 0 56px ${ly.color}3D, inset 0 0 30px ${ly.color}1F` : 'none',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: idx === 3 ? 'center' : 'flex-start',
                  alignItems: 'center',
                  paddingTop: idx === 3 ? 0 : 24,
                  paddingLeft: 32,
                  paddingRight: 32,
                  textAlign: 'center',
                  transform: `scale(${effScale.toFixed(4)})`,
                  opacity: op,
                  pointerEvents: 'none',
                  boxSizing: 'border-box',
                }}
              >
                <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, letterSpacing: '0.16em', color: ly.color }}>
                  {ly.tag}
                </div>
                <div style={{ fontFamily: displayFont, fontSize: lblFont, fontWeight: 800, color: ink, lineHeight: 1.06, marginTop: 6 }}>
                  {ly.label}
                </div>
                {idx === 3 && ly.sub && ly.sub !== ly.label ? (
                  <div style={{ fontSize: 22, color: isLight ? '#526071' : '#E2E8F0', maxWidth: 660, marginTop: 12, lineHeight: 1.35 }}>
                    {ly.sub}
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
