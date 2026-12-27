import React from 'react';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_BEBAS,
  FONT_MONO,
  MaskReveal,
  SafeAreaFrame,
  SceneArtContext,
  type MotionSceneProps,
  deriveClausesFromSpoken,
  fitFontSize,
  safeText,
  useThemeSpec,
} from './shared';

/**
 * 100-Icon Ratio Grid:
 * Draws 100 crisp human silhouettes in a widescreen 20x5 grid; dims the majority
 * and illuminates the minority. Uses exact percentages ONLY when supplied in props or script;
 * otherwise labels clearly as a conceptual minority-vs-majority illustration.
 */
export const IconGrid100Card: React.FC<MotionSceneProps> = ({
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
  const mutedInk = art.muted ?? (isLight ? '#526071' : '#CBD5E1');
  const surfaceBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(13, 19, 29, 0.90)');
  const cardRadius = art.cardRadius ?? 26;
  const displayFont = art.displayFont ?? theme.displayFont;

  const spoken = String(props?.spokenText ?? '');
  const pctMatch = spoken.match(/\b(\d{1,2})\s*(?:%|por\s*ciento|de\s+cada\s+100)\b/i);
  const explicitPct =
    typeof props?.highlightPct === 'number' && Number.isFinite(props.highlightPct)
      ? Math.round(props.highlightPct)
      : pctMatch
      ? Number(pctMatch[1])
      : null;

  const hasVerifiedRatio = explicitPct !== null && explicitPct >= 1 && explicitPct <= 50;
  const highlightCount = hasVerifiedRatio ? explicitPct! : 10;
  const dimCount = 100 - highlightCount;

  const clauses = deriveClausesFromSpoken(props, title, 2, 92);
  const headline = safeText(
    title ?? props?.title ?? clauses[0],
    42,
    hasVerifiedRatio ? `SOLO EL ${highlightCount}% LO SOSTIENE` : 'LA MINORÍA QUE CAMBIA EL PATRÓN'
  );
  const subCaption = safeText(
    props?.subCaption ?? (clauses.length > 1 ? clauses[1] : clauses[0]),
    92
  );
  const headFont = fitFontSize(headline, 50, 1080, 1, 32);

  const dimEnd = Math.max(36, Math.round(durationInFrames * 0.48));
  const dimProg = interpolate(frame, [10, dimEnd], [0, dimCount], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const glowZoom = interpolate(frame, [dimEnd - 4, dimEnd + 16], [1, 1.22], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', gap: 20 }}>
          <div>
            <MaskReveal delay={2}>
              <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.16em', color: isLight ? '#0F766E' : '#00F5D4', marginBottom: 6 }}>
                {hasVerifiedRatio ? 'PROPORCIÓN DEL GUION · 100 PERSONAS' : 'ESCALA CONCEPTUAL · MINORÍA VS MAYORÍA'}
              </div>
            </MaskReveal>
            <MaskReveal delay={5}>
              <div style={{ fontFamily: displayFont, fontSize: headFont, fontWeight: 800, color: ink, lineHeight: 1.05 }}>
                {headline}
              </div>
            </MaskReveal>
          </div>
          {hasVerifiedRatio ? (
            <div style={{ display: 'flex', alignItems: 'baseline', gap: 18, flexShrink: 0 }}>
              <span style={{ fontFamily: FONT_BEBAS, fontSize: 74, color: '#00C8A8', lineHeight: 0.9 }}>
                {highlightCount}%
              </span>
              <span style={{ fontFamily: FONT_MONO, fontSize: 18, color: mutedInk, fontWeight: 700 }}>
                VS {dimCount}%
              </span>
            </div>
          ) : (
            <div style={{ fontFamily: FONT_MONO, fontSize: 18, fontWeight: 800, color: isLight ? '#0F766E' : '#00F5D4', flexShrink: 0 }}>
              POCOS VS MAYORÍA
            </div>
          )}
        </div>

        <div
          style={{
            padding: '26px 32px',
            borderRadius: cardRadius,
            background: surfaceBg,
            border: `1.5px solid ${isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.12)'}`,
            display: 'grid',
            gridTemplateColumns: 'repeat(20, 62px)',
            gap: '16px 14px',
            justifyItems: 'center',
            alignItems: 'center',
          }}
        >
          {Array.from({ length: 100 }, (_, idx) => {
            const isDimmed = idx < Math.floor(dimProg);
            const isSurvivor = idx >= dimCount;
            const col = isSurvivor ? '#00C8A8' : isDimmed ? (isLight ? '#CBD5E1' : '#334155') : '#94A3B8';
            const sc = isSurvivor && frame >= dimEnd - 4 ? glowZoom : isDimmed ? 0.86 : 1;
            return (
              <svg
                key={idx}
                width="34"
                height="46"
                viewBox="0 0 24 34"
                style={{
                  transform: `scale(${sc.toFixed(3)})`,
                  opacity: isDimmed ? 0.36 : 1,
                }}
              >
                <circle cx="12" cy="7" r="5" fill={col} />
                <path d="M4 29c0-5.2 3.6-9 8-9s8 3.8 8 9v3H4v-3z" fill={col} />
              </svg>
            );
          })}
        </div>

        {subCaption ? (
          <div style={{ fontSize: 23, fontWeight: 600, color: mutedInk, textAlign: 'center', maxWidth: 1240 }}>
            {subCaption}
          </div>
        ) : null}
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
