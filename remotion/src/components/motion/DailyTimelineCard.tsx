import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  BOTTOM_SAFE,
  DarkGridCanvas,
  FONT_MONO,
  SceneArtContext,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  fitFontSize,
  safeText,
  snappySpring,
  useThemeSpec,
} from './shared';

/**
 * Vertical Progression Timeline Card:
 * Auto-scrolling chronological ruler adapting to either real daily hours (when the narration
 * actually references hours/day cycles) or clean sequential phases for any narrative topic.
 */
export const DailyTimelineCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const art = React.useContext(SceneArtContext);

  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const mutedInk = art.muted ?? (isLight ? '#526071' : '#CBD5E1');
  const cardBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(13, 19, 29, 0.78)');
  const cardBgFocus = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(15, 23, 38, 0.96)');
  const cardRadius = art.cardRadius ?? 20;
  const displayFont = art.displayFont ?? theme.displayFont;

  const tone = String(props?.tone ?? 'neutral').toLowerCase();
  const spokenText = String(props?.spokenText ?? '');
  const spokenClauses = deriveClausesFromSpoken(props, title, 4, 82);
  const headline = safeText(title ?? props?.title ?? spokenClauses[0], 38, 'SECUENCIA EN EL TIEMPO');
  const rawNodes = asNodes(props, []);

  const isDailyTimeContext = /\b(?:mañana|mediod[ií]a|tarde|noche|horas?|d[ií]a|despertar|dormir|0\d:\d\d|1\d:\d\d|2\d:\d\d)\b/i.test(
    `${headline} ${spokenText}`
  );
  const explicitHours = Array.isArray(props?.hours) ? (props.hours as string[]) : null;
  const defaultMarkers = isDailyTimeContext ? ['07:00', '13:00', '19:00', '23:30'] : ['01', '02', '03', '04'];
  const defaultTags = ['INICIO', 'DESARROLLO', 'PUNTO CRÍTICO', tone === 'positive' ? 'CIERRE' : 'CONSECUENCIA'];

  const sourceItems =
    rawNodes.length >= 2
      ? rawNodes.slice(0, 4)
      : spokenClauses.slice(0, 4).map((cl, idx) => ({
          step: idx + 1,
          label: safeText(cl, 36),
          sublabel: cl.length > 36 ? safeText(cl, 82) : '',
        }));

  const effectiveItems =
    sourceItems.length > 0
      ? sourceItems
      : [{ step: 1, label: safeText(headline, 36, 'Momento inicial'), sublabel: '' }];

  const slots = effectiveItems.map((item, idx) => {
    const isCritical = idx === effectiveItems.length - 1 ? tone === 'alert' : idx === 2 && tone !== 'positive';
    return {
      marker: safeText(explicitHours?.[idx] ?? defaultMarkers[idx] ?? `0${idx + 1}`, 8, `0${idx + 1}`),
      tag: safeText(
        Array.isArray(props?.slotTags) ? (props.slotTags as string[])[idx] : defaultTags[idx] ?? `ETAPA ${idx + 1}`,
        22,
        `ETAPA ${idx + 1}`
      ),
      danger: isCritical,
      label: safeText(item.label, 38, `Etapa ${idx + 1}`),
      sub: safeText(item.sublabel, 84),
    };
  });

  const contextNote = safeText(
    props?.contextNote ??
      props?.subtitle ??
      (spokenClauses.length > 1 ? spokenClauses[spokenClauses.length - 1] : ''),
    108
  );
  const headFont = fitFontSize(headline, 54, 410, 3, 34);

  const scrollProg = interpolate(frame, [10, Math.max(40, durationInFrames - 18)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const activeIdx = Math.min(slots.length - 1, Math.floor(scrollProg * slots.length));
  const spineH = interpolate(scrollProg, [0, 1], [18, 100]);
  const listOffsetY = slots.length > 3 ? interpolate(scrollProg, [0, 1], [10, -48]) : 0;

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: `84px 96px ${BOTTOM_SAFE}px`,
          display: 'grid',
          gridTemplateColumns: '420px 1fr',
          gap: 56,
          alignItems: 'center',
          boxSizing: 'border-box',
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div
            style={{
              fontFamily: FONT_MONO,
              fontSize: 16,
              fontWeight: 700,
              letterSpacing: '0.16em',
              color: themeColor,
            }}
          >
            {isDailyTimeContext ? 'CRONOLOGÍA DIARIA' : 'LÍNEA DE PROGRESIÓN'}
          </div>
          <div
            style={{
              fontFamily: displayFont,
              fontSize: headFont,
              fontWeight: 800,
              lineHeight: 1.06,
              color: ink,
            }}
          >
            {headline}
          </div>
          {contextNote ? (
            <div
              style={{
                padding: '16px 20px',
                borderRadius: Math.max(10, Math.round(cardRadius * 0.8)),
                background: isLight ? 'rgba(24, 32, 44, 0.06)' : `${themeColor}14`,
                border: `1.5px solid ${themeColor}55`,
                fontSize: 19,
                lineHeight: 1.44,
                color: isLight ? ink : '#E2E8F0',
              }}
            >
              {contextNote}
            </div>
          ) : null}
        </div>

        <div
          style={{
            position: 'relative',
            height: 680,
            overflow: 'hidden',
            paddingLeft: 148,
            paddingTop: 12,
          }}
        >
          <div
            style={{
              position: 'absolute',
              left: 112,
              top: 24,
              bottom: 24,
              width: 4,
              borderRadius: 4,
              backgroundColor: isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.14)',
            }}
          >
            <div
              style={{
                width: '100%',
                height: `${spineH.toFixed(1)}%`,
                borderRadius: 4,
                background: `linear-gradient(to bottom, ${themeColor}, #FF4D6D)`,
                boxShadow: isLight ? 'none' : `0 0 16px ${themeColor}88`,
              }}
            />
          </div>

          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              gap: 20,
              transform: `translateY(${listOffsetY.toFixed(1)}px)`,
            }}
          >
            {slots.map((s, idx) => {
              const p = snappySpring(frame, fps, 5 + idx * 7);
              const isFocus = idx === activeIdx;
              const accent = s.danger ? '#FF4D6D' : themeColor;
              return (
                <div
                  key={`${s.marker}-${idx}`}
                  style={{
                    position: 'relative',
                    padding: '20px 26px',
                    borderRadius: cardRadius,
                    background: isFocus ? cardBgFocus : cardBg,
                    border: `1.5px solid ${
                      isFocus
                        ? accent
                        : s.danger
                        ? 'rgba(255,77,109,0.45)'
                        : isLight
                        ? 'rgba(24,32,44,0.12)'
                        : 'rgba(255,255,255,0.12)'
                    }`,
                    boxShadow: isFocus
                      ? isLight
                        ? '0 14px 30px rgba(15, 23, 42, 0.12)'
                        : `0 18px 42px rgba(0,0,0,0.58), 0 0 22px ${accent}2E`
                      : 'none',
                    opacity: p * (isFocus ? 1 : 0.78),
                    transform: `scale(${isFocus ? 1.018 : 0.988})`,
                  }}
                >
                  <div
                    style={{
                      position: 'absolute',
                      left: -136,
                      top: '50%',
                      transform: 'translateY(-50%)',
                      fontFamily: FONT_MONO,
                      fontSize: 22,
                      fontWeight: 700,
                      color: isFocus ? accent : mutedInk,
                      width: 86,
                      textAlign: 'right',
                    }}
                  >
                    {s.marker}
                  </div>
                  <div
                    style={{
                      position: 'absolute',
                      left: -45,
                      top: '50%',
                      transform: 'translateY(-50%)',
                      width: isFocus ? 20 : 14,
                      height: isFocus ? 20 : 14,
                      borderRadius: 99,
                      backgroundColor: accent,
                      boxShadow: isFocus && !isLight ? `0 0 16px ${accent}` : 'none',
                      border: `3px solid ${isLight ? '#F4F1EA' : '#0B0F19'}`,
                    }}
                  />
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6 }}>
                    <span
                      style={{
                        fontFamily: FONT_MONO,
                        fontSize: 16,
                        fontWeight: 700,
                        letterSpacing: '0.10em',
                        color: accent,
                        padding: '3px 12px',
                        borderRadius: 99,
                        background: `${accent}1E`,
                      }}
                    >
                      {s.tag}
                    </span>
                  </div>
                  <div style={{ fontSize: 25, fontWeight: 800, color: ink, marginBottom: s.sub ? 4 : 0 }}>
                    {s.label}
                  </div>
                  {s.sub && s.sub !== s.label ? (
                    <div style={{ fontSize: 18, color: mutedInk, lineHeight: 1.38 }}>{s.sub}</div>
                  ) : null}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </DarkGridCanvas>
  );
};
