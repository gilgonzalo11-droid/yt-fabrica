import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_DISPLAY,
  FONT_MONO,
  type MotionSceneProps,
  asNodes,
  explicitStr,
  fitFontSize,
  resolveTransitionFrame,
  snappySpring,
} from './shared';

/**
 * Controlled Note / Checklist Terminal Card:
 * - Supports `mode: 'single_line'` (or automatic single-line rendering when 1 item is supplied)
 *   so narrations requiring ONE visible line NEVER force a 3-item checklist!
 * - Supports explicit `showCheckboxes`, `showButton`, `showStamp`, `typeAtFrame`, `stampAtFrame`,
 *   and `singleLineText` without leaking demo fallback items.
 */
export const ChecklistTerminalCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const tone = String(props?.tone ?? 'positive').toLowerCase();
  const rawMode = String(props?.mode ?? '').trim().toLowerCase();
  const rawFile = String(props?.filename ?? '').replace(/\.(?:md|txt|json|py|ts|tsx)$/i, '').replace(/[_-]+/g, ' ').trim();
  const filename = explicitStr(
    rawFile ? rawFile.toUpperCase() : undefined,
    tone === 'alert' ? 'SEÑAL DE ALERTA' : tone === 'rest' ? 'CIERRE DEL DÍA' : 'NOTA ACTIVA',
    false
  );
  const headline = explicitStr(title ?? props?.title, '', strictNoDemo);
  const defaultStamp =
    tone === 'alert'
      ? '[TRAMPA DETECTADA]'
      : tone === 'rest'
        ? '[DESCANSO REAL]'
        : tone === 'neutral'
          ? '[DATO VALIDADO]'
          : '[LISTO]';
  const stampTxt = explicitStr(props?.stamp, defaultStamp, false);
  const ctaLabel = explicitStr(
    props?.ctaLabel,
    tone === 'rest' ? 'CERRAR Y DESCANSAR' : tone === 'alert' ? 'CORTAR LA TRAMPA' : 'GUARDAR',
    false
  );
  const showButton = typeof props?.showButton === 'boolean' ? props.showButton : Boolean(ctaLabel);
  const showStamp = typeof props?.showStamp === 'boolean' ? props.showStamp : Boolean(stampTxt);

  const rawItems = asNodes(props, []).slice(0, 4);
  const singleLineText = explicitStr(
    props?.singleLineText ?? (rawItems.length === 1 ? rawItems[0].label : undefined),
    '',
    false
  );
  const isSingleLine =
    rawMode === 'single_line' ||
    rawMode === 'note' ||
    (rawMode !== 'checklist' && (Boolean(props?.singleLineText) || rawItems.length <= 1));
  const showCheckboxes =
    typeof props?.showCheckboxes === 'boolean' ? props.showCheckboxes : !isSingleLine;

  const singleFallback = singleLineText || rawItems[0]?.label || headline;
  const items = isSingleLine
    ? (singleFallback ? [{ step: 1, label: singleFallback, sublabel: rawItems[0]?.sublabel || explicitStr(props?.sublabel, '', false) }] : [])
    : rawItems;

  const typeStart = resolveTransitionFrame(
    props,
    ['typeAtFrame'],
    4,
    fps,
    durationInFrames,
    ['typeWord']
  );
  const typeBudget = Math.max(20, Math.min(64, Math.round((durationInFrames - typeStart) * 0.52)));
  const itemStride = Math.max(5, Math.floor(typeBudget / Math.max(1, items.length + 0.35)));
  const clickFrame = resolveTransitionFrame(
    props,
    ['stampAtFrame', 'transitionAtFrame'],
    Math.min(durationInFrames - 18, Math.max(typeStart + typeBudget + 8, Math.round(durationInFrames * 0.68))),
    fps,
    durationInFrames
  );
  const press = snappySpring(frame, fps, clickFrame);
  const btnScale = frame >= clickFrame && frame <= clickFrame + 10 ? 0.94 : 1.0;
  const stampP = snappySpring(frame, fps, Math.min(durationInFrames - 10, clickFrame + 6));

  const cursorStart = Math.max(typeStart + 8, clickFrame - 16);
  const cursorDx = interpolate(frame, [cursorStart, clickFrame, clickFrame + 14], [120, 0, 20], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const cursorDy = interpolate(frame, [cursorStart, clickFrame, clickFrame + 14], [55, 0, 16], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const cursorOpacity = interpolate(frame, [cursorStart, cursorStart + 6, clickFrame + 6, clickFrame + 16], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const singleLineFont = fitFontSize(items[0]?.label || ' ', 36, 860, 2, 24);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <div
        style={{
          height: '100%',
          padding: '84px 84px 268px',
          display: 'grid',
          placeItems: 'center',
          boxSizing: 'border-box',
        }}
      >
        <div
          style={{
            width: '100%',
            maxWidth: 1020,
            borderRadius: 24,
            background: '#0D131D',
            border: `1.5px solid ${themeColor}77`,
            boxShadow: '0 28px 80px rgba(0,0,0,0.72)',
            overflow: 'hidden',
            position: 'relative',
          }}
        >
          {/* Editor top bar */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '16px 26px',
              background: '#080B10',
              borderBottom: '1px solid rgba(255,255,255,0.10)',
            }}
          >
            <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
              <span style={{ color: '#94A3B8', fontSize: 18 }}>• • •</span>
              <span style={{ fontFamily: FONT_MONO, fontSize: 17, fontWeight: 700, color: '#E2E8F0', letterSpacing: '0.06em' }}>
                {filename}
              </span>
            </div>
            {headline ? (
              <span style={{ fontFamily: FONT_MONO, fontSize: 17, fontWeight: 800, color: themeColor, letterSpacing: '0.1em' }}>
                {headline}
              </span>
            ) : null}
          </div>

          {/* Body: Single-line rescue note OR structured multi-step checklist */}
          <div style={{ padding: isSingleLine ? '44px 40px 38px' : '28px 34px', display: 'flex', flexDirection: 'column', gap: 18 }}>
            {isSingleLine ? (
              (() => {
                const lineStr = items[0]?.label || '';
                const subStr = items[0]?.sublabel || '';
                const typeDur = Math.max(18, Math.min(54, typeBudget));
                const typedChars = Math.min(
                  lineStr.length,
                  Math.max(0, Math.ceil(((frame - typeStart) / typeDur) * lineStr.length))
                );
                const finished = typedChars >= lineStr.length;
                return (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
                    <div
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: 18,
                        padding: '28px 30px',
                        borderRadius: 18,
                        background: 'rgba(0, 245, 212, 0.06)',
                        border: `2px solid ${finished ? themeColor : themeColor + '66'}`,
                        boxShadow: finished ? `0 0 28px ${themeColor}22` : 'none',
                      }}
                    >
                      <span style={{ fontFamily: FONT_MONO, fontSize: 28, fontWeight: 800, color: themeColor, flexShrink: 0 }}>
                        &gt;
                      </span>
                      <div style={{ fontFamily: FONT_MONO, fontSize: singleLineFont, fontWeight: 700, color: '#FFFFFF', lineHeight: 1.35 }}>
                        {lineStr.slice(0, typedChars)}
                        {!finished && frame % 12 < 6 ? <span style={{ color: themeColor }}>|</span> : null}
                      </div>
                    </div>
                    {subStr ? (
                      <div style={{ fontSize: 20, color: '#94A3B8', paddingLeft: 8, lineHeight: 1.4 }}>
                        {subStr}
                      </div>
                    ) : null}
                  </div>
                );
              })()
            ) : (
              items.map((item, i) => {
                const startF = typeStart + i * itemStride;
                const lineStr = item.label;
                const typeFrames = Math.max(6, Math.min(16, itemStride + 2));
                const charsPerFrame = Math.max(2.2, lineStr.length / typeFrames);
                const typedChars = Math.min(
                  lineStr.length,
                  Math.max(0, Math.ceil((frame - startF) * charsPerFrame))
                );
                const checked = frame >= startF + typeFrames;
                return (
                  <div
                    key={i}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 18,
                      padding: '16px 20px',
                      borderRadius: 14,
                      background: 'rgba(255,255,255,0.03)',
                      border: `1px solid ${checked ? themeColor + '66' : 'rgba(255,255,255,0.08)'}`,
                    }}
                  >
                    {showCheckboxes ? (
                      <div
                        style={{
                          width: 34,
                          height: 34,
                          borderRadius: 9,
                          border: `2px solid ${themeColor}`,
                          background: checked ? themeColor : 'transparent',
                          display: 'grid',
                          placeItems: 'center',
                          fontWeight: 900,
                          color: '#070A0F',
                          fontSize: 20,
                          flexShrink: 0,
                        }}
                      >
                        {checked ? '✓' : ''}
                      </div>
                    ) : null}
                    <div style={{ fontFamily: FONT_MONO, fontSize: 24, color: '#FFFFFF' }}>
                      {lineStr.slice(0, typedChars)}
                      {typedChars < lineStr.length && frame % 12 < 6 ? (
                        <span style={{ color: themeColor }}>|</span>
                      ) : null}
                    </div>
                  </div>
                );
              })
            )}

            {/* Action button & stamp row cleanly separated (no overlap!) */}
            {(showButton || showStamp) ? (
              <div style={{ marginTop: 10, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 20 }}>
                {showButton && ctaLabel ? (
                  <div style={{ position: 'relative' }}>
                    <div
                      style={{
                        padding: '12px 28px',
                        borderRadius: 14,
                        background: press > 0.2 ? themeColor : `${themeColor}2A`,
                        border: `2px solid ${themeColor}`,
                        color: press > 0.2 ? '#070A0F' : '#FFFFFF',
                        fontWeight: 800,
                        fontSize: 20,
                        transform: `scale(${btnScale})`,
                      }}
                    >
                      {ctaLabel}
                    </div>

                    <svg
                      width="26"
                      height="26"
                      viewBox="0 0 24 24"
                      style={{
                        position: 'absolute',
                        right: -12,
                        bottom: -14,
                        opacity: cursorOpacity,
                        transform: `translate(${cursorDx}px, ${cursorDy}px)`,
                        pointerEvents: 'none',
                      }}
                    >
                      <path d="M4 2L20 11L12 13L10 21L4 2Z" fill="#FFFFFF" stroke="#070A0F" strokeWidth="2" />
                    </svg>
                  </div>
                ) : <div />}

                {showStamp && stampTxt ? (
                  <div
                    style={{
                      padding: '8px 20px',
                      borderRadius: 12,
                      border: `2.5px solid ${themeColor}`,
                      background: 'rgba(7,10,15,0.92)',
                      fontFamily: FONT_DISPLAY,
                      fontSize: 32,
                      color: themeColor,
                      opacity: Math.min(1, stampP),
                      transform: `rotate(-4deg) scale(${(1.25 - 0.25 * Math.min(1, stampP)).toFixed(3)})`,
                    }}
                  >
                    {stampTxt}
                  </div>
                ) : null}
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </DarkGridCanvas>
  );
};
