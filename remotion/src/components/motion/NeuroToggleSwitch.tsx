import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  FONT_MONO,
  type MotionSceneProps,
  explicitStr,
  monotonicProgress,
  resolveTransitionFrame,
} from './shared';

/**
 * Controlled Mode Toggle Switch:
 * - Uses strictly monotonic clamped progression (`monotonicProgress`) so the progress bar
 *   NEVER overshoots 100% and NEVER regresses backward!
 * - Supports explicit WordBoundary `flipAtFrame` / `transitionAtFrame`.
 * - Avoids displaying invented percentages by default (`showPercent: false`), showing a
 *   clear qualitative state label unless verified script percentages are explicitly enabled.
 */
export const NeuroToggleSwitch: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const tone = String(props?.tone ?? 'positive').toLowerCase();
  const isRest = tone === 'rest';
  const rawMode = String(props?.mode ?? 'off_to_on').trim().toLowerCase();

  const header = explicitStr(title ?? props?.title, strictNoDemo ? '' : 'CAMBIO DE MODO', strictNoDemo);
  const offTag = explicitStr(props?.offTag, isRest ? 'SOBRECARGA' : 'ANTES', false);
  const onTag = explicitStr(props?.onTag, isRest ? 'DESCANSO' : 'DESPUÉS', false);
  const offLabel = explicitStr(props?.offLabel, strictNoDemo ? '' : 'Decidir desde cero', strictNoDemo);
  const onLabel = explicitStr(props?.onLabel, strictNoDemo ? '' : 'Ejecutar directo', strictNoDemo);
  const meterLabel = explicitStr(props?.meterLabel, 'CONTINUIDAD DE FOCO', false);
  const offBadge = explicitStr(props?.offBadge, 'OFF', false);
  const onBadge = explicitStr(props?.onBadge, 'ON', false);
  const offStateLabel = explicitStr(props?.offStateLabel, 'FRICCIÓN ALTA', false);
  const onStateLabel = explicitStr(props?.onStateLabel, 'EJECUCIÓN DIRECTA', false);

  const showMeter = props?.showMeter !== false;
  const showPercent = props?.showPercent === true;
  const startPct = Math.max(0, Math.min(100, typeof props?.startPct === 'number' ? props.startPct : 20));
  const endPct = Math.max(0, Math.min(100, typeof props?.endPct === 'number' ? props.endPct : 92));

  const flipFrame = resolveTransitionFrame(
    props,
    ['flipAtFrame', 'transitionAtFrame'],
    Math.min(durationInFrames - 20, Math.round(fps * 1.0)),
    fps,
    durationInFrames
  );
  const transitionFrames = Math.max(10, Math.min(28, Number(props?.transitionDurationFrames ?? 16)));

  let sw = 0;
  if (rawMode === 'hold_off') {
    sw = 0;
  } else if (rawMode === 'hold_on') {
    sw = 1;
  } else if (rawMode === 'on_to_off') {
    sw = 1 - monotonicProgress(frame, flipFrame, transitionFrames);
  } else {
    sw = monotonicProgress(frame, flipFrame, transitionFrames);
  }
  const clampedSw = Math.max(0, Math.min(1, sw));
  const isOn = clampedSw >= 0.5;
  const activeColor = isOn ? '#00F5D4' : '#9D4EDD';

  const knobX = interpolate(clampedSw, [0, 1], [10, 210], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const meterPct = Math.max(
    Math.min(startPct, endPct),
    Math.min(
      Math.max(startPct, endPct),
      Math.round(
        interpolate(clampedSw, [0, 1], [startPct, endPct], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        })
      )
    )
  );

  return (
    <DarkGridCanvas accent={isOn ? '#00F5D4' : themeColor} gridSize={48} background="#070A0F">
      <div
        style={{
          height: '100%',
          padding: '92px 84px 212px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          gap: 34,
        }}
      >
        {header ? (
          <div style={{ fontFamily: FONT_DISPLAY, fontSize: 64, color: '#FFFFFF', textAlign: 'center', lineHeight: 1.04 }}>
            {header}
          </div>
        ) : null}

        {/* Hardware Switch */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 36,
            padding: '34px 44px',
            maxWidth: 1260,
            width: '100%',
            borderRadius: 36,
            background: '#0D131D',
            border: `2px solid ${activeColor}`,
            boxShadow: `0 0 ${isOn ? 58 : 22}px ${activeColor}45, 0 28px 70px rgba(0,0,0,0.7)`,
          }}
        >
          <div style={{ textAlign: 'right', flex: 1, minWidth: 0 }}>
            <div style={{ fontSize: 16, fontWeight: 800, color: '#9D4EDD', opacity: isOn ? 0.42 : 1 }}>
              {offTag}
            </div>
            <div style={{ fontSize: 28, fontWeight: 800, lineHeight: 1.2, color: isOn ? '#64748B' : '#FFFFFF', wordBreak: 'break-word', marginTop: 4 }}>
              {offLabel}
            </div>
          </div>

          <div
            style={{
              width: 340,
              flexShrink: 0,
              height: 140,
              borderRadius: 999,
              background: isOn ? '#00F5D433' : '#9D4EDD33',
              border: `3px solid ${activeColor}`,
              position: 'relative',
              display: 'flex',
              alignItems: 'center',
            }}
          >
            <div
              style={{
                width: 118,
                height: 118,
                borderRadius: 59,
                backgroundColor: activeColor,
                transform: `translateX(${knobX.toFixed(1)}px)`,
                boxShadow: `0 8px 26px ${activeColor}99`,
                display: 'grid',
                placeItems: 'center',
                fontFamily: FONT_DISPLAY,
                fontSize: 38,
                color: '#070A0F',
              }}
            >
              {isOn ? onBadge : offBadge}
            </div>
          </div>

          <div style={{ textAlign: 'left', flex: 1, minWidth: 0 }}>
            <div style={{ fontSize: 16, fontWeight: 800, color: '#00F5D4', opacity: isOn ? 1 : 0.42 }}>
              {onTag}
            </div>
            <div style={{ fontSize: 28, fontWeight: 800, lineHeight: 1.2, color: isOn ? '#FFFFFF' : '#64748B', wordBreak: 'break-word', marginTop: 4 }}>
              {onLabel}
            </div>
          </div>
        </div>

        {/* Strictly monotonic progression bar (zero overshoot, zero backward regression) */}
        {showMeter ? (
          <div style={{ width: '100%', maxWidth: 760 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
              <span style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, color: '#94A3B8', letterSpacing: '0.1em' }}>
                {meterLabel}
              </span>
              <span style={{ fontFamily: showPercent ? FONT_DISPLAY : FONT_MONO, fontSize: showPercent ? 28 : 16, fontWeight: 800, color: activeColor, letterSpacing: showPercent ? '0.02em' : '0.1em' }}>
                {showPercent ? `${meterPct}%` : (isOn ? onStateLabel : offStateLabel)}
              </span>
            </div>
            <div style={{ height: 14, borderRadius: 999, background: 'rgba(255,255,255,0.08)', overflow: 'hidden' }}>
              <div style={{ width: `${meterPct}%`, height: '100%', backgroundColor: activeColor, borderRadius: 999 }} />
            </div>
          </div>
        ) : null}
      </div>
    </DarkGridCanvas>
  );
};
