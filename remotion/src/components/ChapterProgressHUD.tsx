import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import type { ChapterMarker, HudStyle, SceneSegment, ThemeColor } from '../types/master';
import { FONT_DISPLAY, FONT_UI } from './motion/shared';

export interface ChapterProgressHUDProps {
  chapters?: ChapterMarker[];
  segments: SceneSegment[];
  hudStyle?: HudStyle;
}

export const ChapterProgressHUD: React.FC<ChapterProgressHUDProps> = ({
  chapters,
  segments,
  hudStyle = 'topbar',
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowSec = frame / Math.max(1, fps);

  const list = Array.isArray(chapters) ? chapters.filter((c) => c && c.label) : [];
  if (list.length < 2) return null;

  // Keep the first 14s visual hook and the final Outro 100% clean
  const lastContentEnd = list[list.length - 1].end_sec;
  if (nowSec < 14.0 || nowSec > lastContentEnd + 0.15) return null;

  const activeSeg = segments.find((s) => nowSec >= s.start_sec && nowSec <= s.end_sec + 0.05);
  if (
    activeSeg?.remotion_component === 'OutroEndScreen' ||
    activeSeg?.remotion_component === 'PaperHighlightCard' ||
    activeSeg?.remotion_component === 'CoverDepthTitle' ||
    activeSeg?.remotion_component === 'FreezeFrameAnnotation' ||
    activeSeg?.remotion_component === 'CheatSheetSummaryCard' ||
    activeSeg?.remotion_component === 'XRayLoupeCard' ||
    activeSeg?.remotion_component === 'FlashRecapCard' ||
    activeSeg?.letterbox ||
    activeSeg?.is_title_card
  ) {
    return null;
  }

  const themeColor: ThemeColor = activeSeg?.theme_color || '#00F5D4';
  const totalDur = Math.max(1, lastContentEnd);
  const pct = Math.min(100, Math.max(0, (nowSec / totalDur) * 100));

  let activeIdx = list.findIndex((c) => nowSec >= c.start_sec && nowSec < c.end_sec);
  if (activeIdx < 0) {
    activeIdx = nowSec >= list[list.length - 1].start_sec ? list.length - 1 : 0;
  }

  const opacity = interpolate(nowSec, [14.0, 15.0], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  // Variant 2: Minimalist Editorial Corner Counter (e.g. "02 / 06 · SURFEAR LA OLA")
  if (hudStyle === 'corner_counter') {
    const curLabel = list[activeIdx]?.label || '';
    const idxStr = String(activeIdx + 1).padStart(2, '0');
    const totStr = String(list.length).padStart(2, '0');
    const ringCirc = 2 * Math.PI * 14;
    return (
      <div
        style={{
          position: 'absolute',
          top: 20,
          right: 42,
          zIndex: 2200,
          pointerEvents: 'none',
          opacity,
          fontFamily: FONT_UI,
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            background: 'rgba(7, 10, 15, 0.76)',
            backdropFilter: 'blur(10px)',
            border: `1px solid ${themeColor}66`,
            borderRadius: 999,
            padding: '7px 18px 7px 12px',
            boxShadow: '0 10px 26px rgba(0,0,0,0.45)',
          }}
        >
          <svg width="34" height="34" viewBox="0 0 34 34">
            <circle cx="17" cy="17" r="14" fill="none" stroke="rgba(255,255,255,0.14)" strokeWidth="3" />
            <circle
              cx="17"
              cy="17"
              r="14"
              fill="none"
              stroke={themeColor}
              strokeWidth="3"
              strokeLinecap="round"
              strokeDasharray={ringCirc}
              strokeDashoffset={ringCirc * (1 - pct / 100)}
              transform="rotate(-90 17 17)"
            />
          </svg>
          <span style={{ fontFamily: FONT_DISPLAY, fontSize: 22, color: themeColor, letterSpacing: '0.06em' }}>
            {idxStr} / {totStr}
          </span>
          <span style={{ fontSize: 13.5, fontWeight: 800, color: '#FFFFFF', letterSpacing: '0.1em', textTransform: 'uppercase' }}>
            {curLabel}
          </span>
        </div>
      </div>
    );
  }

  // Variant 3: Razor-thin top edge progress line + compact centered chapter pill
  if (hudStyle === 'minimal_pill') {
    const curLabel = list[activeIdx]?.label || '';
    return (
      <div style={{ position: 'absolute', top: 0, left: 0, right: 0, zIndex: 2200, pointerEvents: 'none', opacity, fontFamily: FONT_UI }}>
        <div style={{ width: '100%', height: 4, background: 'rgba(255,255,255,0.10)' }}>
          <div style={{ width: `${pct.toFixed(2)}%`, height: '100%', background: themeColor, boxShadow: `0 0 12px ${themeColor}` }} />
        </div>
        <div style={{ display: 'flex', justifyContent: 'center', marginTop: 12 }}>
          <div
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 8,
              background: 'rgba(7,10,15,0.72)',
              backdropFilter: 'blur(8px)',
              border: '1px solid rgba(255,255,255,0.12)',
              borderRadius: 999,
              padding: '5px 16px',
            }}
          >
            <span style={{ width: 7, height: 7, borderRadius: 4, background: themeColor, boxShadow: `0 0 8px ${themeColor}` }} />
            <span style={{ fontSize: 13, fontWeight: 800, color: '#FFFFFF', letterSpacing: '0.12em', textTransform: 'uppercase' }}>
              {curLabel}
            </span>
          </div>
        </div>
      </div>
    );
  }

  // Variant 1 (default): Full top milestone bar
  const visibleChapters = list.slice(0, 10);

  return (
    <div
      style={{
        position: 'absolute',
        top: 16,
        left: 48,
        right: 48,
        zIndex: 2200,
        pointerEvents: 'none',
        opacity,
        fontFamily: FONT_UI,
      }}
    >
      <div
        style={{
          background: 'rgba(7, 10, 15, 0.68)',
          backdropFilter: 'blur(10px)',
          WebkitBackdropFilter: 'blur(10px)',
          border: '1px solid rgba(255, 255, 255, 0.10)',
          borderRadius: 12,
          padding: '7px 18px 9px',
          boxShadow: '0 10px 28px rgba(0, 0, 0, 0.45)',
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 10,
            marginBottom: 6,
          }}
        >
          {visibleChapters.map((ch, idx) => {
            const isCurrent = idx === activeIdx;
            const isDone = idx < activeIdx;
            return (
              <div
                key={`${idx}-${ch.label}`}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 6,
                  minWidth: 0,
                  flex: 1,
                  justifyContent: idx === 0 ? 'flex-start' : idx === visibleChapters.length - 1 ? 'flex-end' : 'center',
                }}
              >
                <span
                  style={{
                    width: isCurrent ? 8 : 6,
                    height: isCurrent ? 8 : 6,
                    borderRadius: 4,
                    flexShrink: 0,
                    backgroundColor: isCurrent ? themeColor : isDone ? `${themeColor}AA` : 'rgba(255,255,255,0.22)',
                    boxShadow: isCurrent ? `0 0 10px ${themeColor}` : 'none',
                  }}
                />
                <span
                  style={{
                    fontSize: 12.5,
                    fontWeight: isCurrent ? 800 : 600,
                    letterSpacing: '0.08em',
                    textTransform: 'uppercase',
                    color: isCurrent ? '#FFFFFF' : isDone ? '#CBD5E1' : '#64748B',
                    whiteSpace: 'nowrap',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                  }}
                >
                  {ch.label}
                </span>
              </div>
            );
          })}
        </div>

        {/* Continuous thin glowing progress line */}
        <div
          style={{
            width: '100%',
            height: 3,
            borderRadius: 3,
            backgroundColor: 'rgba(255, 255, 255, 0.10)',
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              width: `${pct.toFixed(2)}%`,
              height: '100%',
              borderRadius: 3,
              backgroundColor: themeColor,
              boxShadow: `0 0 12px ${themeColor}`,
            }}
          />
        </div>
      </div>
    </div>
  );
};
