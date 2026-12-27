import React from 'react';
import {fitFontSize} from '../components/motion/shared';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { computeTextAnimation, frameToMs, msToFrame } from './animations';
import { buildCaptionPages } from './captionEngine';
import {
  REINICIA_BRAND_PALETTE,
  mergeCaptionConfig,
  resolveFontFamily,
} from './presets';
import type {
  CaptionConfig,
  CaptionPage,
  EmphasisCue,
  NormalizedCaptionWord,
  TextAnimationKind,
} from './types';

const SPEAKER_META: Record<string, { label: string; color: string }> = {
  EL_AHORA: { label: 'EL AHORA / AYER', color: REINICIA_BRAND_PALETTE.EL_AHORA },
  EL_MANANA: { label: 'EL MAÑANA', color: REINICIA_BRAND_PALETTE.EL_MANANA },
  EL_HOY: { label: 'EL HOY', color: REINICIA_BRAND_PALETTE.EL_HOY },
};

const renderStyledWordText = (
  text: string,
  options: {
    highlightLetterIndex?: number;
    highlightLetterColor?: string;
    letterByLetter?: boolean;
    typewriterRatio?: number;
    localFrame: number;
    fps: number;
    intensity: number;
    animationsEnabled: boolean;
  }
): React.ReactNode => {
  const chars = Array.from(text);
  if (options.typewriterRatio !== undefined) {
    const visible = Math.max(1, Math.ceil(chars.length * options.typewriterRatio));
    return chars.slice(0, visible).join('');
  }
  if (options.letterByLetter && options.animationsEnabled) {
    return chars.map((ch, idx) => {
      const anim = computeTextAnimation('letter_stagger', options.localFrame, options.fps, {
        staggerIndex: idx,
        intensity: options.intensity,
        durationFrames: Math.round(options.fps * 0.25),
      });
      const isHi = options.highlightLetterIndex === idx;
      return (
        <span
          key={idx}
          style={{
            display: 'inline-block',
            whiteSpace: ch === ' ' ? 'pre' : undefined,
            color: isHi && options.highlightLetterColor ? options.highlightLetterColor : undefined,
            ...anim.style,
          }}
        >
          {ch}
        </span>
      );
    });
  }
  if (
    options.highlightLetterIndex !== undefined &&
    options.highlightLetterIndex >= 0 &&
    options.highlightLetterIndex < chars.length
  ) {
    return chars.map((ch, idx) => (
      <span
        key={idx}
        style={
          idx === options.highlightLetterIndex
            ? { color: options.highlightLetterColor || REINICIA_BRAND_PALETTE.EL_AHORA }
            : undefined
        }
      >
        {ch}
      </span>
    ));
  }
  return text;
};

const positionStyleForConfig = (cfg: CaptionConfig): React.CSSProperties => {
  const base: React.CSSProperties = {
    position: 'absolute',
    left: 96,
    right: 96,
    display: 'flex',
    flexDirection: 'column',
    alignItems: cfg.align === 'left' ? 'flex-start' : cfg.align === 'right' ? 'flex-end' : 'center',
    pointerEvents: 'none',
    zIndex: 2520,
    opacity: cfg.opacity,
  };
  if (cfg.position === 'top') return { ...base, top: Math.max(76, cfg.offsetY) };
  if (cfg.position === 'center') return { ...base, top: '50%', transform: 'translateY(-50%)' };
  if (cfg.position === 'lower_third') return { ...base, bottom: Math.max(145, cfg.offsetY + 45) };
  return { ...base, bottom: Math.max(40, cfg.offsetY) };
};

export interface CaptionLayerProps {
  words: NormalizedCaptionWord[];
  config?: Partial<CaptionConfig>;
  accentColorOverride?: string;
}

/**
 * CAPTION LAYER: Faithful speech-synchronized subtitle renderer with all 12 independent presets.
 * Preserves legibility in 16:9 safe area without obscuring character faces.
 */
export const CaptionLayer: React.FC<CaptionLayerProps> = ({
  words,
  config: partialConfig,
  accentColorOverride,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const cfg = React.useMemo(() => {
    const merged = mergeCaptionConfig(partialConfig);
    if (accentColorOverride && !partialConfig?.accentColor) {
      merged.accentColor = accentColorOverride;
    }
    return merged;
  }, [partialConfig, accentColorOverride]);

  const pages: CaptionPage[] = React.useMemo(
    () =>
      buildCaptionPages(words, {
        fontSize: cfg.fontSize,
        maxLines: cfg.maxLines,
        maxCharsPerLine: cfg.maxCharsPerLine,
        singleNarratorMode: cfg.singleNarratorMode ?? (cfg.preset !== 'character_dialogue'),
      }),
    [words, cfg.fontSize, cfg.maxLines, cfg.maxCharsPerLine, cfg.singleNarratorMode, cfg.preset]
  );

  if (!cfg.enabled || pages.length === 0) return null;

  const nowMs = frameToMs(frame, fps);
  const activePage = pages.find((p) => nowMs >= p.startMs && nowMs <= p.endMs + 45);
  if (!activePage) return null;

  const pageStartFrame = msToFrame(activePage.startMs, fps);
  const pageLocalFrame = Math.max(0, frame - pageStartFrame);
  const pageEndFrame = msToFrame(activePage.endMs, fps);
  const framesLeft = Math.max(0, pageEndFrame - frame);
  const exitFade =
    cfg.animationsEnabled && framesLeft < 5
      ? interpolate(framesLeft, [0, 5], [0.15, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
      : 1;

  const speakerInfo = activePage.speaker ? SPEAKER_META[activePage.speaker] : undefined;
  const activeAccent =
    cfg.preset === 'character_dialogue' && speakerInfo ? speakerInfo.color : cfg.accentColor;

  const activeWordIdxInPage =
    activePage.timingSource === 'word_aligned'
      ? Math.max(
          0,
          activePage.words.findIndex((w) => nowMs >= w.startMs && nowMs <= w.endMs)
        )
      : -1;

  // PRESET 5: IMPACT — renders the active impactful word huge & bold
  if (cfg.preset === 'impact') {
    const targetWord =
      activeWordIdxInPage >= 0
        ? activePage.words[activeWordIdxInPage]
        : activePage.words.find((w) => w.semanticImportance === 'impact') || activePage.words[0];
    const wStartF = msToFrame(targetWord.startMs, fps);
    const localF = Math.max(0, frame - wStartF);
    const anim = cfg.animationsEnabled
      ? computeTextAnimation(targetWord.animation || 'punch', localF, fps, {
          intensity: cfg.intensity,
          seed: targetWord.index,
        })
      : { style: { opacity: 1 }, revealProgress: 1, clipProgress: 1 };
    const tilts = [-2.0, 1.6, -1.2, 2.0, -1.6];
    const tilt = cfg.animationsEnabled ? tilts[targetWord.index % tilts.length] : 0;
    const wOverride = cfg.wordOverrides?.[targetWord.index] || targetWord.style || {};

    const rawImpactSize = Math.round((wOverride.fontSize || cfg.fontSize) * cfg.scale);
    const safeImpactSize = Math.min(
      rawImpactSize,
      Math.max(36, Math.floor(1480 / Math.max(6, Array.from(targetWord.text).length * 0.62)))
    );

    return (
      <div style={{ ...positionStyleForConfig({ ...cfg, offsetY: Math.max(140, cfg.offsetY) }), opacity: cfg.opacity * exitFade }}>
        <div
          style={{
            fontFamily: resolveFontFamily(wOverride.fontFamily || cfg.fontFamily),
            fontSize: safeImpactSize,
            fontWeight: wOverride.fontWeight || cfg.fontWeight,
            letterSpacing: wOverride.letterSpacing || cfg.letterSpacing,
            color: wOverride.color || (targetWord.emphasis ? activeAccent : cfg.color),
            padding: '10px 36px',
            borderRadius: wOverride.backgroundRadius ?? cfg.backgroundRadius,
            background: wOverride.background || cfg.background,
            border: `3px solid ${activeAccent}`,
            boxShadow: `0 20px 50px rgba(0,0,0,0.72), 0 0 32px ${activeAccent}44`,
            textShadow: wOverride.shadow || cfg.shadow,
            transform: `${anim.style.transform || ''} rotate(${tilt}deg)`.trim(),
            opacity: anim.style.opacity,
            maxWidth: 1620,
            overflowWrap: 'anywhere',
            textAlign: 'center',
          }}
        >
          {renderStyledWordText(targetWord.text.toUpperCase(), {
            highlightLetterIndex: wOverride.highlightLetterIndex,
            highlightLetterColor: wOverride.highlightLetterColor || REINICIA_BRAND_PALETTE.EL_AHORA,
            localFrame: localF,
            fps,
            intensity: cfg.intensity,
            animationsEnabled: cfg.animationsEnabled,
          })}
        </div>
      </div>
    );
  }

  // PRESET 8: STACKED — giant focal word on top + smaller supporting context phrase below
  if (cfg.preset === 'stacked') {
    const heroWord =
      activePage.words.find((w) => w.semanticImportance === 'impact') ||
      activePage.words.find((w) => w.semanticImportance === 'high') ||
      activePage.words[Math.max(0, activeWordIdxInPage)];
    const supportWords = activePage.words.filter((w) => w.index !== heroWord.index);
    const heroStart = msToFrame(heroWord.startMs, fps);
    const heroAnim = cfg.animationsEnabled
      ? computeTextAnimation(cfg.enterAnimation || 'slide_up', Math.max(0, frame - heroStart), fps, {
          intensity: cfg.intensity,
        })
      : { style: { opacity: 1 }, revealProgress: 1, clipProgress: 1 };

    return (
      <div style={{ ...positionStyleForConfig(cfg), opacity: cfg.opacity * exitFade }}>
        <div
          style={{
            background: cfg.background,
            borderRadius: cfg.backgroundRadius,
            padding: '14px 34px 16px',
            border: `1px solid ${REINICIA_BRAND_PALETTE.borderSubtle}`,
            boxShadow: '0 18px 46px rgba(0,0,0,0.58)',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            gap: 4,
            maxWidth: 1460,
          }}
        >
          <div
            style={{
              fontFamily: resolveFontFamily('bebas'),
              fontSize: Math.round(cfg.fontSize * 1.42 * cfg.scale),
              lineHeight: 1.08,
              letterSpacing: '0.05em',
              color: activeAccent.toUpperCase() === '#9D4EDD' ? '#D69EFF' : activeAccent,
              textShadow: `0 4px 20px rgba(0,0,0,0.85), 0 0 24px ${activeAccent}66`,
              ...heroAnim.style,
            }}
          >
            {heroWord.text.toUpperCase()}
          </div>
          {supportWords.length > 0 ? (
            <div
              style={{
                display: 'flex',
                flexWrap: 'wrap',
                justifyContent: 'center',
                columnGap: 10,
                fontFamily: resolveFontFamily('inter'),
                fontSize: Math.round(cfg.fontSize * 0.56 * cfg.scale),
                fontWeight: 600,
                color: '#E2E8F0',
              }}
            >
              {supportWords.map((w) => {
                const isSpoken = activePage.timingSource === 'phrase_only' || nowMs >= w.startMs;
                return (
                  <span key={w.index} style={{ opacity: isSpoken ? 1 : 0.48 }}>
                    {w.text}
                  </span>
                );
              })}
            </div>
          ) : null}
        </div>
      </div>
    );
  }

  // Standard multi-line renderer covering the remaining 10 presets:
  // clean, karaoke, word_pop, kinetic, color_emphasis, letter_by_letter,
  // character_dialogue, minimal_cinematic, highlight_box, dynamic_phrase
  const containerPad = cfg.background === 'transparent' ? '4px 12px' : '12px 28px';
  const showSpeakerPill = cfg.preset === 'character_dialogue' && Boolean(speakerInfo);

  return (
    <div style={{ ...positionStyleForConfig(cfg), opacity: cfg.opacity * exitFade }}>
      {showSpeakerPill && speakerInfo ? (
        <div
          style={{
            marginBottom: 8,
            padding: '4px 14px',
            borderRadius: 999,
            background: 'rgba(7, 10, 15, 0.90)',
            border: `2px solid ${speakerInfo.color}`,
            fontFamily: resolveFontFamily('space_grotesk'),
            fontSize: 16,
            fontWeight: 800,
            letterSpacing: '0.12em',
            color: speakerInfo.color,
            boxShadow: `0 6px 20px ${speakerInfo.color}33`,
          }}
        >
          ● {speakerInfo.label}
        </div>
      ) : null}
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: cfg.align === 'left' ? 'flex-start' : cfg.align === 'right' ? 'flex-end' : 'center',
          gap: 6,
          background: cfg.background,
          border:
            cfg.preset === 'character_dialogue' && speakerInfo
              ? `1px solid ${speakerInfo.color}55`
              : cfg.background !== 'transparent'
                ? '1px solid rgba(255,255,255,0.14)'
                : 'none',
          borderLeft:
            cfg.preset === 'character_dialogue' && speakerInfo
              ? `5px solid ${speakerInfo.color}`
              : undefined,
          borderRadius: cfg.backgroundRadius,
          padding: containerPad,
          boxShadow: cfg.background !== 'transparent' ? '0 16px 42px rgba(0,0,0,0.58)' : 'none',
          maxWidth: 1520,
        }}
      >
        {activePage.lines.map((line, lineIdx) => (
          <div
            key={`ln-${activePage.pageIndex}-${lineIdx}`}
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              justifyContent: cfg.align === 'left' ? 'flex-start' : cfg.align === 'right' ? 'flex-end' : 'center',
              alignItems: 'baseline',
              columnGap: cfg.preset === 'kinetic' ? 16 : 12,
              rowGap: 4,
            }}
          >
            {line.map((w, wordPos) => {
              const isWordAligned = w.timingSource === 'word_aligned';
              const isActive = isWordAligned && nowMs >= w.startMs && nowMs <= w.endMs + 25;
              const isSpoken = !isWordAligned || nowMs >= w.startMs;
              const wStartF = msToFrame(w.startMs, fps);
              const localF = Math.max(0, isWordAligned ? frame - wStartF : pageLocalFrame - wordPos * 2);

              // Word pop hides words until spoken when real word timings exist
              if (cfg.preset === 'word_pop' && isWordAligned && nowMs < w.startMs - 30) {
                return (
                  <span
                    key={w.index}
                    style={{
                      fontFamily: resolveFontFamily(cfg.fontFamily),
                      fontSize: Math.round(cfg.fontSize * cfg.scale),
                      opacity: 0,
                      display: 'inline-block',
                    }}
                  >
                    {w.text}
                  </span>
                );
              }

              const wOv = cfg.wordOverrides?.[w.index] || w.style || {};
              const isImpactWord = w.semanticImportance === 'impact' || w.emphasis;

              // Vary animation intelligently instead of applying the identical motion to every word
              const chosenAnim: TextAnimationKind =
                wOv.enterAnimation ||
                w.animation ||
                (cfg.preset === 'kinetic'
                  ? isImpactWord
                    ? 'punch'
                    : wordPos % 2 === 0
                      ? 'slide_up'
                      : 'pop'
                  : cfg.preset === 'word_pop'
                    ? 'pop'
                    : cfg.preset === 'letter_by_letter'
                      ? 'letter_stagger'
                      : cfg.preset === 'highlight_box'
                        ? 'highlight_sweep'
                        : cfg.preset === 'dynamic_phrase'
                          ? 'underline_draw'
                          : cfg.enterAnimation);

              const anim = cfg.animationsEnabled
                ? computeTextAnimation(chosenAnim, localF, fps, {
                    intensity: cfg.intensity * (isImpactWord ? 1.1 : 0.85),
                    staggerIndex: isWordAligned ? 0 : wordPos,
                    seed: w.index,
                  })
                : { style: { opacity: 1 }, revealProgress: 1, clipProgress: 1 };

              // Mixed sizes inside the same sentence (kinetic / color_emphasis / impact word)
              const sizeMult =
                wOv.scale ||
                w.scale ||
                (cfg.preset === 'kinetic' && isImpactWord
                  ? 1.24
                  : cfg.preset === 'color_emphasis' && w.semanticImportance === 'impact'
                    ? 1.12
                    : 1);

              const rawComputedFontSize = Math.round((wOv.fontSize || cfg.fontSize) * cfg.scale * sizeMult);
              const computedFontSize = Math.min(
                rawComputedFontSize,
                Math.max(24, Math.floor(1420 / Math.max(8, Array.from(w.text).length * 0.62)))
              );

              // Color logic obeying Reinicia brand palette
              let wordColor = wOv.color || w.color || cfg.color;
              if (cfg.preset === 'color_emphasis') {
                wordColor =
                  w.semanticImportance === 'impact'
                    ? activeAccent
                    : w.semanticImportance === 'high'
                      ? REINICIA_BRAND_PALETTE.EL_AHORA
                      : cfg.inactiveColor;
              } else if (cfg.preset === 'karaoke' || cfg.preset === 'dynamic_phrase' || cfg.preset === 'word_pop') {
                wordColor = isActive ? '#FFFFFF' : isSpoken ? cfg.color : cfg.inactiveColor;
              } else if (cfg.preset === 'kinetic' && isImpactWord) {
                wordColor = activeAccent;
              } else if (cfg.preset === 'highlight_box' && (isActive || isImpactWord)) {
                wordColor = '#070A0F';
              }

              const strokeW = wOv.strokeWidth ?? cfg.strokeWidth;
              const strokeCol = wOv.strokeColor || cfg.strokeColor;
              const isHighlightedBox =
                (cfg.preset === 'karaoke' && isActive) ||
                (cfg.preset === 'highlight_box' && (isActive || (w.semanticImportance === 'impact' && isSpoken)));

              const boxSweepPct =
                cfg.preset === 'highlight_box' && cfg.animationsEnabled
                  ? Math.round(anim.revealProgress * 100)
                  : 100;

              const underlinePct =
                cfg.preset === 'dynamic_phrase' && isWordAligned
                  ? isActive
                    ? Math.round(
                        interpolate(nowMs, [w.startMs, Math.max(w.startMs + 60, w.endMs)], [12, 100], {
                          extrapolateLeft: 'clamp',
                          extrapolateRight: 'clamp',
                        })
                      )
                    : nowMs > w.endMs
                      ? 100
                      : 0
                  : cfg.preset === 'dynamic_phrase' && isImpactWord
                    ? Math.round(anim.revealProgress * 100)
                    : 0;

              const activePopScale =
                cfg.animationsEnabled && isActive && (cfg.preset === 'karaoke' || cfg.preset === 'dynamic_phrase')
                  ? 1 + 0.05 * spring({ frame: localF, fps, config: { damping: 14, stiffness: 260, mass: 0.5 } })
                  : 1;

              const extraShiftY =
                cfg.preset === 'kinetic' && isImpactWord && cfg.animationsEnabled ? -4 : (wOv.offsetY || 0);

              return (
                <span
                  key={w.index}
                  style={{
                    position: 'relative',
                    display: 'inline-block',
                    fontFamily: resolveFontFamily(wOv.fontFamily || cfg.fontFamily),
                    fontSize: computedFontSize,
                    fontWeight: wOv.fontWeight || (isActive || isImpactWord ? 800 : cfg.fontWeight),
                    lineHeight: 1.18,
                    letterSpacing: wOv.letterSpacing || cfg.letterSpacing,
                    color: wordColor,
                    WebkitTextStroke: strokeW > 0 ? `${strokeW}px ${strokeCol}` : undefined,
                    textShadow: cfg.preset === 'highlight_box' && isHighlightedBox ? 'none' : wOv.shadow || cfg.shadow,
                    padding: isHighlightedBox ? '2px 12px' : '2px 4px',
                    borderRadius: wOv.backgroundRadius ?? 10,
                    background:
                      cfg.preset === 'highlight_box' && isHighlightedBox
                        ? `linear-gradient(90deg, ${activeAccent} ${boxSweepPct}%, transparent ${boxSweepPct}%)`
                        : cfg.preset === 'karaoke' && isActive
                          ? `${activeAccent}2E`
                          : wOv.background || 'transparent',
                    border:
                      cfg.preset === 'karaoke' && isActive
                        ? `2px solid ${activeAccent}`
                        : '2px solid transparent',
                    transform: `${anim.style.transform || ''} translateY(${extraShiftY}px) scale(${activePopScale.toFixed(3)})`.trim(),
                    opacity: wOv.opacity ?? anim.style.opacity ?? 1,
                    clipPath: anim.style.clipPath,
                    filter: anim.style.filter,
                    whiteSpace: 'nowrap',
                  }}
                >
                  {renderStyledWordText(w.text, {
                    highlightLetterIndex:
                      wOv.highlightLetterIndex ??
                      (cfg.preset === 'letter_by_letter' && isImpactWord ? 0 : undefined),
                    highlightLetterColor: wOv.highlightLetterColor || activeAccent,
                    letterByLetter:
                      cfg.preset === 'letter_by_letter' &&
                      (isWordAligned ? isActive || isImpactWord : true),
                    typewriterRatio: chosenAnim === 'typewriter' ? anim.revealProgress : undefined,
                    localFrame: localF,
                    fps,
                    intensity: cfg.intensity,
                    animationsEnabled: cfg.animationsEnabled,
                  })}
                  {underlinePct > 0 ? (
                    <span
                      style={{
                        position: 'absolute',
                        left: 4,
                        right: 4,
                        bottom: -2,
                        height: 4,
                        borderRadius: 4,
                        background: `linear-gradient(90deg, ${activeAccent} ${underlinePct}%, transparent ${underlinePct}%)`,
                        boxShadow: `0 0 10px ${activeAccent}88`,
                      }}
                    />
                  ) : null}
                </span>
              );
            })}
          </div>
        ))}
      </div>
    </div>
  );
};

export interface EmphasisLayerProps {
  cues: EmphasisCue[];
  enabled?: boolean;
  intensity?: number;
  cornerTopOffset?: number;
  cornerRightOffset?: number;
}

/**
 * EMPHASIS LAYER: Independent kinetic punchline/concept overlay separated from CaptionLayer
 * so high-impact typography reinforces ideas without compromising subtitle readability.
 */
export const EmphasisLayer: React.FC<EmphasisLayerProps> = ({
  cues,
  enabled = true,
  intensity = 1,
  cornerTopOffset = 44,
  cornerRightOffset = 72,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (!enabled || !cues || cues.length === 0) return null;

  const nowMs = frameToMs(frame, fps);
  const active = cues.find((c) => nowMs >= c.startMs && nowMs <= c.endMs);
  if (!active) return null;

  const fStart = msToFrame(active.startMs, fps);
  const fEnd = msToFrame(active.endMs, fps);
  const localF = Math.max(0, frame - fStart);
  const remain = Math.max(0, fEnd - frame);
  const outOpacity = remain < 6 ? interpolate(remain, [0, 6], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 1;

  const anim = computeTextAnimation(active.animation || 'punch', localF, fps, { intensity });
  const accent = active.color || '#FFD400';
  const secondary = active.secondaryColor || REINICIA_BRAND_PALETTE.EL_HOY;
  const layout = active.layout || 'giant_center';

  const containerStyle: React.CSSProperties =
    layout === 'corner_stamp'
      ? {
          position: 'absolute',
          top: Math.min(cornerTopOffset, 52),
          right: cornerRightOffset,
          maxWidth: 740,
          zIndex: 2420,
          pointerEvents: 'none',
          opacity: outOpacity,
        }
      : {
          position: 'absolute',
          left: 110,
          right: 110,
          top: '30%',
          transform: 'translateY(-50%)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          textAlign: 'center',
          zIndex: 2420,
          pointerEvents: 'none',
          opacity: outOpacity,
        };

  return (
    <div style={containerStyle}>
      <div
        style={{
          padding: layout === 'corner_stamp' ? '10px 22px' : '16px 44px',
          borderRadius: 18,
          background: 'rgba(7, 10, 15, 0.78)',
          border: `2px solid ${accent}`,
          boxShadow: `0 22px 60px rgba(0,0,0,0.68), 0 0 36px ${accent}33`,
          ...anim.style,
        }}
      >
        <div
          style={{
            fontFamily: resolveFontFamily('anton'),
            fontSize: layout === 'corner_stamp' ? fitFontSize(active.text.toUpperCase(), 32, 680, 2, 18, resolveFontFamily('anton')) : layout === 'split_scale' ? 98 : 110,
            lineHeight: layout === 'corner_stamp' ? 1.15 : 1.0,
            letterSpacing: '0.04em',
            color: '#FFFFFF',
            textShadow: `0 8px 30px rgba(0,0,0,0.85)`,
          }}
        >
          {renderStyledWordText(active.text.toUpperCase(), {
            highlightLetterIndex: active.highlightLetterIndex ?? 0,
            highlightLetterColor: accent,
            localFrame: localF,
            fps,
            intensity,
            animationsEnabled: true,
          })}
        </div>
        {active.subtext ? (
          <div
            style={{
              marginTop: 8,
              fontFamily: resolveFontFamily('space_grotesk'),
              fontSize: layout === 'corner_stamp' ? 18 : 28,
              fontWeight: 700,
              letterSpacing: '0.10em',
              textTransform: 'uppercase',
              color: secondary,
            }}
          >
            {active.subtext}
          </div>
        ) : null}
      </div>
    </div>
  );
};
