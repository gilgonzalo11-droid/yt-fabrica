import type React from 'react';
import type { MotionSceneProps } from '../shared';
import { CrowdSimulation, SpotlightCharacter, WalkingCharacter } from './CharacterScenes';
import {
  BrainVisualization,
  DistributionCurve,
  LineChart,
  RadialProgress,
  ThoughtLoop,
} from './MindAndDataScenes';
import {
  AnimatedClock,
  AnimatedGlobe,
  ProgressStairs,
  SplitTypography,
} from './NarrativeAndWorldScenes';

export type ProceduralComponentName =
  | 'CrowdSimulation'
  | 'SpotlightCharacter'
  | 'WalkingCharacter'
  | 'BrainVisualization'
  | 'ThoughtLoop'
  | 'DistributionCurve'
  | 'RadialProgress'
  | 'LineChart'
  | 'ProgressStairs'
  | 'AnimatedClock'
  | 'AnimatedGlobe'
  | 'SplitTypography';

export const PROCEDURAL_MOTION_COMPONENTS: Record<
  ProceduralComponentName,
  React.FC<MotionSceneProps>
> = {
  CrowdSimulation,
  SpotlightCharacter,
  WalkingCharacter,
  BrainVisualization,
  ThoughtLoop,
  DistributionCurve,
  RadialProgress,
  LineChart,
  ProgressStairs,
  AnimatedClock,
  AnimatedGlobe,
  SplitTypography,
};

export {
  CrowdSimulation,
  SpotlightCharacter,
  WalkingCharacter,
  BrainVisualization,
  ThoughtLoop,
  DistributionCurve,
  RadialProgress,
  LineChart,
  ProgressStairs,
  AnimatedClock,
  AnimatedGlobe,
  SplitTypography,
};
