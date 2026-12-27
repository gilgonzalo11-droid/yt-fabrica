import React from 'react';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_BEBAS,
  FONT_MONO,
  SafeAreaFrame,
  type MotionSceneProps,
  asNodes,
  explicitStr,
  fitFontSize,
  monotonicProgress,
  resolveTransitionFrame,
  useThemeSpec,
} from './shared';

/**
 * Controlled Cognitive Load & Signal Monitor ("Carga mental / Estabilidad"):
 * - Properly stacks header eyebrow & title vertically (zero horizontal text collision!).
 * - Never auto-recovers into "CALMA ACTIVA" unless `mode === 'recover'` is explicitly requested.
 * - Avoids fictitious scientific BPM or percentages by default (`showBpm: false`, `showBatteryPercent: false`);
 *   uses clear conceptual/qualitative state labels instead unless verified script data is explicitly enabled.
 */
export const BioBatteryPulseCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const headline = explicitStr(title ?? props?.title, '', strictNoDemo);
  const nodes = asNodes(props, []).slice(0, 3);

  const rawMode = String(props?.mode ?? props?.trajectory ?? props?.state ?? 'drain').trim().toLowerCase();
  const mode: 'drain' | 'stable' | 'recover' =
    rawMode === 'recover' || rawMode === 'recovery'
      ? 'recover'
      : rawMode === 'stable' || rawMode === 'calm'
        ? 'stable'
        : 'drain';

  const showBpm = props?.showBpm === true;
  const showBatteryPercent = props?.showBatteryPercent === true;
  const startLevel = Math.max(5, Math.min(100, Number(props?.startLevel ?? (mode === 'stable' ? 76 : 82))));
  const endLevel = Math.max(5, Math.min(100, Number(props?.endLevel ?? (mode === 'drain' ? 22 : mode === 'recover' ? 78 : 76))));

  const transitionFrame = resolveTransitionFrame(
    props,
    ['transitionAtFrame', 'calmAtFrame'],
    Math.max(28, Math.round(durationInFrames * 0.52)),
    fps,
    durationInFrames
  );

  const calmP =
    mode === 'recover'
      ? interpolate(frame, [transitionFrame, transitionFrame + 24], [0, 1], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.inOut(Easing.cubic),
        })
      : mode === 'stable'
        ? 1
        : 0;

  let level = startLevel;
  if (mode === 'drain') {
    const p = monotonicProgress(frame, 4, Math.max(20, durationInFrames - 18));
    level = Math.round(startLevel + (endLevel - startLevel) * p);
  } else if (mode === 'recover') {
    const drainP = monotonicProgress(frame, 4, Math.max(12, transitionFrame - 8));
    const midLow = Math.min(startLevel, Math.max(14, Number(props?.midLevel ?? 20)));
    const recP = monotonicProgress(frame, transitionFrame, Math.max(16, durationInFrames - transitionFrame - 10));
    level = frame < transitionFrame
      ? Math.round(startLevel + (midLow - startLevel) * drainP)
      : Math.round(midLow + (endLevel - midLow) * recP);
  } else {
    level = Math.round(endLevel);
  }
  level = Math.max(0, Math.min(100, level));

  const bpmStart = Number(props?.startBpm ?? 108);
  const bpmEnd = Number(props?.endBpm ?? 66);
  const bpm = Math.round(bpmStart + (bpmEnd - bpmStart) * calmP);

  const isRecovered = calmP > 0.55;
  const drainProg = mode === 'drain' ? monotonicProgress(frame, 4, Math.max(20, durationInFrames - 18)) : 0;
  const barColor = level <= 28 ? '#FF4D6D' : level <= 55 ? '#FFD400' : '#00F5D4';
  const pulseColor = mode === 'drain' ? barColor : isRecovered ? '#00F5D4' : '#FFD400';

  const statusLabel = explicitStr(
    props?.statusLabel,
    mode === 'recover'
      ? (isRecovered ? 'MODELO CONCEPTUAL · RECUPERACIÓN' : 'MODELO CONCEPTUAL · SOBRECARGA')
      : mode === 'stable'
        ? 'MODELO CONCEPTUAL · FOCO ESTABLE'
        : 'MODELO CONCEPTUAL · MEMORIA VOLÁTIL',
    false
  );
  const meterTitle = explicitStr(props?.meterTitle, 'CAPACIDAD ACTIVA', false);
  const levelLabel = explicitStr(
    props?.levelLabel,
    level <= 30 ? 'FRÁGIL' : level <= 60 ? 'EN RIESGO' : 'ESTABLE',
    false
  );
  const rightTag = explicitStr(props?.rightBadge, mode === 'drain' ? 'SEÑAL INESTABLE' : isRecovered ? 'RITMO ESTABLE' : 'TENSIÓN', false);

  // Conceptual signal wave:
  // - drain: progressively loses amplitude/coherence and droops downward (NEVER recovers upward!)
  // - recover: transitions from jagged overload to smooth calm wave after transitionFrame
  // - stable: steady smooth wave
  const wavePoints: string[] = [];
  const scrollPhase = frame * (mode === 'drain' ? 0.16 : 0.22 - calmP * 0.12);
  for (let x = 0; x <= 900; x += 6) {
    let y = 145;
    if (mode === 'drain') {
      const decay = Math.max(0.18, 1 - drainProg * 0.72);
      const droop = drainProg * 42;
      const jitter = (Math.sin(x * 0.085 + scrollPhase * 1.9) * 16 + Math.sin(x * 0.19 - scrollPhase * 2.4) * 9) * decay;
      const fadeEnvelope = Math.max(0.25, 1 - (x / 900) * 0.45 * drainProg);
      y = 135 + droop - jitter * fadeEnvelope;
    } else {
      const t = (x * 0.042 + scrollPhase) % (Math.PI * 2);
      let spike = 0;
      if (t > 2.6 && t < 3.4) {
        spike = Math.sin((t - 2.6) * Math.PI * 3.8) * (1 - calmP) * 78;
      }
      const baseWave = Math.sin(x * 0.022 + scrollPhase) * (14 + calmP * 18);
      y = 145 - spike - baseWave;
    }
    wavePoints.push(`${x === 0 ? 'M' : 'L'} ${x} ${Math.max(24, Math.min(266, y)).toFixed(1)}`);
  }
  const wavePath = wavePoints.join(' ');
  const headerP = interpolate(frame, [2, 14], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) });

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 22, paddingTop: 96 }}>
        {/* Properly stacked vertical header — zero clipping and zero horizontal collision */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', gap: 28 }}>
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'flex-start',
              gap: 8,
              minWidth: 0,
              flex: 1,
              opacity: headerP,
              transform: `translateY(${((1 - headerP) * 12).toFixed(1)}px)`,
            }}
          >
            {statusLabel ? (
              <div style={{ fontFamily: FONT_MONO, fontSize: 18, fontWeight: 700, letterSpacing: '0.14em', color: pulseColor }}>
                {statusLabel}
              </div>
            ) : null}
            {headline ? (
              <div style={{ fontFamily: theme.displayFont, fontSize: fitFontSize(headline, 46, 1080, 2, 28, theme.displayFont), fontWeight: 800, color: '#FFFFFF', lineHeight: 1.12 }}>
                {headline}
              </div>
            ) : null}
          </div>

          <div style={{ textAlign: 'right', flexShrink: 0 }}>
            {showBpm ? (
              <div style={{ fontFamily: FONT_BEBAS, fontSize: 64, lineHeight: 0.9, color: pulseColor }}>
                {bpm} <span style={{ fontSize: 26 }}>BPM</span>
              </div>
            ) : rightTag ? (
              <div
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 18,
                  fontWeight: 800,
                  letterSpacing: '0.12em',
                  color: pulseColor,
                  padding: '8px 20px',
                  borderRadius: 999,
                  border: `1.5px solid ${pulseColor}88`,
                  background: `${pulseColor}18`,
                }}
              >
                {rightTag}
              </div>
            ) : null}
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: 32, alignItems: 'stretch', flex: 1 }}>
          {/* Left: Conceptual Working-Memory Charge Indicator */}
          <div
            style={{
              borderRadius: 24,
              padding: '24px 22px',
              background: 'rgba(13, 19, 29, 0.92)',
              border: `2px solid ${barColor}77`,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}
          >
            <div style={{ fontFamily: FONT_MONO, fontSize: 18, fontWeight: 800, color: '#CBD5E1', letterSpacing: '0.12em', textAlign: 'center' }}>
              {meterTitle}
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
              <div style={{ width: 60, height: 12, borderRadius: '6px 6px 0 0', backgroundColor: 'rgba(255,255,255,0.22)' }} />
              <div
                style={{
                  width: 148,
                  height: 230,
                  borderRadius: 18,
                  padding: 10,
                  border: `3px solid ${barColor}`,
                  backgroundColor: 'rgba(7,10,15,0.9)',
                  display: 'flex',
                  alignItems: 'flex-end',
                }}
              >
                <div
                  style={{
                    width: '100%',
                    height: `${Math.max(8, level)}%`,
                    borderRadius: 10,
                    background: `linear-gradient(to top, ${barColor}, ${barColor}AA)`,
                    boxShadow: `0 0 22px ${barColor}66`,
                  }}
                />
              </div>
            </div>

            <div style={{ fontFamily: showBatteryPercent ? FONT_BEBAS : FONT_MONO, fontSize: showBatteryPercent ? 54 : 20, fontWeight: 800, color: barColor, letterSpacing: showBatteryPercent ? '0.02em' : '0.14em', lineHeight: 1.1 }}>
              {showBatteryPercent ? `${level}%` : levelLabel}
            </div>
          </div>

          {/* Right: Conceptual Signal Monitor + Nodes */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            <div
              style={{
                flex: 1,
                borderRadius: 24,
                padding: '18px 24px',
                background: 'rgba(9, 14, 22, 0.94)',
                border: `2px solid ${pulseColor}66`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <svg width="900" height="270" viewBox="0 0 900 290" style={{ width: '100%', height: '100%' }}>
                {[70, 145, 220].map((y) => (
                  <line key={y} x1="0" y1={y} x2="900" y2={y} stroke="rgba(255,255,255,0.08)" strokeDasharray="6 8" />
                ))}
                <path d={wavePath} fill="none" stroke={pulseColor} strokeWidth="14" opacity="0.16" strokeLinecap="round" strokeLinejoin="round" />
                <path d={wavePath} fill="none" stroke={pulseColor} strokeWidth="4.5" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </div>

            {nodes.length > 0 ? (
              <div style={{ display: 'grid', gridTemplateColumns: `repeat(${nodes.length}, 1fr)`, gap: 18 }}>
                {nodes.map((n, i) => (
                  <div key={i} style={{ padding: '16px 22px', borderRadius: 18, background: 'rgba(13,19,29,0.88)', border: '1.5px solid rgba(255,255,255,0.1)' }}>
                    <div style={{ fontSize: 21, fontWeight: 800, color: '#FFFFFF', marginBottom: 4 }}>{n.label}</div>
                    {n.sublabel ? <div style={{ fontSize: 17, color: '#CBD5E1', lineHeight: 1.38 }}>{n.sublabel}</div> : null}
                  </div>
                ))}
              </div>
            ) : null}
          </div>
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
