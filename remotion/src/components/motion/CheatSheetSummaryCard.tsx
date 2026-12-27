import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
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
  usePacingSpring,
  useThemeSpec,
} from './shared';

/**
 * Reference Summary Card:
 * Condenses the narrative's real key steps into a clean horizontal schematic
 * with a crisp top-left anchor and bottom takeaway above the subtitle zone.
 */
export const CheatSheetSummaryCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();
  const art = React.useContext(SceneArtContext);
  const { springConfig } = usePacingConfig();

  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const mutedInk = art.muted ?? (isLight ? '#526071' : '#CBD5E1');
  const cardBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(13, 19, 29, 0.92)');
  const cardRadius = art.cardRadius ?? 20;
  const displayFont = art.displayFont ?? theme.displayFont;

  const spokenClauses = deriveClausesFromSpoken(props, title, 5, 84);
  const headline = safeText(title ?? props?.title ?? spokenClauses[0], 42, 'RESUMEN DE PUNTOS CLAVE');

  const explicitSteps = Array.isArray(props?.summarySteps)
    ? (props.summarySteps as Array<{ label?: string; sublabel?: string }>)
        .filter((s) => s && (s.label || s.sublabel))
        .map((s) => ({
          label: safeText(s.label, 38),
          sublabel: safeText(s.sublabel, 84),
        }))
    : [];

  const derivedNodes = explicitSteps.length
    ? explicitSteps
    : asNodes(props, []).map((n) => ({
        label: safeText(n.label, 38),
        sublabel: safeText(n.sublabel, 84),
      }));

  const fallbackFromClauses =
    derivedNodes.length > 0
      ? derivedNodes
      : spokenClauses.slice(0, 4).map((cl) => ({
          label: safeText(cl, 36),
          sublabel: cl.length > 36 ? safeText(cl, 84) : '',
        }));

  const steps = (
    fallbackFromClauses.length > 0
      ? fallbackFromClauses
      : [{ label: safeText(headline, 36, 'Idea central'), sublabel: '' }]
  ).slice(0, 4);

  const goldenRule = safeText(
    props?.goldenRule ??
      props?.takeaway ??
      (spokenClauses.length > 1 ? spokenClauses[spokenClauses.length - 1] : headline),
    96,
    headline
  );
  const badgeText = safeText(props?.badge ?? props?.ctaBadge, 32, 'SÍNTESIS VISUAL');
  const headFont = fitFontSize(headline, 48, 1200, 1, 32);

  const headP = usePacingSpring(2);
  const ruleP = usePacingSpring(24);
  const pulse = 0.72 + Math.sin(frame / 16) * 0.28;

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame
        style={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          paddingTop: 72,
          paddingBottom: 292,
          gap: 18,
        }}
      >
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'flex-start',
            gap: 10,
            maxWidth: 1280,
            opacity: headP,
          }}
        >
          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 16 }}>
            <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, letterSpacing: '0.16em', color: themeColor }}>
              RESUMEN VISUAL
            </div>
            <div
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: 8,
                padding: '6px 16px',
                borderRadius: Math.max(8, Math.round(cardRadius * 0.6)),
                background: isLight ? 'rgba(24, 32, 44, 0.08)' : 'rgba(255, 212, 0, 0.14)',
                border: `1.8px solid ${themeColor}`,
                boxShadow: isLight ? 'none' : `0 0 ${Math.round(12 + pulse * 10)}px ${themeColor}33`,
                fontFamily: FONT_MONO,
                fontSize: 16,
                fontWeight: 800,
                letterSpacing: '0.12em',
                color: isLight ? ink : '#FFD400',
                flexShrink: 0,
              }}
            >
              {badgeText}
            </div>
          </div>
          <div style={{ fontFamily: displayFont, fontSize: headFont, fontWeight: 800, color: ink, lineHeight: 1.06 }}>
            {headline}
          </div>
        </div>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: `repeat(${steps.length}, 1fr)`,
            gap: 20,
            flex: 1,
            alignItems: 'stretch',
            minHeight: 0,
          }}
        >
          {steps.map((st, idx) => {
            const p = spring({ frame: Math.max(0, frame - (6 + idx * 6)), fps, config: springConfig });
            const stepColors = ['#FFD400', '#9D4EDD', '#00F5D4', '#22C55E'];
            const col = stepColors[idx % stepColors.length];
            const accentStroke = isLight && col === '#FFD400' ? '#B45309' : col;
            return (
              <div
                key={idx}
                style={{
                  borderRadius: cardRadius,
                  padding: '22px 22px',
                  background: cardBg,
                  border: `2px solid ${accentStroke}55`,
                  borderTop: `6px solid ${accentStroke}`,
                  boxShadow: isLight ? '0 14px 32px rgba(15, 23, 42, 0.10)' : '0 22px 50px rgba(0,0,0,0.58)',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  opacity: p,
                  transform: `translateY(${((1 - p) * 24).toFixed(1)}px)`,
                }}
              >
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
                    <span style={{ fontFamily: FONT_BEBAS, fontSize: 54, lineHeight: 0.9, color: accentStroke }}>
                      0{idx + 1}
                    </span>
                    <span style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, color: mutedInk, letterSpacing: '0.12em' }}>
                      0{idx + 1}/{String(steps.length).padStart(2, '0')}
                    </span>
                  </div>
                  <div style={{ fontSize: 24, fontWeight: 800, color: ink, lineHeight: 1.22, marginBottom: 8 }}>
                    {safeText(st.label, 38, `Punto ${idx + 1}`)}
                  </div>
                  {st.sublabel && st.sublabel !== st.label ? (
                    <div style={{ fontSize: 18, color: mutedInk, lineHeight: 1.38 }}>
                      {safeText(st.sublabel, 84)}
                    </div>
                  ) : null}
                </div>
                <div style={{ height: 3, width: '44%', borderRadius: 4, backgroundColor: accentStroke, opacity: 0.72, marginTop: 12 }} />
              </div>
            );
          })}
        </div>

        <div
          style={{
            padding: '15px 26px',
            borderRadius: Math.max(10, Math.round(cardRadius * 0.8)),
            background: isLight ? cardBg : `linear-gradient(90deg, ${themeColor}22, rgba(13,19,29,0.92))`,
            border: `1.5px solid ${themeColor}88`,
            display: 'flex',
            alignItems: 'center',
            gap: 16,
            opacity: ruleP,
            transform: `translateY(${((1 - ruleP) * 16).toFixed(1)}px)`,
          }}
        >
          <span
            style={{
              fontFamily: FONT_MONO,
              fontSize: 16,
              fontWeight: 800,
              letterSpacing: '0.14em',
              color: '#070A0F',
              backgroundColor: themeColor,
              padding: '6px 14px',
              borderRadius: 8,
              flexShrink: 0,
            }}
          >
            IDEA CLAVE
          </span>
          <div style={{ fontSize: 21, fontWeight: 700, color: ink, lineHeight: 1.3 }}>
            {goldenRule}
          </div>
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
