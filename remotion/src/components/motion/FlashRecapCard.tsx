import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_BEBAS,
  FONT_MONO,
  SafeAreaFrame,
  type MotionSceneProps,
  clampStr,
  fitFontSize,
} from './shared';
import { ImpactFlashOverlay } from '../ImpactFxOverlay';

const RECAP_ICONS = ['⚡', '🧠', '🎯', '🔄', '🛡️', '🚀'];

/**
 * Automated Flash Recap Montage ("Recap flash automático antes del cierre"):
 * Automatically reads the video's chapters array and fires a snappy ~1.5-second
 * visual summary per point (icon + big crisp title + counter 01/05 -> 05/05).
 */
export const FlashRecapCard: React.FC<MotionSceneProps> = ({
  themeColor,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const items = Array.isArray(props?.recapItems) && (props.recapItems as string[]).length > 0
    ? (props.recapItems as string[]).slice(0, 6)
    : ['Entendé el circuito', 'Cambiá la señal', 'Rediseñá el entorno', 'Micro-paso diario', 'Sostené tu identidad'];

  const perItemFrames = Math.max(24, Math.floor(durationInFrames / items.length));
  const curIdx = Math.min(items.length - 1, Math.floor(frame / perItemFrames));
  const localF = frame - curIdx * perItemFrames;
  const pop = spring({ frame: localF, fps, config: { damping: 11, stiffness: 230, mass: 0.65 } });

  const curTitle = clampStr(items[curIdx], `Punto ${curIdx + 1}`, 34).toUpperCase();
  const titleSize = fitFontSize(curTitle, 118, 1460, 2, 62);
  const colors = ['#FFD60A', '#00F5D4', '#9D4EDD', '#22C55E', '#38BDF8', '#FF4D6D'];
  const accent = colors[curIdx % colors.length];

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', alignItems: 'center', textAlign: 'center' }}>
        {/* Top Progress Dots */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <span style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, letterSpacing: '0.18em', color: accent }}>
            REPASO FLASH · 0{curIdx + 1} / 0{items.length}
          </span>
          <div style={{ display: 'flex', gap: 8 }}>
            {items.map((_, i) => (
              <div
                key={i}
                style={{
                  width: i === curIdx ? 42 : 14,
                  height: 8,
                  borderRadius: 99,
                  backgroundColor: i <= curIdx ? accent : 'rgba(255,255,255,0.18)',
                }}
              />
            ))}
          </div>
        </div>

        {/* Center High-Speed Flash Card */}
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            gap: 20,
            transform: `scale(${(0.84 + 0.16 * pop).toFixed(3)})`,
            opacity: pop,
          }}
        >
          <div
            style={{
              width: 116,
              height: 116,
              borderRadius: 30,
              background: `${accent}22`,
              border: `3px solid ${accent}`,
              boxShadow: `0 0 42px ${accent}44`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: 56,
            }}
          >
            {RECAP_ICONS[curIdx % RECAP_ICONS.length]}
          </div>

          <div
            style={{
              fontFamily: FONT_BEBAS,
              fontSize: titleSize,
              letterSpacing: '0.03em',
              lineHeight: 0.98,
              color: '#FFFFFF',
              textShadow: `0 14px 44px rgba(0,0,0,0.85), 0 0 28px ${accent}33`,
              maxWidth: 1460,
            }}
          >
            {curTitle}
          </div>
        </div>

        <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, color: '#94A3B8', letterSpacing: '0.16em' }}>
          TODO EL SISTEMA EN 10 SEGUNDOS
        </div>
      </SafeAreaFrame>
      <ImpactFlashOverlay triggerFrame={curIdx * perItemFrames} peakOpacity={0.12} />
    </DarkGridCanvas>
  );
};
