import React from 'react';
import { Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_BEBAS,
  FONT_MONO,
  SafeAreaFrame,
  SceneArtContext,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  fitFontSize,
  safeText,
  usePacingConfig,
  useThemeSpec,
} from './shared';

const resolveSrc = (src?: string): string => {
  if (!src) return '';
  if (/^https?:\/\//i.test(src) || src.startsWith('data:')) return src;
  return staticFile(src);
};

/**
 * Comic Strip Multi-Panel Sequence:
 * Splits the 16:9 screen into dynamic comic panels with bold gutters
 * uncovering one by one to the beat of the narration.
 */
export const ComicPanelsCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const art = React.useContext(SceneArtContext);
  const { springConfig } = usePacingConfig();

  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const displayFont = art.displayFont ?? FONT_BEBAS;
  const cardRadius = art.cardRadius ?? 16;

  const spokenClauses = deriveClausesFromSpoken(props, title, 4, 68);
  const headline = safeText(title ?? props?.title ?? spokenClauses[0], 38, 'SECUENCIA NARRATIVA');
  const rawNodes = asNodes(props, []);

  const derivedItems =
    rawNodes.length >= 2
      ? rawNodes.slice(0, 3)
      : spokenClauses.slice(0, 3).map((cl, idx) => ({
          step: idx + 1,
          label: safeText(cl, 34),
          sublabel: cl.length > 34 ? safeText(cl, 68) : '',
        }));

  const safeItems =
    derivedItems.length > 0
      ? derivedItems
      : [{ step: 1, label: safeText(headline, 34, 'Momento clave'), sublabel: '' }];

  const panelImgs: string[] =
    Array.isArray(props?.panelImages) && (props.panelImages as string[]).length > 0
      ? (props.panelImages as string[])
      : [String(props?.imageSrc || ''), String(props?.imageSrc || ''), String(props?.imageSrc || '')];

  const palette = ['#FFD400', '#9D4EDD', '#00F5D4'];
  const panels = safeItems.map((item, idx) => ({
    img: panelImgs[idx] || panelImgs[0] || '',
    tag: `VIÑETA 0${idx + 1}`,
    color: palette[idx % palette.length],
    label: safeText(item.label, 34, `Escena 0${idx + 1}`),
    sub: safeText(item.sublabel, 64),
  }));

  const beatGap = Math.max(12, Math.round((durationInFrames * 0.44) / Math.max(1, panels.length)));
  const headFont = fitFontSize(headline, 50, 1080, 1, 32);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16 }}>
          <div style={{ fontFamily: displayFont, fontSize: headFont, letterSpacing: '0.03em', color: ink, fontWeight: 800 }}>
            {headline}
          </div>
          <span
            style={{
              fontFamily: FONT_MONO,
              fontSize: 16,
              fontWeight: 800,
              letterSpacing: '0.14em',
              color: isLight ? ink : '#FFD400',
              flexShrink: 0,
            }}
          >
            SECUENCIA · {panels.length} TIEMPOS
          </span>
        </div>

        <div
          style={{
            flex: 1,
            display: 'grid',
            gridTemplateColumns:
              panels.length === 3 ? '1.05fr 0.95fr 1.05fr' : `repeat(${panels.length}, 1fr)`,
            gap: 24,
          }}
        >
          {panels.map((pn, idx) => {
            const delayF = 4 + idx * beatGap;
            const pop = spring({ frame: Math.max(0, frame - delayF), fps, config: springConfig });
            const innerZoom = interpolate(frame, [delayF, Math.max(delayF + 30, durationInFrames)], [1.04, 1.14], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            });
            const tilt = idx === 0 ? -1.1 : idx === 1 ? 0.9 : -0.7;

            return (
              <div
                key={idx}
                style={{
                  position: 'relative',
                  borderRadius: cardRadius,
                  overflow: 'hidden',
                  border: `4px solid ${pn.color}`,
                  boxShadow: isLight
                    ? '0 16px 36px rgba(15, 23, 42, 0.16)'
                    : `10px 12px 0 rgba(0, 0, 0, 0.72), 0 0 24px ${pn.color}28`,
                  backgroundColor: isLight ? '#18202C' : '#0D131D',
                  opacity: pop,
                  transform: `rotate(${tilt}deg) translateY(${((1 - pop) * 44).toFixed(1)}px) scale(${(0.92 + 0.08 * pop).toFixed(3)})`,
                }}
              >
                {pn.img ? (
                  <Img
                    src={resolveSrc(pn.img)}
                    style={{
                      width: '100%',
                      height: '100%',
                      objectFit: 'cover',
                      objectPosition: 'center 22%',
                      transform: `scale(${innerZoom.toFixed(4)})`,
                    }}
                  />
                ) : (
                  <div
                    style={{
                      width: '100%',
                      height: '100%',
                      background: `radial-gradient(circle at 35% 30%, ${pn.color}26, rgba(11,15,25,0.96) 72%)`,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                    }}
                  >
                    <span
                      style={{
                        fontFamily: FONT_BEBAS,
                        fontSize: 168,
                        color: `${pn.color}22`,
                        lineHeight: 1,
                        userSelect: 'none',
                      }}
                    >
                      0{idx + 1}
                    </span>
                  </div>
                )}

                <div
                  style={{
                    position: 'absolute',
                    top: 16,
                    left: 16,
                    padding: '6px 14px',
                    backgroundColor: pn.color,
                    color: '#070A0F',
                    fontFamily: FONT_MONO,
                    fontSize: 16,
                    fontWeight: 900,
                    letterSpacing: '0.12em',
                    borderRadius: 6,
                  }}
                >
                  {pn.tag}
                </div>

                <div
                  style={{
                    position: 'absolute',
                    left: 16,
                    right: 16,
                    bottom: 16,
                    padding: '16px 20px',
                    background: 'rgba(7, 10, 15, 0.94)',
                    border: `2px solid ${pn.color}`,
                    borderRadius: 12,
                  }}
                >
                  <div style={{ fontFamily: theme.bodyFont, fontSize: 24, fontWeight: 800, color: '#FFFFFF', lineHeight: 1.2 }}>
                    {pn.label}
                  </div>
                  {pn.sub && pn.sub !== pn.label ? (
                    <div style={{ fontFamily: theme.bodyFont, fontSize: 18, color: '#CBD5E1', marginTop: 6, lineHeight: 1.34 }}>
                      {pn.sub}
                    </div>
                  ) : null}
                </div>
              </div>
            );
          })}
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
