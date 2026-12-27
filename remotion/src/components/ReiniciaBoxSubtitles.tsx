import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import '@fontsource/poppins/600.css';
import '@fontsource/poppins/800.css';
import { FONT_BEBAS, useThemeSpec } from './motion/shared';
import { CaptionLayer, EmphasisLayer } from '../motion-system/KineticCaptionSystem';
import { normalizeSegmentsToCaptionWords } from '../motion-system/captionEngine';
import type { CaptionConfig, CaptionPresetId, EmphasisCue } from '../motion-system/types';
import type { SceneSegment, ThemeColor, WordTimestamp } from '../types/master';

const CONNECTORS_LOWER = new Set([
  'a', 'al', 'con', 'contra', 'de', 'del', 'desde', 'en', 'entre', 'hacia', 'hasta',
  'para', 'por', 'según', 'sin', 'sobre', 'tras', 'y', 'o', 'u', 'ni', 'pero', 'sino',
  'que', 'el', 'la', 'los', 'las', 'un', 'una', 'unos', 'unas', 'lo', 'le', 'les',
  'me', 'te', 'se', 'nos', 'tu', 'tus', 'su', 'sus', 'mi', 'mis', 'vos', 'es', 'son',
]);

const KEEP_UPPER = new Set(['PM', 'AM', 'IQ', 'TDAH', 'ADHD', 'REM', 'ADN', 'SNC']);

const cleanWordCase = (raw: string, isChunkStart: boolean): string => {
  let trimmed = String(raw || '').trim();
  if (!trimmed) return '';
  trimmed = trimmed.replace(/^(un|una|el|la|los|las|al|del)(NO|SI|SÍ)([.,;:!?]*)$/, '$1$3');
  trimmed = trimmed.replace(/^cree[eé]s([.,;:!?]*)$/i, (m, p) => (m[0] === m[0].toUpperCase() ? `Creés${p}` : `creés${p}`));
  const core = trimmed.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, '');
  if (!core) return trimmed;
  if (KEEP_UPPER.has(core.toUpperCase()) || /\d/.test(core)) return trimmed;
  const isAllCaps = trimmed === trimmed.toUpperCase() && trimmed !== trimmed.toLowerCase();
  if (isAllCaps) {
    const low = trimmed.toLowerCase();
    if (CONNECTORS_LOWER.has(core.toLowerCase()) && !isChunkStart) return low;
    return isChunkStart ? low.charAt(0).toUpperCase() + low.slice(1) : low;
  }
  return trimmed;
};

const synthesizeSegmentWords = (seg: SceneSegment): WordTimestamp[] => {
  if (Array.isArray(seg.word_timestamps) && seg.word_timestamps.length > 0) {
    return seg.word_timestamps;
  }
  const words = String(seg.spoken_text || '').trim().split(/\s+/).filter(Boolean);
  if (words.length === 0) return [];
  const totalSec = Math.max(0.2, seg.end_sec - seg.start_sec);
  const charsTotal = words.reduce((a, w) => a + Math.max(2, w.length), 0) || 1;
  let cursor = seg.start_sec;
  return words.map((w, idx) => {
    const dur = totalSec * (Math.max(2, w.length) / charsTotal);
    const s = cursor;
    const e = idx === words.length - 1 ? seg.end_sec : Math.min(seg.end_sec, s + dur);
    cursor = e;
    return { text: w, start_sec: s, end_sec: Math.max(s + 0.04, e) };
  });
};

const KeywordMicroIcon: React.FC<{ word: string; color: string }> = ({ word, color }) => {
  const low = word.toLowerCase().replace(/[^a-záéíóúüñ0-9]/g, '');
  if (!low || low.length < 4) return null;
  if (/^(?:cerebro|mente|mental|neurona|corteza|ganglios)$/.test(low)) {
    return (
      <svg width="26" height="26" viewBox="0 0 24 24" fill="none" style={{ marginRight: 6, flexShrink: 0 }}>
        <path d="M9 4a3 3 0 0 0-3 3v1a2.5 2.5 0 0 0-1 4.7V14a3 3 0 0 0 3 3h1V4H9Zm6 0h-1v13h1a3 3 0 0 0 3-3v-1.3a2.5 2.5 0 0 0-1-4.7V7a3 3 0 0 0-3-3Z" stroke={color} strokeWidth="2" />
      </svg>
    );
  }
  if (/^(?:minuto|minutos|tiempo|hora|horas|reloj|segundos)$/.test(low)) {
    return (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" style={{ marginRight: 6, flexShrink: 0 }}>
        <circle cx="12" cy="12" r="8.5" stroke={color} strokeWidth="2.2" />
        <path d="M12 7.5V12l3 2" stroke={color} strokeWidth="2.2" strokeLinecap="round" />
      </svg>
    );
  }
  if (/^(?:energ[íi]a|impulso|dopamina|disciplina|fuerza|acci[óo]n)$/.test(low)) {
    return (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" style={{ marginRight: 5, flexShrink: 0 }}>
        <path d="M13 2L4.5 13.5H11L10 22L19.5 10.5H13L13 2Z" stroke={color} strokeWidth="2.1" strokeLinejoin="round" />
      </svg>
    );
  }
  if (/^(?:trampa|bloqueo|candado|freno|adicci[óo]n|excusa|miedo)$/.test(low)) {
    return (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" style={{ marginRight: 5, flexShrink: 0 }}>
        <rect x="5" y="11" width="14" height="9.5" rx="2.5" stroke={color} strokeWidth="2.1" />
        <path d="M8.5 11V8a3.5 3.5 0 1 1 7 0v3" stroke={color} strokeWidth="2.1" />
      </svg>
    );
  }
  if (/^(?:foco|objetivo|meta|camino|sendero|h[áa]bitos?|identidad)$/.test(low)) {
    return (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" style={{ marginRight: 5, flexShrink: 0 }}>
        <circle cx="12" cy="12" r="8.5" stroke={color} strokeWidth="2" />
        <circle cx="12" cy="12" r="3.5" fill={color} />
      </svg>
    );
  }
  return null;
};

export interface ReiniciaBoxSubtitlesProps {
  segments: SceneSegment[];
  maxWordsPerLine?: number;
  captionConfig?: Partial<CaptionConfig>;
  emphasisCues?: EmphasisCue[];
}

const ADVANCED_PRESETS = new Set<string>([
  'clean',
  'karaoke',
  'word_pop',
  'kinetic',
  'impact',
  'color_emphasis',
  'letter_by_letter',
  'stacked',
  'character_dialogue',
  'minimal_cinematic',
  'highlight_box',
  'dynamic_phrase',
]);

/**
 * Pure state resolver separating subtitle suppression from EmphasisLayer / kinetic cues (P1.2.2 V1).
 * Exported so automated tests and runtime share the exact same single source of truth.
 */
export const resolveSubtitleAndEmphasisState = (
  activeSeg: SceneSegment | null,
  captionConfig?: Partial<CaptionConfig>
) => {
  if (!activeSeg) {
    return {
      renderCaptions: false,
      suppressCaptions: true,
      showEmphasis: false,
      isStaticScene: false,
      isCheatSheetScene: false,
      effectivePreset: undefined as CaptionPresetId | undefined,
      mergedCfg: {} as Partial<CaptionConfig>,
      cornerTopOffset: 118,
      cornerRightOffset: 86,
    };
  }
  const hasSpokenWords =
    (Array.isArray(activeSeg.word_timestamps) && activeSeg.word_timestamps.length > 0) ||
    String(activeSeg.spoken_text || '').trim().split(/\s+/).filter(Boolean).length > 0;
  const suppressCaptions =
    activeSeg.remotion_component === 'KineticPunchline' ||
    (activeSeg.remotion_component === 'OutroEndScreen' && !hasSpokenWords);
  const isStaticScene = String(activeSeg.visual_intensity || '').toLowerCase() === 'static';
  const isCheatSheetScene = activeSeg.remotion_component === 'CheatSheetSummaryCard';

  const segPreset = activeSeg.caption_config?.preset || activeSeg.subtitle_style;
  const isUniform = Boolean(captionConfig?.uniform);
  const effectivePreset =
    isUniform && captionConfig?.preset && segPreset !== 'character_dialogue'
      ? captionConfig.preset
      : (segPreset && ADVANCED_PRESETS.has(segPreset) ? (segPreset as CaptionPresetId) : undefined) ||
        captionConfig?.preset;

  const mergedCfg: Partial<CaptionConfig> = {
    ...(captionConfig || {}),
    ...(activeSeg.caption_config || {}),
    ...(effectivePreset ? { preset: effectivePreset } : {}),
    ...(isUniform && captionConfig?.accentColor && segPreset !== 'character_dialogue'
      ? { accentColor: captionConfig.accentColor }
      : {}),
    ...(captionConfig?.singleNarratorMode !== undefined
      ? { singleNarratorMode: captionConfig.singleNarratorMode }
      : {}),
    offsetY: activeSeg.letterbox
      ? Math.max(110, captionConfig?.offsetY ?? 110)
      : isCheatSheetScene
        ? 40
        : (captionConfig?.offsetY ?? 56),
  };

  const showEmphasis = (mergedCfg.emphasisLayerEnabled ?? true) && !isStaticScene;
  return {
    renderCaptions: !suppressCaptions,
    suppressCaptions,
    showEmphasis,
    isStaticScene,
    isCheatSheetScene,
    effectivePreset,
    mergedCfg,
    cornerTopOffset: isCheatSheetScene ? 72 : 118,
    cornerRightOffset: isCheatSheetScene ? 84 : 86,
  };
};

/**
 * Multi-personality subtitle system driven by segment.subtitle_style and optional CaptionConfig:
 * - Supports all 12 Motion Design Caption Presets + dual CaptionLayer / EmphasisLayer
 * - Retains full backwards compatibility with legacy 'stamp', 'floating_doc', 'live_underline'
 */
export const ReiniciaBoxSubtitles: React.FC<ReiniciaBoxSubtitlesProps> = ({
  segments,
  maxWordsPerLine = 4,
  captionConfig,
  emphasisCues,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();
  const nowSec = frame / Math.max(1, fps);

  const normalizedWords = React.useMemo(
    () => normalizeSegmentsToCaptionWords(segments, captionConfig?.highlightedWords),
    [segments, captionConfig?.highlightedWords]
  );

  const activeSeg = React.useMemo(() => {
    for (const s of segments) {
      if (nowSec >= s.start_sec && nowSec <= s.end_sec + 0.05) {
        return s;
      }
    }
    return null;
  }, [segments, nowSec]);

  if (!activeSeg) {
    return null;
  }

  // P1.2.2 (V1): Separate subtitle suppression (to avoid duplicating KineticPunchline / OutroEndScreen text)
  // from EmphasisLayer / kinetic_typography_cues rendering, while preserving static-scene restraint.
  const state = resolveSubtitleAndEmphasisState(activeSeg, captionConfig);
  const {
    suppressCaptions,
    isCheatSheetScene,
    effectivePreset,
    mergedCfg,
    showEmphasis,
    cornerTopOffset,
    cornerRightOffset,
  } = state;
  const segPreset = activeSeg.caption_config?.preset || activeSeg.subtitle_style;

  const emphasisNode = showEmphasis ? (
    <EmphasisLayer
      cues={emphasisCues || []}
      enabled={showEmphasis}
      intensity={mergedCfg.intensity ?? 1}
      cornerTopOffset={cornerTopOffset}
      cornerRightOffset={cornerRightOffset}
    />
  ) : null;

  if (suppressCaptions) {
    return emphasisNode;
  }

  if (effectivePreset && (captionConfig || activeSeg.caption_config || (segPreset && segPreset !== 'karaoke'))) {
    return (
      <>
        {emphasisNode}
        <CaptionLayer
          words={normalizedWords}
          config={mergedCfg}
          accentColorOverride={mergedCfg.accentColor || activeSeg.theme_color || '#00F5D4'}
        />
      </>
    );
  }

  const words = synthesizeSegmentWords(activeSeg);
  if (words.length === 0) return emphasisNode;

  let activeIdx = words.findIndex((w) => nowSec >= w.start_sec && nowSec <= w.end_sec);
  if (activeIdx < 0) {
    for (let i = words.length - 1; i >= 0; i--) {
      if (nowSec >= words[i].start_sec) {
        activeIdx = i;
        break;
      }
    }
  }
  if (activeIdx < 0) activeIdx = 0;

  const themeColor: ThemeColor = activeSeg.theme_color || '#00F5D4';
  const styleMode = activeSeg.subtitle_style || 'karaoke';

  // MODE 1: STAMP / IMPACT (1 giant tilted word centered for 2-4s punchlines)
  if (styleMode === 'stamp') {
    const activeW = words[activeIdx];
    const wordText = cleanWordCase(activeW?.text || '', true).toUpperCase();
    const wordStartFrame = Math.round((activeW?.start_sec || 0) * fps);
    const localF = Math.max(0, frame - wordStartFrame);
    const pop = spring({
      frame: localF,
      fps,
      config: { damping: 12, stiffness: 240, mass: 0.6 },
    });
    const tilts = [-2.2, 1.8, -1.4, 2.3, -1.9, 1.2];
    const rot = tilts[activeIdx % tilts.length];
    return (
      <>
        {emphasisNode}
        <div
          style={{
            position: 'absolute',
            left: 120,
            right: 120,
            bottom: 185,
            display: 'flex',
            justifyContent: 'center',
            pointerEvents: 'none',
            zIndex: 2550,
          }}
        >
          <div
            style={{
              fontFamily: FONT_BEBAS,
              fontSize: wordText.length > 10 ? 96 : 118,
              letterSpacing: '0.04em',
              color: '#FFFFFF',
              padding: '10px 38px',
              borderRadius: 18,
              background: 'rgba(7, 10, 15, 0.84)',
              border: `3px solid ${themeColor}`,
              boxShadow: `0 22px 54px rgba(0, 0, 0, 0.72), 0 0 36px ${themeColor}44`,
              textShadow: `0 6px 24px rgba(0,0,0,0.85)`,
              transform: `rotate(${rot}deg) scale(${(0.76 + 0.24 * pop).toFixed(3)})`,
              opacity: pop,
            }}
          >
            {wordText}
          </div>
        </div>
      </>
    );
  }

  // MODE 2: FLOATING_DOC (Compact documentary glass box in corner opposite character framing)
  if (styleMode === 'floating_doc') {
    const chunkSize = 6;
    const blockStart = Math.floor(activeIdx / chunkSize) * chunkSize;
    const visibleWords = words.slice(blockStart, blockStart + chunkSize);
    const alignLeft = activeSeg.visual_mode === 'EDITORIAL_60_40' || activeSeg.character_active === 'EL_MANANA';
    return (
      <>
        {emphasisNode}
        <div
          style={{
            position: 'absolute',
            bottom: activeSeg.letterbox ? 132 : 96,
            ...(alignLeft ? { left: 76 } : { right: 76 }),
            maxWidth: 740,
            pointerEvents: 'none',
            zIndex: 2500,
          }}
        >
          <div
            style={{
              background: 'rgba(10, 14, 22, 0.90)',
              border: '1.5px solid rgba(255,255,255,0.16)',
              borderLeft: `4px solid ${themeColor}`,
              borderRadius: 14,
              padding: '14px 22px',
              boxShadow: '0 16px 36px rgba(0,0,0,0.52)',
              display: 'flex',
              flexWrap: 'wrap',
              columnGap: 10,
              rowGap: 4,
            }}
          >
            {visibleWords.map((w, idx) => {
              const globalIdx = blockStart + idx;
              const isPastOrNow = globalIdx <= activeIdx;
              const isActive = globalIdx === activeIdx;
              const displayWord = cleanWordCase(w.text, globalIdx === 0 || idx === 0);
              return (
                <span
                  key={`${activeSeg.scene_id}-doc-${globalIdx}`}
                  style={{
                    fontFamily: theme.bodyFont,
                    fontSize: 32,
                    fontWeight: isActive ? 700 : 500,
                    color: isActive ? '#FFFFFF' : isPastOrNow ? '#E2E8F0' : 'rgba(226, 232, 240, 0.48)',
                    lineHeight: 1.3,
                  }}
                >
                  {displayWord}
                </span>
              );
            })}
          </div>
        </div>
      </>
    );
  }

  // MODE 3: LIVE_UNDERLINE (Fixed 5-7 word phrase with progressive colored underline under each word)
  if (styleMode === 'live_underline') {
    const chunkSize = 6;
    const blockStart = Math.floor(activeIdx / chunkSize) * chunkSize;
    const visibleWords = words.slice(blockStart, blockStart + chunkSize);
    return (
      <>
        {emphasisNode}
        <div
          style={{
            position: 'absolute',
            bottom: activeSeg.letterbox ? 128 : isCheatSheetScene ? 44 : 104,
            left: 110,
            right: 110,
            display: 'flex',
            justifyContent: 'center',
            pointerEvents: 'none',
            zIndex: 2500,
          }}
        >
          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              justifyContent: 'center',
              alignItems: 'center',
              columnGap: 16,
              rowGap: 10,
              background: 'rgba(7, 10, 15, 0.88)',
              borderRadius: 16,
              padding: '14px 32px 18px',
              border: '1.5px solid rgba(255,255,255,0.14)',
              maxWidth: 1460,
            }}
          >
            {visibleWords.map((w, idx) => {
              const globalIdx = blockStart + idx;
              const isSpoken = globalIdx < activeIdx;
              const isActive = globalIdx === activeIdx;
              const wDur = Math.max(0.08, (w.end_sec || 0) - (w.start_sec || 0));
              const liveFill = isSpoken
                ? 100
                : isActive
                  ? interpolate(nowSec, [w.start_sec, w.start_sec + wDur], [15, 100], {
                      extrapolateLeft: 'clamp',
                      extrapolateRight: 'clamp',
                    })
                  : 0;
              const displayWord = cleanWordCase(w.text, globalIdx === 0 || idx === 0);
              return (
                <span
                  key={`${activeSeg.scene_id}-ul-${globalIdx}`}
                  style={{
                    position: 'relative',
                    display: 'inline-block',
                    fontFamily: theme.bodyFont,
                    fontSize: 42,
                    fontWeight: isActive || isSpoken ? 700 : 500,
                    color: isActive || isSpoken ? '#FFFFFF' : 'rgba(226,232,240,0.58)',
                    paddingBottom: 6,
                    textShadow: '0 2px 10px rgba(0,0,0,0.75)',
                  }}
                >
                  {displayWord}
                  <span
                    style={{
                      position: 'absolute',
                      left: 0,
                      bottom: 0,
                      height: 4,
                      width: `${liveFill.toFixed(1)}%`,
                      borderRadius: 4,
                      backgroundColor: themeColor,
                      boxShadow: liveFill > 5 ? `0 0 10px ${themeColor}` : 'none',
                    }}
                  />
                </span>
              );
            })}
          </div>
        </div>
      </>
    );
  }

  // MODE 4 (DEFAULT): KARAOKE PILL WITH INLINE MICRO-ICONS
  const chunkSize = Math.max(3, Math.min(5, maxWordsPerLine));
  const blockStart = Math.floor(activeIdx / chunkSize) * chunkSize;
  const visibleWords = words.slice(blockStart, blockStart + chunkSize);

  return (
    <>
      {emphasisNode}
      <div
        style={{
          position: 'absolute',
          bottom: activeSeg.letterbox ? 128 : isCheatSheetScene ? 44 : 108,
          left: 96,
          right: 96,
          display: 'flex',
          justifyContent: 'center',
          pointerEvents: 'none',
          zIndex: 2500,
        }}
      >
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            justifyContent: 'center',
            alignItems: 'center',
            columnGap: '14px',
            rowGap: '6px',
            background: 'rgba(7, 10, 15, 0.88)',
            border: '1.5px solid rgba(255, 255, 255, 0.14)',
            borderRadius: 18,
            padding: '12px 28px',
            boxShadow: '0 16px 38px rgba(0, 0, 0, 0.52)',
            maxWidth: 1460,
          }}
        >
          {visibleWords.map((w, idx) => {
            const globalIdx = blockStart + idx;
            const isActive = globalIdx === activeIdx || Boolean(w.is_keyword && globalIdx === activeIdx);
            const displayWord = cleanWordCase(w.text, globalIdx === 0 || idx === 0);
            return (
              <span
                key={`${activeSeg.scene_id}-${globalIdx}`}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  fontFamily: "'Poppins', 'Segoe UI', system-ui, sans-serif",
                  fontSize: 46,
                  fontWeight: isActive ? 800 : 600,
                  lineHeight: 1.2,
                  color: isActive ? '#FFFFFF' : '#E2E8F0',
                  padding: '2px 12px',
                  borderRadius: 10,
                  backgroundColor: isActive ? `${themeColor}30` : 'transparent',
                  border: isActive ? `2px solid ${themeColor}` : '2px solid transparent',
                  textShadow: '0 2px 10px rgba(0, 0, 0, 0.75)',
                  whiteSpace: 'nowrap',
                }}
              >
                {isActive ? <KeywordMicroIcon word={displayWord} color={themeColor} /> : null}
                {displayWord}
              </span>
            );
          })}
        </div>
      </div>
    </>
  );
};
