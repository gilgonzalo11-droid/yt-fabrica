import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  FONT_MONO,
  FONT_SERIF,
  FONT_UI,
  SafeAreaFrame,
  fitFontSize,
  type MotionSceneProps,
  clampStr,
  usePacingSpring,
  useThemeSpec,
} from './shared';
import { VoiceReactiveWave } from '../VoiceReactiveWave';
import type { OutroVariant } from '../../types/master';

/**
 * 3 Rotated Native YouTube End-Screen Templates:
 * - 'classic_bridge': Open comment question + exact left 16:9 YouTube video card slot + right subscribe circle
 * - 'minimal_cinema': Sleek widescreen editorial CTA left + exact right 16:9 YouTube recommended-video box
 * - 'split_action': Bold challenge bridge + centered-right YouTube next-video slot + voice-reactive wave
 */
export const OutroEndScreen: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();

  const variant = String(props?.outroVariant ?? 'classic_bridge') as OutroVariant;
  const question = clampStr(
    props?.question ?? title ?? props?.title,
    '¿Qué vas a hacer hoy en silencio para empezar tu reinicio?',
    76
  );
  const bridgeLabel = clampStr(props?.bridgeLabel, 'CONTINUÁ TU REINICIO', 32);
  const channelHandle = clampStr(props?.channelHandle, '@REINICIAHOY', 24);
  const segStartSec = Number(props?.segmentStartSec ?? 0);
  const absFrame = Math.round(segStartSec * fps) + frame;

  const headP = usePacingSpring(4);
  const cardsP = usePacingSpring(12);
  const fadeOut = interpolate(
    frame,
    [Math.max(30, durationInFrames - 18), durationInFrames],
    [1, 0.88],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  // Explicit direction supplies the complete closing language. The historical
  // recommendation/subscribe slogans are not part of that decision.
  if (props?.directed) {
    const explicitQuestion = String(props.question ?? title ?? '').trim();
    const explicitBridge = String(props.bridgeLabel ?? '').trim();
    return (
      <DarkGridCanvas accent={themeColor}>
        <SafeAreaFrame style={{display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 42, textAlign: 'center', opacity: fadeOut}}>
          <div style={{maxWidth: 1460, color: '#FFFFFF', fontFamily: FONT_UI, fontWeight: 800,
            fontSize: fitFontSize(explicitQuestion, 70, 1460, 3, 28), lineHeight: 1.24}}>{explicitQuestion}</div>
          {explicitBridge ? <div style={{maxWidth: 1300, borderTop: `3px solid ${themeColor}`, paddingTop: 28,
            color: themeColor, fontFamily: FONT_UI, fontSize: fitFontSize(explicitBridge, 36, 1300, 2, 22)}}>{explicitBridge}</div> : null}
          {props.channelTagline ? <div style={{color: '#94A3B8', fontFamily: FONT_UI, fontSize: 26}}>{String(props.channelTagline)}</div> : null}
        </SafeAreaFrame>
      </DarkGridCanvas>
    );
  }

  // VARIANT 2: MINIMAL CINEMA
  if (variant === 'minimal_cinema') {
    return (
      <DarkGridCanvas accent={themeColor} gridSize={52} background="#070A0F">
        <div
          style={{
            height: '100%',
            padding: '72px 92px 248px',
            display: 'grid',
            gridTemplateColumns: '1fr 660px',
            gap: 52,
            alignItems: 'center',
            opacity: fadeOut,
          }}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: 24, opacity: headP, transform: `translateY(${((1 - headP) * 26).toFixed(1)}px)` }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
              <span style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.18em', color: themeColor }}>
                SIGUIENTE CAPÍTULO · {channelHandle}
              </span>
              <VoiceReactiveWave color={themeColor} bars={12} height={26} absoluteFrame={absFrame} />
            </div>
            <div style={{ fontFamily: FONT_SERIF, fontStyle: 'italic', fontSize: 58, fontWeight: 700, lineHeight: 1.12, color: '#FFFFFF' }}>
              {question}
            </div>
            <div style={{ fontSize: 22, color: '#94A3B8', lineHeight: 1.45, maxWidth: 660 }}>
              Seguí la serie ahora: el próximo video completa el sistema paso a paso sin humo.
            </div>
          </div>

          {/* Exact 16:9 YouTube End-Screen Card Frame (640x360 scaled cleanly) */}
          <div
            style={{
              height: 390,
              borderRadius: 28,
              border: `2.5px solid ${themeColor}`,
              background: 'linear-gradient(150deg, rgba(13,19,29,0.92), rgba(7,10,15,0.96))',
              boxShadow: `0 28px 68px rgba(0,0,0,0.72), 0 0 42px ${themeColor}2A`,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 14,
              opacity: cardsP,
              transform: `scale(${(0.92 + 0.08 * cardsP).toFixed(3)})`,
            }}
          >
            <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, color: themeColor, letterSpacing: '0.18em' }}>
              {bridgeLabel}
            </div>
            <div style={{ fontFamily: FONT_DISPLAY, fontSize: 44, color: '#FFFFFF' }}>
              MIRÁ ESTE VIDEO →
            </div>
          </div>
        </div>
      </DarkGridCanvas>
    );
  }

  // VARIANT 3: SPLIT ACTION CHALLENGE
  if (variant === 'split_action') {
    return (
      <DarkGridCanvas accent={themeColor} gridSize={48} background="#070A0F">
        <div
          style={{
            height: '100%',
            padding: '62px 86px 248px',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
            opacity: fadeOut,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', opacity: headP }}>
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 16,
                fontWeight: 700,
                letterSpacing: '0.18em',
                color: '#070A0F',
                backgroundColor: themeColor,
                padding: '7px 20px',
                borderRadius: 999,
              }}
            >
              TU RETO DE HOY · {channelHandle}
            </span>
            <VoiceReactiveWave color={themeColor} bars={16} height={30} absoluteFrame={absFrame} label="PUENTE" />
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1fr 660px',
              gap: 48,
              alignItems: 'center',
            }}
          >
            <div style={{ opacity: headP }}>
              <div style={{ fontFamily: theme.displayFont, fontSize: 64, fontWeight: 800, lineHeight: 1.06, color: '#FFFFFF', marginBottom: 20 }}>
                {question}
              </div>
              <div
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 14,
                  padding: '14px 24px',
                  borderRadius: 16,
                  background: 'rgba(13,19,29,0.88)',
                  border: `1.5px solid ${themeColor}66`,
                  fontSize: 20,
                  color: '#E2E8F0',
                }}
              >
                <span style={{ color: themeColor, fontWeight: 900 }}>✓</span>
                Escribilo abajo para sellar el compromiso con El Hoy
              </div>
            </div>

            {/* Exact 16:9 YouTube recommended-video slot */}
            <div
              style={{
                height: 380,
                borderRadius: 26,
                border: `2.5px dashed ${themeColor}`,
                background: 'rgba(10, 15, 24, 0.88)',
                boxShadow: `0 24px 60px rgba(0,0,0,0.7), 0 0 34px ${themeColor}22`,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 12,
                opacity: cardsP,
              }}
            >
              <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, color: themeColor, letterSpacing: '0.18em' }}>
                PRÓXIMO PASO RECOMENDADO
              </div>
              <div style={{ fontFamily: FONT_DISPLAY, fontSize: 42, color: '#FFFFFF' }}>
                CONTINUÁ ACÁ →
              </div>
            </div>
          </div>

          <div style={{ height: 4, width: '100%', borderRadius: 4, background: `linear-gradient(90deg, ${themeColor}, transparent)` }} />
        </div>
      </DarkGridCanvas>
    );
  }

  // VARIANT 1 (DEFAULT): CLASSIC BRIDGE
  return (
    <DarkGridCanvas accent={themeColor} gridSize={48} background="#070A0F">
      <div
        style={{
          height: '100%',
          padding: '54px 88px 252px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          opacity: fadeOut,
        }}
      >
        <div
          style={{
            textAlign: 'center',
            opacity: headP,
            transform: `translateY(${(1 - headP) * 24}px)`,
          }}
        >
          <div
            style={{
              display: 'inline-block',
              fontFamily: FONT_UI,
              fontSize: 18,
              fontWeight: 800,
              letterSpacing: '0.18em',
              color: themeColor,
              padding: '6px 18px',
              borderRadius: 999,
              border: `1.5px solid ${themeColor}77`,
              background: `${themeColor}14`,
              marginBottom: 18,
            }}
          >
            TU REINICIO EMPIEZA HOY · {channelHandle}
          </div>
          <div
            style={{
              fontFamily: FONT_DISPLAY,
              fontSize: question.length > 52 ? 54 : 62,
              lineHeight: 1.06,
              color: '#FFFFFF',
              textShadow: '0 10px 36px rgba(0,0,0,0.8)',
              maxWidth: 1480,
              margin: '0 auto',
            }}
          >
            {question}
          </div>
        </div>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: '1.35fr 0.85fr',
            gap: 44,
            alignItems: 'center',
            opacity: cardsP,
            transform: `translateY(${(1 - cardsP) * 28}px)`,
            marginTop: 18,
          }}
        >
          <div
            style={{
              height: 360,
              borderRadius: 28,
              border: `2px dashed ${themeColor}88`,
              background: 'linear-gradient(155deg, rgba(13, 19, 29, 0.86), rgba(7, 10, 15, 0.94))',
              boxShadow: `0 24px 64px rgba(0,0,0,0.65), 0 0 32px ${themeColor}22`,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 12,
              padding: 26,
            }}
          >
            <div style={{ fontSize: 16, fontWeight: 800, color: themeColor, letterSpacing: '0.16em' }}>
              {bridgeLabel}
            </div>
            <div style={{ fontFamily: FONT_DISPLAY, fontSize: 40, color: '#FFFFFF' }}>
              MIRÁ ESTE VIDEO AHORA →
            </div>
            <div style={{ fontSize: 19, fontWeight: 600, color: '#94A3B8' }}>
              {String(props?.nextCardSubtext || 'Seguí profundizando con la próxima historia')}
            </div>
          </div>

          <div
            style={{
              height: 360,
              borderRadius: 28,
              border: '1.5px solid rgba(255,255,255,0.12)',
              background: 'rgba(13, 19, 29, 0.78)',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 14,
              padding: 26,
              textAlign: 'center',
            }}
          >
            <div
              style={{
                width: 148,
                height: 148,
                borderRadius: 74,
                border: `3px solid ${themeColor}`,
                boxShadow: `0 0 40px ${themeColor}38`,
                background: `${themeColor}14`,
                display: 'grid',
                placeItems: 'center',
                fontFamily: FONT_DISPLAY,
                fontSize: 44,
                color: '#FFFFFF',
              }}
            >
              REINICIA
            </div>
            <div style={{ fontSize: 22, fontWeight: 800, color: '#FFFFFF' }}>
              Dejá tu compromiso abajo
            </div>
            <div style={{ fontSize: 17, fontWeight: 600, color: '#94A3B8' }}>
              {String(props?.channelTagline || 'Suscribite para más claridad y criterio')}
            </div>
          </div>
        </div>
      </div>
    </DarkGridCanvas>
  );
};
