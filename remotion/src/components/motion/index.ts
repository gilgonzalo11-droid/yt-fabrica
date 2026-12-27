import type React from 'react';
import type { MotionComponentName } from '../../types/master';
import type { MotionSceneProps } from './shared';
import { AnimatedCurveGauge } from './AnimatedCurveGauge';
import { BalanceScaleViz } from './BalanceScaleViz';
import { BioBatteryPulseCard } from './BioBatteryPulseCard';
import { BlueprintStepLayout } from './BlueprintStepLayout';
import { CardCarousel3D } from './CardCarousel3D';
import { ChalkboardSketchCard } from './ChalkboardSketchCard';
import { ChapterChecklistCard } from './ChapterChecklistCard';
import { CheatSheetSummaryCard } from './CheatSheetSummaryCard';
import { ChecklistTerminalCard } from './ChecklistTerminalCard';
import { ComicPanelsCard } from './ComicPanelsCard';
import { CoverDepthTitle } from './CoverDepthTitle';
import { DailyTimelineCard } from './DailyTimelineCard';
import { Day16HoursBarCard } from './Day16HoursBarCard';
import { DominoChainViz } from './DominoChainViz';
import { EnergyBudgetBars } from './EnergyBudgetBars';
import { FlashRecapCard } from './FlashRecapCard';
import { FlipMythCard } from './FlipMythCard';
import { ForkPathViz } from './ForkPathViz';
import { FreezeFrameAnnotation } from './FreezeFrameAnnotation';
import { FrostedGlassCard } from './FrostedGlassCard';
import { HabitLoopEscapeViz } from './HabitLoopEscapeViz';
import { IconGrid100Card } from './IconGrid100Card';
import { InfiniteMindWall } from './InfiniteMindWall';
import { InternalChatUI } from './InternalChatUI';
import { IsometricBentoWall } from './IsometricBentoWall';
import { KineticPunchline } from './KineticPunchline';
import { LiveDopamineLedger } from './LiveDopamineLedger';
import { LiveReframingCard } from './LiveReframingCard';
import { LockedCardsDeckCard } from './LockedCardsDeckCard';
import { Matrix2x2Card } from './Matrix2x2Card';
import { MementoMoriDotsCard } from './MementoMoriDotsCard';
import { MentalNoiseDistortion } from './MentalNoiseDistortion';
import { MentalSliderControl } from './MentalSliderControl';
import { MiroPostItBoard } from './MiroPostItBoard';
import { MythStrikethrough } from './MythStrikethrough';
import { NeuroToggleSwitch } from './NeuroToggleSwitch';
import { NotificationCascadeCard } from './NotificationCascadeCard';
import { OdometerMetricCard } from './OdometerMetricCard';
import { OnionLayersZoomCard } from './OnionLayersZoomCard';
import { OrbitalConceptHub } from './OrbitalConceptHub';
import { OutroEndScreen } from './OutroEndScreen';
import { OverTheShoulderHUD } from './OverTheShoulderHUD';
import { PaperHighlightCard } from './PaperHighlightCard';
import { QuickQuizCard } from './QuickQuizCard';
import { RadarSkillsCard } from './RadarSkillsCard';
import { RedactedDossierCard } from './RedactedDossierCard';
import { ScrambleRevealCard } from './ScrambleRevealCard';
import { SearchAndTimerCard } from './SearchAndTimerCard';
import { SplitShadowMetaphor } from './SplitShadowMetaphor';
import { StreakHeatmapCard } from './StreakHeatmapCard';
import { StudyPaper3D } from './StudyPaper3D';
import { SwarmToLaserViz } from './SwarmToLaserViz';
import { TopoJourneyMap } from './TopoJourneyMap';
import { XRayLoupeCard } from './XRayLoupeCard';
import { YoutubeCommentCard } from './YoutubeCommentCard';
import { SCENE_TEMPLATE_COMPONENTS } from '../../motion-system/SceneTemplates';
import {
  AnimatedClock,
  AnimatedGlobe,
  BrainVisualization,
  CrowdSimulation,
  DistributionCurve,
  LineChart,
  PROCEDURAL_MOTION_COMPONENTS,
  ProgressStairs,
  RadialProgress,
  SplitTypography,
  SpotlightCharacter,
  ThoughtLoop,
  WalkingCharacter,
} from './procedural';

export const MOTION_COMPONENTS: Record<MotionComponentName, React.FC<MotionSceneProps>> = {
  ...SCENE_TEMPLATE_COMPONENTS,
  ...PROCEDURAL_MOTION_COMPONENTS,
  AnimatedCurveGauge,
  BalanceScaleViz,
  BioBatteryPulseCard,
  BlueprintStepLayout,
  CardCarousel3D,
  ChalkboardSketchCard,
  ChapterChecklistCard,
  CheatSheetSummaryCard,
  ChecklistTerminalCard,
  ComicPanelsCard,
  CoverDepthTitle,
  DailyTimelineCard,
  Day16HoursBarCard,
  DominoChainViz,
  EnergyBudgetBars,
  FlashRecapCard,
  FlipMythCard,
  ForkPathViz,
  FreezeFrameAnnotation,
  FrostedGlassCard,
  HabitLoopEscapeViz,
  IconGrid100Card,
  InfiniteMindWall,
  InternalChatUI,
  IsometricBentoWall,
  KineticPunchline,
  LiveDopamineLedger,
  LiveReframingCard,
  LockedCardsDeckCard,
  Matrix2x2Card,
  MementoMoriDotsCard,
  MentalNoiseDistortion,
  MentalSliderControl,
  MiroPostItBoard,
  MythStrikethrough,
  NeuroToggleSwitch,
  NotificationCascadeCard,
  OdometerMetricCard,
  OnionLayersZoomCard,
  OrbitalConceptHub,
  OutroEndScreen,
  OverTheShoulderHUD,
  PaperHighlightCard,
  QuickQuizCard,
  RadarSkillsCard,
  RedactedDossierCard,
  ScrambleRevealCard,
  SearchAndTimerCard,
  SplitShadowMetaphor,
  StreakHeatmapCard,
  StudyPaper3D,
  SwarmToLaserViz,
  TopoJourneyMap,
  XRayLoupeCard,
  YoutubeCommentCard,
};

export {
  AnimatedCurveGauge,
  BalanceScaleViz,
  BioBatteryPulseCard,
  BlueprintStepLayout,
  CardCarousel3D,
  ChalkboardSketchCard,
  ChapterChecklistCard,
  CheatSheetSummaryCard,
  ChecklistTerminalCard,
  ComicPanelsCard,
  CoverDepthTitle,
  DailyTimelineCard,
  Day16HoursBarCard,
  DominoChainViz,
  EnergyBudgetBars,
  FlashRecapCard,
  FlipMythCard,
  ForkPathViz,
  FreezeFrameAnnotation,
  FrostedGlassCard,
  HabitLoopEscapeViz,
  IconGrid100Card,
  InfiniteMindWall,
  InternalChatUI,
  IsometricBentoWall,
  KineticPunchline,
  LiveDopamineLedger,
  LiveReframingCard,
  LockedCardsDeckCard,
  Matrix2x2Card,
  MementoMoriDotsCard,
  MentalNoiseDistortion,
  MentalSliderControl,
  MiroPostItBoard,
  MythStrikethrough,
  NeuroToggleSwitch,
  NotificationCascadeCard,
  OdometerMetricCard,
  OnionLayersZoomCard,
  OrbitalConceptHub,
  OutroEndScreen,
  OverTheShoulderHUD,
  PaperHighlightCard,
  QuickQuizCard,
  RadarSkillsCard,
  RedactedDossierCard,
  ScrambleRevealCard,
  SearchAndTimerCard,
  SplitShadowMetaphor,
  StreakHeatmapCard,
  StudyPaper3D,
  SwarmToLaserViz,
  TopoJourneyMap,
  XRayLoupeCard,
  YoutubeCommentCard,
  AnimatedClock,
  AnimatedGlobe,
  BrainVisualization,
  CrowdSimulation,
  DistributionCurve,
  LineChart,
  ProgressStairs,
  RadialProgress,
  SplitTypography,
  SpotlightCharacter,
  ThoughtLoop,
  WalkingCharacter,
};
export type { MotionSceneProps, StructuredNode } from './shared';
