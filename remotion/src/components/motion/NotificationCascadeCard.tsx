import React from 'react';
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  type MotionSceneProps,
  asNodes,
  explicitStr,
  resolveTransitionFrame,
  usePacingConfig,
  useThemeSpec,
} from './shared';

interface NotificationItem {
  app: string;
  msg: string;
  time?: string;
  color?: string;
}

const ACCENT_PALETTE = ['#FF4D6D', '#FFD400', '#9D4EDD', '#38BDF8', '#00F5D4'];

const parseNotifications = (
  props: Record<string, unknown> | undefined,
  strictNoDemo: boolean
): NotificationItem[] => {
  const raw = props?.notifications ?? props?.bubbles;
  if (Array.isArray(raw) && raw.length > 0) {
    return raw
      .slice(0, 5)
      .map((item, idx): NotificationItem | null => {
        if (typeof item === 'string') {
          const msg = item.trim();
          return msg
            ? {
                app: idx === 0 ? 'MENSAJE' : idx === 1 ? 'ALERTA' : 'SEÑAL',
                msg,
                time: '',
                color: ACCENT_PALETTE[idx % ACCENT_PALETTE.length],
              }
            : null;
        }
        if (item && typeof item === 'object') {
          const obj = item as Record<string, unknown>;
          const msg = String(obj.msg ?? obj.label ?? obj.text ?? '').trim();
          return msg
            ? {
                app: String(obj.app ?? obj.tag ?? `AVISO ${idx + 1}`).trim(),
                msg,
                time: String(obj.time ?? '').trim(),
                color: String(obj.color ?? ACCENT_PALETTE[idx % ACCENT_PALETTE.length]),
              }
            : null;
        }
        return null;
      })
      .filter((x): x is NotificationItem => x !== null);
  }
  const nodes = asNodes(props, []);
  if (nodes.length > 0) {
    return nodes.slice(0, 4).map((n, idx) => ({
      app: String(n.step ? `AVISO ${n.step}` : `AVISO ${idx + 1}`),
      msg: n.label,
      time: n.sublabel ? '' : 'ahora',
      color: ACCENT_PALETTE[idx % ACCENT_PALETTE.length],
    }));
  }
  if (strictNoDemo) {
    return [];
  }
  return [
    { app: 'AVISO', msg: 'Interrupción entrante', time: 'ahora', color: '#FFD400' },
  ];
};

/**
 * Controlled Distraction Notification Cascade:
 * Supports explicit semantic modes so distraction scenes NEVER auto-transition into
 * "MENTE LIBRE" unless `mode === 'clear'` or `autoClear === true` is explicitly directed.
 */
export const NotificationCascadeCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useThemeSpec();
  const { springConfig } = usePacingConfig();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const rawMode = String(props?.mode ?? props?.state ?? '').trim().toLowerCase();
  const autoClear =
    typeof props?.autoClear === 'boolean'
      ? props.autoClear
      : rawMode === 'clear' || rawMode === 'resolved';
  const showClearButton =
    typeof props?.showClearButton === 'boolean' ? props.showClearButton : autoClear;

  const bubbles = parseNotifications(props, strictNoDemo);
  const nodes = asNodes(props, []);
  const headline = explicitStr(title ?? props?.title, '', strictNoDemo);
  const subcopy = explicitStr(
    props?.sublabel ?? nodes[0]?.sublabel ?? (bubbles.length === 0 ? nodes[0]?.label : ''),
    '',
    strictNoDemo
  );
  const statusLabel = explicitStr(
    props?.statusLabel,
    strictNoDemo ? '' : bubbles.length === 1
      ? '● INTERRUPCIÓN ACTIVA'
      : `● ${bubbles.length || 1} INTERRUPCIONES ACTIVAS`,
    false
  );
  const clearButtonLabel = explicitStr(props?.clearButtonLabel, '✕ LIMPIAR TODO', false);
  const resolvedBadge = explicitStr(props?.resolvedBadge, '✓ ESPACIO DESPEJADO', strictNoDemo);

  const clearFrame = resolveTransitionFrame(
    props,
    ['clearAtFrame', 'transitionAtFrame'],
    Math.max(46, Math.round(durationInFrames * 0.58)),
    fps,
    durationInFrames
  );
  const sweepP = autoClear
    ? interpolate(frame, [clearFrame, clearFrame + 18], [0, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: Easing.in(Easing.cubic),
      })
    : 0;
  const calmP = autoClear
    ? interpolate(frame, [clearFrame + 14, clearFrame + 30], [0, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 0;
  const btnScale = autoClear && frame >= clearFrame - 6 && frame <= clearFrame + 4 ? 0.9 : 1;

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: '84px 140px 268px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          position: 'relative',
          gap: 24,
        }}
      >
        {sweepP < 0.99 ? (
          <div
            style={{
              width: 920,
              display: 'flex',
              flexDirection: 'column',
              gap: 16,
              transform: `translateX(${(sweepP * 1280).toFixed(1)}px)`,
              opacity: 1 - sweepP,
            }}
          >
            {headline ? (
              <div
                style={{
                  fontFamily: theme.displayFont,
                  fontSize: 52,
                  fontWeight: 800,
                  color: '#FFFFFF',
                  lineHeight: 1.08,
                  marginBottom: 4,
                }}
              >
                {headline}
              </div>
            ) : null}

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
              {statusLabel ? (
                <span style={{ fontFamily: FONT_MONO, fontSize: 18, fontWeight: 700, letterSpacing: '0.14em', color: '#FFD400' }}>
                  {statusLabel}
                </span>
              ) : <span />}
              {showClearButton && clearButtonLabel ? (
                <div
                  style={{
                    padding: '9px 22px',
                    borderRadius: 999,
                    background: autoClear && frame >= clearFrame - 10 ? '#00F5D4' : 'rgba(255,255,255,0.12)',
                    color: autoClear && frame >= clearFrame - 10 ? '#070A0F' : '#FFFFFF',
                    fontFamily: FONT_MONO,
                    fontSize: 16,
                    fontWeight: 800,
                    letterSpacing: '0.14em',
                    transform: `scale(${btnScale})`,
                    boxShadow: autoClear && frame >= clearFrame - 10 ? '0 0 26px rgba(0,245,212,0.75)' : 'none',
                  }}
                >
                  {clearButtonLabel}
                </div>
              ) : null}
            </div>

            {bubbles.map((b, idx) => {
              const p = spring({ frame: Math.max(0, frame - (4 + idx * 10)), fps, config: springConfig });
              const c = b.color || themeColor;
              return (
                <div
                  key={idx}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 18,
                    padding: '20px 26px',
                    borderRadius: 20,
                    background: 'rgba(15, 22, 34, 0.94)',
                    border: `1.5px solid ${c}77`,
                    boxShadow: '0 14px 34px rgba(0,0,0,0.55)',
                    opacity: p,
                    transform: `translateY(${((1 - p) * -22).toFixed(1)}px)`,
                  }}
                >
                  <div style={{ width: 14, height: 14, borderRadius: 99, backgroundColor: c, flexShrink: 0 }} />
                  <div style={{ flex: 1 }}>
                    <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: c, letterSpacing: '0.12em' }}>
                      {b.app}
                    </div>
                    <div style={{ fontSize: 24, fontWeight: 700, color: '#FFFFFF', marginTop: 4, lineHeight: 1.3 }}>
                      {b.msg}
                    </div>
                  </div>
                  {b.time ? (
                    <div style={{ fontFamily: FONT_MONO, fontSize: 16, color: '#CBD5E1' }}>{b.time}</div>
                  ) : null}
                </div>
              );
            })}

            {subcopy ? (
              <div style={{ fontSize: 22, color: '#CBD5E1', marginTop: 6, lineHeight: 1.4 }}>
                {subcopy}
              </div>
            ) : null}
          </div>
        ) : null}

        {autoClear && calmP > 0.01 ? (
          <div
            style={{
              position: 'absolute',
              inset: 0,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '0 160px 140px',
              textAlign: 'center',
              opacity: calmP,
              transform: `scale(${(0.94 + 0.06 * calmP).toFixed(3)})`,
            }}
          >
            {resolvedBadge ? (
              <span
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 16,
                  fontWeight: 700,
                  letterSpacing: '0.2em',
                  color: '#00F5D4',
                  padding: '7px 20px',
                  borderRadius: 999,
                  border: '1.5px solid rgba(0,245,212,0.55)',
                  background: 'rgba(0,245,212,0.12)',
                  marginBottom: 22,
                }}
              >
                {resolvedBadge}
              </span>
            ) : null}
            {headline ? (
              <div style={{ fontFamily: theme.displayFont, fontSize: 64, fontWeight: 800, color: '#FFFFFF', lineHeight: 1.06, marginBottom: 16 }}>
                {headline}
              </div>
            ) : null}
            {subcopy ? (
              <div style={{ fontSize: 26, color: '#CBD5E1', maxWidth: 920, lineHeight: 1.42 }}>
                {subcopy}
              </div>
            ) : null}
          </div>
        ) : null}
      </div>
    </DarkGridCanvas>
  );
};
