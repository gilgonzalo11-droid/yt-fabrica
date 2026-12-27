import type { CharacterId, ThemeColor } from '../types/master';

export type CaptionPresetId =
  | 'clean'
  | 'karaoke'
  | 'word_pop'
  | 'kinetic'
  | 'impact'
  | 'color_emphasis'
  | 'letter_by_letter'
  | 'stacked'
  | 'character_dialogue'
  | 'minimal_cinematic'
  | 'highlight_box'
  | 'dynamic_phrase';

export type TextAnimationKind =
  | 'pop'
  | 'bounce'
  | 'scale_in'
  | 'slide_in'
  | 'slide_up'
  | 'slide_down'
  | 'fade'
  | 'blur_in'
  | 'reveal'
  | 'mask_reveal'
  | 'typewriter'
  | 'letter_stagger'
  | 'word_stagger'
  | 'tracking_expansion'
  | 'rotation'
  | 'spring'
  | 'punch'
  | 'focus_reveal'
  | 'highlight_sweep'
  | 'underline_draw'
  | 'stroke_reveal';

export type ExtendedTransitionKind =
  | 'none'
  | 'fade'
  | 'dissolve'
  | 'slide'
  | 'wipe'
  | 'push'
  | 'zoom'
  | 'cross_zoom'
  | 'zoom_blur'
  | 'blur_slide'
  | 'film_burn'
  | 'light_leak'
  | 'whip_pan'
  | 'impact_cut'
  | 'iris'
  | 'mask_reveal'
  | 'match_cut'
  | 'flip'
  | 'clockWipe';

export type VisualPresetId =
  | 'REINICIA_CINEMATIC'
  | 'REINICIA_MINIMAL'
  | 'REINICIA_KINETIC'
  | 'REINICIA_DOCUMENTARY'
  | 'REINICIA_EXPLAINER'
  | 'REINICIA_CHARACTER'
  | 'REINICIA_IMPACT';

export type SceneTemplateName =
  | 'SceneNarrative'
  | 'SceneCharacterDialogue'
  | 'SceneComparison'
  | 'SceneMetaphor'
  | 'SceneImpact'
  | 'SceneKineticTitle'
  | 'SceneInfographic'
  | 'SceneTimeline'
  | 'SceneBeforeAfter'
  | 'SceneQuote'
  | 'SceneExplanation'
  | 'SceneResolution';

export type FontFamilyKey =
  | 'inter'
  | 'poppins'
  | 'space_grotesk'
  | 'bebas'
  | 'anton'
  | 'playfair'
  | 'jetbrains_mono';

export type SemanticImportance = 'low' | 'normal' | 'high' | 'impact';
export type TimingSourceKind = 'word_aligned' | 'phrase_only';
export type CaptionPosition = 'bottom' | 'lower_third' | 'center' | 'top';

export interface WordStyleOverride {
  fontFamily?: FontFamilyKey | string;
  fontWeight?: number;
  fontSize?: number;
  color?: string;
  strokeColor?: string;
  strokeWidth?: number;
  shadow?: string;
  opacity?: number;
  letterSpacing?: string;
  scale?: number;
  offsetX?: number;
  offsetY?: number;
  background?: string;
  backgroundRadius?: number;
  highlightColor?: string;
  highlightLetterIndex?: number;
  highlightLetterColor?: string;
  enterAnimation?: TextAnimationKind;
  exitAnimation?: TextAnimationKind;
}

export interface NormalizedCaptionWord {
  text: string;
  index: number;
  startMs: number;
  endMs: number;
  timestampLabel: string;
  confidence?: number;
  punctuation: string;
  speaker?: CharacterId;
  emphasis: boolean;
  semanticImportance: SemanticImportance;
  color?: string;
  scale?: number;
  style?: WordStyleOverride;
  animation?: TextAnimationKind;
  groupId: number;
  pageBreak?: boolean;
  timingSource: TimingSourceKind;
}

export interface CaptionPage {
  pageIndex: number;
  groupId: number;
  startMs: number;
  endMs: number;
  speaker?: CharacterId;
  timingSource: TimingSourceKind;
  lines: NormalizedCaptionWord[][];
  words: NormalizedCaptionWord[];
}

export interface EmphasisCue {
  id: string;
  text: string;
  subtext?: string;
  startMs: number;
  endMs: number;
  color?: string;
  secondaryColor?: string;
  highlightLetterIndex?: number;
  animation?: TextAnimationKind;
  layout?: 'giant_center' | 'split_scale' | 'stacked_punch' | 'corner_stamp';
  sfx?: string;
}

export interface CaptionConfig {
  enabled: boolean;
  preset: CaptionPresetId;
  fontFamily: FontFamilyKey;
  fontWeight: number;
  fontSize: number;
  color: string;
  accentColor: string;
  inactiveColor: string;
  strokeColor: string;
  strokeWidth: number;
  shadow: string;
  opacity: number;
  letterSpacing: string;
  align: 'left' | 'center' | 'right';
  scale: number;
  position: CaptionPosition;
  offsetY: number;
  background: string;
  backgroundRadius: number;
  highlightBackground: string;
  maxLines: number;
  maxCharsPerLine: number;
  enterAnimation: TextAnimationKind;
  exitAnimation: TextAnimationKind;
  animationsEnabled: boolean;
  emphasisLayerEnabled: boolean;
  intensity: number; // 0.25 .. 1.5
  uniform?: boolean;
  singleNarratorMode?: boolean;
  highlightedWords?: string[];
  wordOverrides?: Record<number, WordStyleOverride>;
}

export interface VisualDirectionPreset {
  id: VisualPresetId;
  label: string;
  description: string;
  displayFont: FontFamilyKey;
  bodyFont: FontFamilyKey;
  monoFont: FontFamilyKey;
  titleSize: number;
  bodySize: number;
  palette: {
    bg: string;
    surface: string;
    text: string;
    muted: string;
    primary: ThemeColor | string;
    secondary: string;
    alert: string;
  };
  emphasisColors: {
    EL_HOY: string;
    EL_AHORA: string;
    EL_MANANA: string;
    impact: string;
  };
  captionPreset: CaptionPresetId;
  defaultTextAnimation: TextAnimationKind;
  impactTextAnimation: TextAnimationKind;
  preferredTransitions: ExtendedTransitionKind[];
  motionIntensity: number; // 0.3 .. 1.2
  safeMargins: { top: number; bottom: number; side: number };
  musicEnvelope: { speakDb: number; breathDb: number; duckDb: number };
  defaultSfx: { impact: string; transition: string; reveal: string };
  enableSubtleParticles: boolean;
  enableSelectiveBlur: boolean;
}
