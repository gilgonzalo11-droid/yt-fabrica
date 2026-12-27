import React from 'react';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_BEBAS,
  FONT_MONO,
  FONT_SERIF,
  SafeAreaFrame,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  fitFontSize,
  safeText,
  usePacingSpring,
  useThemeSpec,
} from './shared';
import { ImpactFlashOverlay, getCameraShakeStyle } from '../ImpactFxOverlay';

/**
 * Narrative Skin — Classified Dossier / Investigation:
 * Black redacted censor bar snaps open to reveal the hidden narrative insight, followed by
 * a physical rubber stamp landing with a crisp 6-frame camera shake.
 */
export const RedactedDossierCard: React.FC<MotionSceneProps> = ({
  themeColor,
  chapterLabel,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();

  const tone = String(props?.tone ?? 'neutral').toLowerCase();
  const defaultStamp = tone === 'alert' ? 'TRAMPA' : tone === 'positive' ? 'CLAVE' : 'HALLAZGO';
  const stampWord = safeText(props?.stampWord, 14, defaultStamp).toUpperCase();
  const stampColor = tone === 'alert' ? '#DC2626' : tone === 'positive' ? '#0F766E' : '#B45309';

  const spokenClauses = deriveClausesFromSpoken(props, title, 3, 96);
  const headline = safeText(title ?? props?.title ?? spokenClauses[0], 42, 'EXPEDIENTE ANALÍTICO');
  const nodes = asNodes(props, []);

  const unredactFrame = 16;
  const stampFrame = Math.max(34, Math.round(durationInFrames * 0.52));
  const barSlide = interpolate(frame, [unredactFrame, unredactFrame + 16], [100, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const stampP = usePacingSpring(stampFrame);
  const shakeStyle = getCameraShakeStyle(frame, stampFrame, 6, 5.0);

  const mainLine = safeText(
    props?.revealedLine ?? nodes[0]?.label ?? spokenClauses[0] ?? headline,
    56,
    headline
  );
  const subLine = safeText(
    props?.detail ??
      nodes[0]?.sublabel ??
      nodes[1]?.label ??
      (spokenClauses.length > 1 ? spokenClauses[1] : ''),
    104
  );
  const mainFont = fitFontSize(mainLine, 54, 1180, 2, 32);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={40}>
      <SafeAreaFrame style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', ...shakeStyle }}>
        <div
          style={{
            width: 1360,
            padding: '50px 64px',
            borderRadius: 16,
            backgroundColor: '#EAE4D3',
            color: '#141413',
            boxShadow: '0 32px 76px rgba(0,0,0,0.68)',
            position: 'relative',
            border: '2px solid rgba(20,20,19,0.22)',
          }}
        >
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              borderBottom: '2px solid rgba(20,20,19,0.2)',
              paddingBottom: 14,
              marginBottom: 28,
              fontFamily: FONT_MONO,
              fontSize: 16,
              fontWeight: 800,
              letterSpacing: '0.14em',
            }}
          >
            <span>ARCHIVO // {safeText(chapterLabel, 28, 'ANÁLISIS')}</span>
            <span style={{ color: '#B91C1C' }}>DESCLASIFICADO</span>
          </div>

          <div style={{ fontFamily: FONT_MONO, fontSize: 18, fontWeight: 700, color: '#52525B', marginBottom: 18 }}>
            ASUNTO: {headline}
          </div>

          <div style={{ position: 'relative', display: 'inline-block', marginBottom: 24, maxWidth: 1020 }}>
            <div style={{ fontFamily: FONT_SERIF, fontSize: mainFont, fontWeight: 700, lineHeight: 1.16, color: '#09090B', padding: '4px 10px' }}>
              {mainLine}
            </div>
            <div
              style={{
                position: 'absolute',
                right: 0,
                top: 0,
                bottom: 0,
                width: `${barSlide.toFixed(1)}%`,
                backgroundColor: '#09090B',
                borderRadius: 4,
              }}
            />
          </div>

          {subLine && subLine !== mainLine ? (
            <div style={{ fontFamily: theme.bodyFont, fontSize: 26, lineHeight: 1.44, color: '#27272A', maxWidth: 920, borderLeft: '4px solid #141413', paddingLeft: 18 }}>
              {subLine}
            </div>
          ) : null}

          {frame >= stampFrame ? (
            <div
              style={{
                position: 'absolute',
                right: 56,
                bottom: 40,
                padding: '10px 30px',
                borderRadius: 10,
                border: `6px solid ${stampColor}`,
                fontFamily: FONT_BEBAS,
                fontSize: 74,
                letterSpacing: '0.12em',
                color: stampColor,
                lineHeight: 1,
                transform: `rotate(-11deg) scale(${(1.6 - 0.6 * stampP).toFixed(3)})`,
                opacity: stampP,
                backgroundColor: 'rgba(234, 228, 211, 0.85)',
              }}
            >
              {stampWord}
            </div>
          ) : null}
        </div>
      </SafeAreaFrame>
      <ImpactFlashOverlay triggerFrame={stampFrame} peakOpacity={0.14} />
    </DarkGridCanvas>
  );
};
