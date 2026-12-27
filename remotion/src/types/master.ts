import type {
  CaptionConfig,
  CaptionPresetId,
  EmphasisCue,
  ExtendedTransitionKind,
  SceneTemplateName,
  VisualPresetId,
} from '../motion-system/types';
import type { ProceduralComponentName } from '../components/motion/procedural';

export type CharacterId = 'EL_HOY' | 'EL_AHORA' | 'EL_MANANA';
export type ThemeColor = '#00F5D4' | '#FFD400' | '#FFD60A' | '#9D4EDD';
export type CameraMotionKind =
  | 'static'
  | 'push_in'
  | 'pull_out'
  | 'pan_left'
  | 'pan_right'
  | 'zoom_pulse'
  | 'handheld_subtle';
export type VisualMode =
  | 'CINEMATIC_3D'
  | 'REMOTION_COMPONENT'
  | 'HYBRID_40_60'
  | 'EDITORIAL_60_40'
  | 'DUAL_SPLIT_50_50';
export type VideoThemeId = 'focus' | 'stoic' | 'dopamine' | 'blueprint' | 'chalkboard';
export type HudStyle = 'topbar' | 'corner_counter' | 'minimal_pill';
export type TextureOverlayId = 'film_grain' | 'light_leak' | 'paper_wrinkle';
export type TransitionKind = ExtendedTransitionKind;
export type SubtitleStyle = CaptionPresetId | 'stamp' | 'floating_doc' | 'live_underline';
export type PacingPreset = 'dinamico' | 'pausado' | 'documental';
export type IntroVariant = 'trio_conflict' | 'question_hook' | 'stat_counter';
export type OutroVariant = 'classic_bridge' | 'minimal_cinema' | 'split_action';
export type EditorialTag = 'NEUROCIENCIA' | 'ERROR COMÚN' | 'CASO REAL' | 'ACCIÓN HOY' | 'SISTEMA';

export type MotionComponentName =
  | SceneTemplateName
  | ProceduralComponentName
  | 'BlueprintStepLayout'
  | 'IsometricBentoWall'
  | 'OverTheShoulderHUD'
  | 'FrostedGlassCard'
  | 'InternalChatUI'
  | 'NeuroToggleSwitch'
  | 'CardCarousel3D'
  | 'InfiniteMindWall'
  | 'LiveDopamineLedger'
  | 'OrbitalConceptHub'
  | 'ChecklistTerminalCard'
  | 'MythStrikethrough'
  | 'SplitShadowMetaphor'
  | 'KineticPunchline'
  | 'PaperHighlightCard'
  | 'AnimatedCurveGauge'
  | 'SearchAndTimerCard'
  | 'FreezeFrameAnnotation'
  | 'StudyPaper3D'
  | 'DailyTimelineCard'
  | 'OdometerMetricCard'
  | 'FlipMythCard'
  | 'CoverDepthTitle'
  | 'ChapterChecklistCard'
  | 'QuickQuizCard'
  | 'DominoChainViz'
  | 'SwarmToLaserViz'
  | 'BalanceScaleViz'
  | 'ForkPathViz'
  | 'MentalSliderControl'
  | 'NotificationCascadeCard'
  | 'MiroPostItBoard'
  | 'HabitLoopEscapeViz'
  | 'MentalNoiseDistortion'
  | 'StreakHeatmapCard'
  | 'RadarSkillsCard'
  | 'Matrix2x2Card'
  | 'EnergyBudgetBars'
  | 'RedactedDossierCard'
  | 'TopoJourneyMap'
  | 'ScrambleRevealCard'
  | 'CheatSheetSummaryCard'
  | 'LiveReframingCard'
  | 'IconGrid100Card'
  | 'OnionLayersZoomCard'
  | 'BioBatteryPulseCard'
  | 'YoutubeCommentCard'
  | 'MementoMoriDotsCard'
  | 'Day16HoursBarCard'
  | 'ComicPanelsCard'
  | 'XRayLoupeCard'
  | 'ChalkboardSketchCard'
  | 'LockedCardsDeckCard'
  | 'FlashRecapCard'
  | 'OutroEndScreen';

export interface ChapterMarker {
  label: string;
  start_sec: number;
  end_sec: number;
}

export interface WordTimestamp {
  text: string;
  start_sec: number;
  end_sec: number;
  is_keyword?: boolean;
}

export interface SfxTriggerSpec {
  at_sec: number;
  sound: string;
  volume: number;
}

export interface RpgStatsSpec {
  dopamine: number;
  friction: number;
  clarity: number;
  prevDopamine?: number;
  prevFriction?: number;
  prevClarity?: number;
}

export interface MusicActsSpec {
  act1: string;
  act2: string;
  act3: string;
  act2StartSec: number;
  act3StartSec: number;
}

export interface CallbackFlashbackSpec {
  title: string;
  chapterLabel?: string;
  timestampLabel: string;
  imageSrc?: string;
}

export interface OpenLoopSpec {
  label: string;
  startSec: number;
  unlockSec: number;
}

export interface PeekAvatarSpec {
  charId: CharacterId;
  imageSrc: string;
  side?: 'left' | 'right';
  reactionLabel?: string;
}

export type NarrativeUnitKind =
  | 'HOOK'
  | 'CONTEXTO'
  | 'PROBLEMA'
  | 'EXPLICACION'
  | 'CONTRASTE'
  | 'METAFORA'
  | 'DESCUBRIMIENTO'
  | 'CONSECUENCIA'
  | 'RESOLUCION'
  | 'PAYOFF';

export type VisualIntensity = 'static' | 'low' | 'medium' | 'high' | 'peak';
export type EditCutType = 'hard_cut' | 'j_cut' | 'l_cut' | 'match_cut' | 'transition';
export type ApprovalStatus = 'draft' | 'pending_review' | 'approved' | 'correction_requested';

export interface RenderConfigSpec {
  quality: 'preview' | 'quality_check' | 'final';
  crf: number;
  concurrency: number;
  codec: string;
  audio_codec: string;
  scale: number;
  pixel_format?: string;
}

export interface TimelineApprovalSpec {
  status: ApprovalStatus;
  reviewed_by?: string;
  reviewed_at?: string;
  notes?: string;
  requested_changes?: string[];
}

export interface DuckingWindowSpec {
  start_frame: number;
  end_frame: number;
  start_ms?: number;
  end_ms?: number;
  target_db: number;
  reason?: string;
}

export interface AudioTracksSpec {
  voice: {
    src: string;
    gain_db: number;
    muted: boolean;
    locked_approved: boolean;
    start_frame: number;
    end_frame: number;
    fade_in_frames?: number;
    fade_out_frames?: number;
  };
  music: {
    mode: 'three_acts' | 'single' | 'none';
    src?: string;
    acts?: (MusicActsSpec & {
      act2_start_frame?: number;
      act3_start_frame?: number;
      crossfade_frames?: number;
    }) | null;
    base_gain_db: number;
    duck_gain_db: number;
    breath_gain_db: number;
    mute_drop_db: number;
    fade_in_frames: number;
    fade_out_frames: number;
    muted: boolean;
    ducking_windows: DuckingWindowSpec[];
  };
  sfx: {
    mix_src?: string;
    muted: boolean;
    max_gain_db: number;
    events: Array<{
      id?: string;
      at_frame: number;
      at_ms?: number;
      at_sec: number;
      sound: string;
      volume_db: number;
      reason?: string;
    }>;
  };
  ambient: {
    enabled: boolean;
    src: string;
    gain_db: number;
    fade_in_frames: number;
    fade_out_frames: number;
    muted: boolean;
    windows?: Array<{ start_frame: number; end_frame: number; gain_db: number; label?: string }>;
  };
  mix_policy: {
    voice_target_lufs: number;
    true_peak_ceiling_dbtp: number;
    estimated_peak_db: number;
    clipping_risk: boolean;
    headroom_trimmed?: boolean;
    anti_clipping_verified: boolean;
  };
}

export interface KineticTypographyCue {
  id: string;
  scene_id?: string;
  start_frame: number;
  end_frame: number;
  start_ms: number;
  end_ms: number;
  text: string;
  animation?: string;
  color?: string;
}

export interface SceneSegment {
  visual_operations?: Array<{property: 'scale' | 'translateX' | 'translateY' | 'rotate' | 'opacity'; from: number; to: number; start_frame: number; end_frame: number; easing: 'linear' | 'ease_in_out' | 'ease_out'}>;
  scene_id: string;
  visual_decision?: { component: string; status: 'validated' | 'substituted' | 'blocked' };
  semantic_direction?: { intentional_duplicate?: boolean; preserve_semantics?: boolean;
    component?: string; properties?: Record<string, unknown>; screen_text?: string; narration?: string; camera?: string };
  element_animation?: 'none' | 'fade' | 'raise' | 'mask';
  start_frame?: number;
  end_frame?: number;
  duration_frames?: number;
  start_ms?: number;
  end_ms?: number;
  start_sec: number;
  end_sec: number;
  character_active: CharacterId;
  secondary_character?: CharacterId;
  theme_color: ThemeColor;
  spoken_text: string;
  word_timestamps: WordTimestamp[];
  visual_mode: VisualMode;
  visual_preset?: VisualPresetId;
  remotion_component?: MotionComponentName;
  image_prompt?: string;
  image_src?: string;
  broll_src?: string;
  asset_id?: string;
  shot_type?: string;
  camera_motion?: CameraMotionKind | string;
  composition?: string;
  narrative_unit?: NarrativeUnitKind;
  visual_intensity?: VisualIntensity;
  visual_direction_reason?: string;
  typography_style?: { display_font?: string; body_font?: string; accent_color?: string };
  text_animation?: string;
  cut_type?: EditCutType;
  audio_lead_frames?: number;
  audio_trail_frames?: number;
  visual_pause_frames?: number;
  transition_duration_frames?: number;
  director_rationale?: string;
  flashback?: boolean;
  retro_crt?: boolean;
  letterbox?: boolean;
  spotlight?: boolean;
  luma_matte_in?: boolean;
  match_cut_in?: 'circle' | 'bar';
  speed_ramp?: 'fast_to_slow';
  rgb_glitch?: boolean;
  peek_avatar?: PeekAvatarSpec;
  callback_flashback?: CallbackFlashbackSpec;
  pip_image_src?: string;
  pip_character?: CharacterId;
  compare_image_src?: string;
  compare_character?: CharacterId;
  cutout_image_src?: string;
  transition_in?: TransitionKind;
  subtitle_style?: SubtitleStyle;
  caption_config?: Partial<CaptionConfig>;
  editorial_tag?: EditorialTag;
  rpg_stats?: RpgStatsSpec;
  musicDrop?: boolean;
  camera_shake?: boolean;
  impact_flash?: boolean;
  is_title_card?: boolean;
  is_chapter_start?: boolean;
  beat_drop?: boolean;
  chapter_label?: string;
  title?: string;
  media_type?: string;
  scene_seed?: string;
  data_mode?: 'conceptual' | 'verified_script';
  visual_style_id?: string;
  scale_shift?: number;
  callback_motif?: string;
  foley_hint?: string;
  music_tension?: string;
  component_props?: Record<string, unknown>;
  sfx_triggers: SfxTriggerSpec[];
}

export interface MasterEditPlan {
  /** Local measured-frame diagnostics; never changes creative content. */
  qa_capture?: boolean;
  schema_version?: number;
  timeline_id?: string;
  timeline_version?: number;
  parent_version?: number | null;
  created_by?: string;
  updated_at?: string;
  content_sha256?: string;
  fps: number;
  width?: number;
  height?: number;
  duration_frames?: number;
  duration_ms?: number;
  render_config?: RenderConfigSpec;
  approval?: TimelineApprovalSpec;
  audio_tracks?: AudioTracksSpec;
  sound_execution?: {
    version: 1;
    ok: boolean;
    caption_alignment: string;
    events: Array<{
      kind: 'sfx' | 'foley' | 'music' | 'ambient' | 'silence';
      asset: string;
      start_frame: number;
      end_frame: number;
      gain_db: number;
    }>;
    captions: Array<{
      start: number;
      end: number;
      text: string;
      color: string;
      words: WordTimestamp[];
    }>;
  };
  kinetic_typography_cues?: KineticTypographyCue[];
  editorial_decisions?: Record<string, unknown>;
  montage_report?: Record<string, unknown>;
  sound_mix_report?: Record<string, unknown>;
  voiceSrc?: string;
  musicSrc?: string;
  musicActs?: MusicActsSpec;
  sfxMixSrc?: string;
  introMode?: 'direct' | 'none';
  introVariant?: IntroVariant;
  outroVariant?: OutroVariant;
  pacing?: PacingPreset;
  videoSeed?: string;
  theme?: VideoThemeId;
  hudStyle?: HudStyle;
  textureOverlay?: TextureOverlayId;
  bgLoopSrc?: string;
  openLoop?: OpenLoopSpec;
  silentCtaSec?: number;
  chapters?: ChapterMarker[];
  visualPreset?: VisualPresetId;
  visualStyleId?: string;
  visualComplexity?: 'low' | 'medium' | 'high';
  visualDirectionProfile?: Record<string, unknown>;
  motion_design_profile_applied?: Record<string, unknown>;
  closing_plan?: {
    enabled?: boolean;
    last_spoken_word_sec?: number;
    audio_end_sec?: number;
    tail_sec?: number;
    planned_end_sec?: number;
    music_fade_out_frames?: number;
    ambient_fade_out_frames?: number;
    visual_fade_out_frames?: number;
    animation_completion_guaranteed?: boolean;
    callback_motif?: string;
    rationale?: string;
  };
  captionConfig?: Partial<CaptionConfig>;
  emphasisCues?: EmphasisCue[];
  segments: SceneSegment[];
}
