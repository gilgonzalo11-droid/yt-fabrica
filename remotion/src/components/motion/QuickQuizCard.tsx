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
  usePacingSpring,
  useThemeSpec,
} from './shared';
import { RoughHandUnderline } from './RoughOverlay';

/**
 * 3-Second Interactive Dilemma Mini-Quiz:
 * Poses a concrete narrative question, runs a live countdown across Options A / B,
 * then highlights the constructive response while striking through the reactive trap.
 */
export const QuickQuizCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();
  const art = React.useContext(SceneArtContext);

  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const mutedInk = art.muted ?? (isLight ? '#526071' : '#CBD5E1');
  const surfaceBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(13, 19, 29, 0.90)');
  const cardRadius = art.cardRadius ?? 22;
  const displayFont = art.displayFont ?? theme.displayFont;

  const clauses = deriveClausesFromSpoken(props, title, 4, 72);
  const nodes = asNodes(props, []);

  const scenario = safeText(
    props?.quizQuestion ?? title ?? props?.title ?? clauses[0],
    64,
    '¿Qué respuesta cambia el resultado?'
  );
  const optA = safeText(props?.optionA ?? nodes[0]?.label ?? clauses[0], 40, 'Respuesta reactiva');
  const optASub = safeText(props?.optionASub ?? nodes[0]?.sublabel, 72);
  const optB = safeText(props?.optionB ?? nodes[1]?.label ?? clauses[1], 40, 'Respuesta consciente');
  const optBSub = safeText(props?.optionBSub ?? nodes[1]?.sublabel, 72);

  const revealFrame = Math.round(fps * 2.6);
  const revealed = frame >= revealFrame;
  const timerPct = interpolate(frame, [4, revealFrame], [100, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const secsLeft = Math.max(0, Math.ceil((revealFrame - frame) / Math.max(1, fps)));
  const revealP = usePacingSpring(revealFrame);
  const strikeProg = interpolate(frame, [revealFrame, revealFrame + 16], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const headP = usePacingSpring(2);
  const qSize = fitFontSize(scenario, 52, 1340, 2, 34);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: `84px 104px ${BOTTOM_SAFE}px`,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          gap: 26,
          boxSizing: 'border-box',
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12, opacity: headP }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 16,
                fontWeight: 700,
                letterSpacing: '0.14em',
                color: isLight ? '#B45309' : '#FFD400',
                padding: '6px 16px',
                borderRadius: 999,
                background: 'rgba(255, 212, 0, 0.14)',
                border: '1.5px solid rgba(255, 212, 0, 0.55)',
              }}
            >
              DILEMA RÁPIDO · ELEGÍ
            </span>
            <span style={{ fontFamily: FONT_MONO, fontSize: 22, fontWeight: 800, color: revealed ? '#00C8A8' : '#D97706' }}>
              {revealed ? 'CLAVE REVELADA' : `00:0${secsLeft}`}
            </span>
          </div>
          <div style={{ width: '100%', height: 8, borderRadius: 99, background: isLight ? 'rgba(24,32,44,0.12)' : 'rgba(255,255,255,0.12)', overflow: 'hidden' }}>
            <div
              style={{
                width: `${timerPct.toFixed(1)}%`,
                height: '100%',
                background: timerPct < 35 ? '#FF4D6D' : 'linear-gradient(90deg, #FFD400, #00F5D4)',
              }}
            />
          </div>
        </div>

        <div
          style={{
            fontFamily: displayFont,
            fontSize: qSize,
            fontWeight: 800,
            lineHeight: 1.08,
            color: ink,
            textAlign: 'center',
            opacity: headP,
          }}
        >
          {scenario}
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 32 }}>
          <div
            style={{
              position: 'relative',
              borderRadius: cardRadius,
              padding: '30px 34px',
              background: revealed ? (isLight ? 'rgba(255,77,109,0.08)' : 'rgba(32, 12, 18, 0.78)') : surfaceBg,
              border: `2px solid ${revealed ? 'rgba(255, 77, 109, 0.78)' : isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.14)'}`,
              opacity: revealed ? 0.62 : 1,
              transform: `scale(${revealed ? 0.968 : 1})`,
              overflow: 'hidden',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 14 }}>
              <span
                style={{
                  width: 44,
                  height: 44,
                  borderRadius: 12,
                  background: revealed ? '#FF4D6D' : isLight ? 'rgba(24,32,44,0.10)' : 'rgba(255,255,255,0.14)',
                  color: revealed ? '#070A0F' : ink,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontFamily: FONT_MONO,
                  fontSize: 22,
                  fontWeight: 800,
                }}
              >
                A
              </span>
              {revealed ? (
                <span style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: '#FF4D6D', letterSpacing: '0.10em' }}>
                  ✕ TRAMPA
                </span>
              ) : null}
            </div>
            <div style={{ fontSize: 28, fontWeight: 800, color: ink, lineHeight: 1.2, marginBottom: optASub ? 10 : 0 }}>
              {optA}
            </div>
            {optASub && optASub !== optA ? (
              <div style={{ fontSize: 19, color: mutedInk, lineHeight: 1.4 }}>{optASub}</div>
            ) : null}

            {revealed ? (
              <svg width="560" height="32" viewBox="0 0 560 32" style={{ position: 'absolute', left: 28, top: '44%', pointerEvents: 'none' }}>
                <RoughHandUnderline x1={0} y={16} x2={520} color="#FF4D6D" strokeWidth={5.5} progress={strikeProg} seed={71} />
              </svg>
            ) : null}
          </div>

          <div
            style={{
              borderRadius: cardRadius,
              padding: '30px 34px',
              background: revealed ? (isLight ? 'rgba(0, 200, 168, 0.12)' : 'rgba(9, 32, 34, 0.95)') : surfaceBg,
              border: `2.5px solid ${revealed ? '#00C8A8' : isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.14)'}`,
              boxShadow: revealed && !isLight ? '0 22px 48px rgba(0,0,0,0.6), 0 0 36px rgba(0, 245, 212, 0.28)' : 'none',
              transform: `scale(${revealed ? (1 + 0.028 * revealP).toFixed(3) : 1})`,
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 14 }}>
              <span
                style={{
                  width: 44,
                  height: 44,
                  borderRadius: 12,
                  background: revealed ? '#00C8A8' : isLight ? 'rgba(24,32,44,0.10)' : 'rgba(255,255,255,0.14)',
                  color: revealed ? '#070A0F' : ink,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontFamily: FONT_MONO,
                  fontSize: 22,
                  fontWeight: 800,
                }}
              >
                B
              </span>
              {revealed ? (
                <span style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: '#00C8A8', letterSpacing: '0.10em' }}>
                  ✓ CLAVE
                </span>
              ) : null}
            </div>
            <div style={{ fontSize: 28, fontWeight: 800, color: ink, lineHeight: 1.2, marginBottom: optBSub ? 10 : 0 }}>
              {optB}
            </div>
            {optBSub && optBSub !== optB ? (
              <div style={{ fontSize: 19, color: mutedInk, lineHeight: 1.4 }}>{optBSub}</div>
            ) : null}
          </div>
        </div>
      </div>
    </DarkGridCanvas>
  );
};
