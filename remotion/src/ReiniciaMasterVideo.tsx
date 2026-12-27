import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Composition,
  Sequence,
  getStaticFiles,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { useAudioData } from '@remotion/media-utils';
import { TransitionSeries, linearTiming } from '@remotion/transitions';
import { ChapterProgressHUD } from './components/ChapterProgressHUD';
import { EditorialContextPill } from './components/EditorialContextPill';
import { IntroHookOverlay } from './components/IntroHookOverlay';
import { OpenLoopBadge } from './components/OpenLoopBadge';
import { ReiniciaBoxSubtitles, resolveSubtitleAndEmphasisState } from './components/ReiniciaBoxSubtitles';
import { SFXTrigger, dbToLinear } from './components/SFXTrigger';
import { SilentCtaPill } from './components/SilentCtaPill';
import { TextureOverlayLayer } from './components/TextureOverlayLayer';
import { EmphasisLayer } from './motion-system/KineticCaptionSystem';
import { buildMotionTransition } from './motion-system/Transitions';
import { getVisualPreset } from './motion-system/presets';
import {
  BgLoopContext,
  DARK_BG,
  VideoPacingContext,
  VideoSeedContext,
  VideoThemeContext,
  VoiceAudioDataContext,
} from './components/motion/shared';
import { SceneRouter } from './SceneRouter';
import { QAGeometry } from './QAGeometry';
import type { EmphasisCue, TextAnimationKind } from './motion-system/types';
import type { MasterEditPlan, TransitionKind } from './types/master';

const MUSIC_SPEAK_VOL = dbToLinear(-17.5, 0.133); // Clean bed under narrator voice
const MUSIC_BREATH_VOL = dbToLinear(-13.5, 0.211); // +4.0 dB swell in chapter transitions & speech pauses
const MUSIC_DUCK_VOL = dbToLinear(-23.5, 0.067); // Tight duck under sub-drops
const MUSIC_MUTE_VOL = dbToLinear(-44.0, 0.006); // Dramatic silence drop (musicDrop: true)
const DUCK_FRAMES = 24;
const TRANSITION_FRAMES = 10; // 0.33s snappy intentional transition
const ACT_XFADE_FRAMES = 60; // 2.0s smooth crossfade between Acts 1, 2 & 3
// Safe ceiling for per-event <Sequence><Audio> SFX triggers (unmounted outside their 1.5s window)
const MAX_INDIVIDUAL_SFX = 64;
const MIN_SFX_GAP_FRAMES = 6;
const PRIORITY_SFX_SOUNDS = new Set(['hit.wav', 'sub_drop.wav', 'stamp_thud.wav', 'riser.wav', 'tape_stop.wav']);
const isPrioritySfx = (sound: string) =>
  PRIORITY_SFX_SOUNDS.has(sound.replace(/^sfx[\\/]/i, '').replace(/^f13p312_/, ''));

const resolveAudioSrc = (src?: string): string => {
  if (!src) return '';
  if (/^https?:\/\//i.test(src) || src.startsWith('/') || src.startsWith('data:')) return src;
  return staticFile(src);
};

const VoiceAudioProvider: React.FC<{ voiceSrc?: string; children: React.ReactNode }> = ({
  voiceSrc,
  children,
}) => {
  if (!voiceSrc) {
    return <VoiceAudioDataContext.Provider value={null}>{children}</VoiceAudioDataContext.Provider>;
  }
  return <VoiceAudioLoader src={resolveAudioSrc(voiceSrc)}>{children}</VoiceAudioLoader>;
};

const VoiceAudioLoader: React.FC<{ src: string; children: React.ReactNode }> = ({ src, children }) => {
  const audioData = useAudioData(src);
  return <VoiceAudioDataContext.Provider value={audioData}>{children}</VoiceAudioDataContext.Provider>;
};

const buildTransitionPresentation = (kind: TransitionKind) => buildMotionTransition(kind);

const ClosingFadeOverlay: React.FC<{ totalFrames: number; fadeOutFrames: number }> = ({
  totalFrames,
  fadeOutFrames,
}) => {
  const frame = useCurrentFrame();
  if (fadeOutFrames <= 1 || totalFrames <= fadeOutFrames) return null;
  const startF = Math.max(0, totalFrames - fadeOutFrames);
  if (frame < startF) return null;
  const opacity = interpolate(frame, [startF, totalFrames], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#050811',
        opacity,
        pointerEvents: 'none',
      }}
    />
  );
};

export interface ReiniciaMasterVideoProps {
  plan: MasterEditPlan;
}

export const ReiniciaMasterVideo: React.FC<ReiniciaMasterVideoProps> = ({ plan }) => {
  const fps = plan.fps > 0 ? plan.fps : 30;
  const segments = Array.isArray(plan.segments) ? plan.segments : [];
  const visualPresetSpec = getVisualPreset(plan.visualPreset);
  const resolvedCaptionConfig = React.useMemo(
    () => ({
      preset: visualPresetSpec.captionPreset,
      intensity: visualPresetSpec.motionIntensity,
      ...(plan.captionConfig || {}),
    }),
    [visualPresetSpec, plan.captionConfig]
  );

  const { duckWindows, dropWindows, breathWindows } = React.useMemo(() => {
    const ducks: Array<readonly [number, number]> = [];
    const drops: Array<readonly [number, number]> = [];
    const breaths: Array<readonly [number, number]> = [];

    const allWordSpans: Array<readonly [number, number]> = [];
    segments.forEach((seg) => {
      (seg.sfx_triggers || []).forEach((ev) => {
        if (String(ev.sound).includes('sub_drop') || seg.is_title_card) {
          const f0 = Math.max(0, Math.round(ev.at_sec * fps));
          ducks.push([f0, f0 + DUCK_FRAMES]);
        }
      });
      // Dramatic silence (musicDrop: true) — 1.65s music cut right before key impact hit
      if (seg.musicDrop) {
        const d0 = Math.max(0, Math.round(seg.start_sec * fps));
        const d1 = Math.min(Math.round((seg.end_sec - 0.15) * fps), d0 + Math.round(1.65 * fps));
        if (d1 > d0 + 12) {
          drops.push([d0, d1]);
        }
      }
      if (seg.beat_drop) {
        const m0 = Math.max(0, Math.round((seg.start_sec - 0.35) * fps));
        const m1 = Math.max(m0 + 10, Math.round((seg.end_sec - 0.20) * fps));
        drops.push([m0, m1]);
      }
      // Auto-ducking +4 dB breath swell across chapter transition pauses and Outro
      if (seg.is_chapter_start && seg.start_sec > 15) {
        const c0 = Math.max(0, Math.round((seg.start_sec - 0.25) * fps));
        const c1 = Math.round((seg.start_sec + 1.15) * fps);
        breaths.push([c0, c1]);
      }
      if (seg.remotion_component === 'OutroEndScreen') {
        breaths.push([Math.round(seg.start_sec * fps), Math.round(seg.end_sec * fps)]);
      }
      (seg.word_timestamps || []).forEach((w) => {
        allWordSpans.push([Number(w.start_sec || 0), Number(w.end_sec || 0)]);
      });
    });

    allWordSpans.sort((a, b) => a[0] - b[0]);
    for (let i = 1; i < allWordSpans.length; i++) {
      const gapStart = allWordSpans[i - 1][1];
      const gapEnd = allWordSpans[i][0];
      if (gapEnd - gapStart >= 0.8) {
        breaths.push([Math.round((gapStart + 0.08) * fps), Math.round((gapEnd - 0.08) * fps)]);
      }
    }

    return { duckWindows: ducks, dropWindows: drops, breathWindows: breaths };
  }, [segments, fps]);

  const audioTracks = plan.audio_tracks;
  const totalCompFrames = React.useMemo(() => {
    if (plan.duration_frames && plan.duration_frames > 0) return plan.duration_frames;
    const maxEnd = segments.reduce((acc, seg) => Math.max(acc, Number(seg.end_sec || 0)), 0);
    return Math.max(30, Math.ceil(maxEnd * fps));
  }, [plan.duration_frames, segments, fps]);

  const speakVol = dbToLinear(audioTracks?.music?.base_gain_db ?? -17.5, MUSIC_SPEAK_VOL);
  const breathVol = dbToLinear(audioTracks?.music?.breath_gain_db ?? -13.5, MUSIC_BREATH_VOL);
  const duckVol = dbToLinear(audioTracks?.music?.duck_gain_db ?? -23.5, MUSIC_DUCK_VOL);
  const muteDropVol = dbToLinear(audioTracks?.music?.mute_drop_db ?? -44.0, MUSIC_MUTE_VOL);
  const musicFadeIn = Math.max(0, audioTracks?.music?.fade_in_frames ?? 0);
  const musicFadeOut = Math.max(0, audioTracks?.music?.fade_out_frames ?? 0);
  const explicitDuckWindows = audioTracks?.music?.ducking_windows || [];
  const execution = plan.sound_execution;
  if (execution && !execution.ok) throw new Error('Contrato sonoro F13 bloqueado.');
  const bedSilence = (frame: number) => {
    const reductions = (execution?.events || []).filter(ev =>
      ev.kind === 'silence' && ev.start_frame <= frame && frame < ev.end_frame
    ).map(ev => {
      const edge = Math.min(1, (frame - ev.start_frame) / 3, (ev.end_frame - frame) / 3);
      return Math.pow(10, Math.min(-24, ev.gain_db) * edge / 20);
    });
    return Math.min(1, ...reductions);
  };
  const soundDesign = (plan as MasterEditPlan & {sound_design?: {
    selected?: Array<{sound: string; at_sec: number; duration_sec: number}>;
    dramatic_silences?: Array<{start: number; end: number}>;
    narrative_gain?: Array<{start: number; end: number; gain_db: number}>;
  }}).sound_design;
  const shapedGain = (frame: number, windows: Array<{start: number; end: number; gain_db?: number}>, db: number) => {
    const sec = frame / fps;
    const active = windows.find(w => sec > w.start && sec < w.end);
    if (!active) return 1;
    const weight = Math.min(1, (sec - active.start) / .10, (active.end - sec) / .10);
    return Math.pow(10, weight * (active.gain_db ?? db) / 20);
  };

  // Smooth ramp helper so auto-ducking, timeline ducking windows & silence drops never click or pop
  const masterMusicEnvelope = (frame: number): number => {
    if (audioTracks?.music?.muted) return 0;
    let fadeMult = bedSilence(frame);
    if (soundDesign && !execution) {
      fadeMult *= shapedGain(frame, soundDesign.dramatic_silences || [], -28);
      fadeMult *= shapedGain(frame, soundDesign.narrative_gain || [], -3);
    }
    if (musicFadeIn > 1 && frame < musicFadeIn) {
      fadeMult *= interpolate(frame, [0, musicFadeIn], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
    }
    if (musicFadeOut > 1 && frame > totalCompFrames - musicFadeOut) {
      fadeMult *= interpolate(frame, [totalCompFrames - musicFadeOut, totalCompFrames], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
    }
    if (execution) {
      const windows = explicitDuckWindows.filter(dw => frame >= dw.start_frame && frame < dw.end_frame);
      const targets = windows.map(dw => {
        const ramp = Math.max(1, Math.min(6, Math.floor((dw.end_frame - dw.start_frame) / 3)));
        const edge = Math.min(1, (frame - dw.start_frame) / ramp, (dw.end_frame - frame) / ramp);
        return speakVol + (Math.min(speakVol, dbToLinear(dw.target_db, duckVol)) - speakVol) * edge;
      });
      return Math.min(speakVol, ...targets) * fadeMult;
    }
    // Honor explicit Central Timeline ducking windows first
    for (const dw of explicitDuckWindows) {
      if (frame >= dw.start_frame && frame <= dw.end_frame) {
        const targetLin = dbToLinear(dw.target_db, duckVol);
        const ramp = Math.min(8, Math.max(1, Math.floor((dw.end_frame - dw.start_frame) / 4)));
        if (ramp > 1 && frame < dw.start_frame + ramp) {
          return interpolate(frame, [dw.start_frame, dw.start_frame + ramp], [speakVol, targetLin]) * fadeMult;
        }
        if (ramp > 1 && frame > dw.end_frame - ramp) {
          return interpolate(frame, [dw.end_frame - ramp, dw.end_frame], [targetLin, speakVol]) * fadeMult;
        }
        return targetLin * fadeMult;
      }
    }
    for (const [a, b] of dropWindows) {
      if (frame >= a && frame <= b) {
        if (frame < a + 5) return interpolate(frame, [a, a + 5], [speakVol, muteDropVol]) * fadeMult;
        if (frame > b - 4) return interpolate(frame, [b - 4, b], [muteDropVol, breathVol]) * fadeMult;
        return muteDropVol * fadeMult;
      }
    }
    for (const [a, b] of duckWindows) {
      if (frame >= a && frame <= b) {
        return duckVol * fadeMult;
      }
    }
    for (const [a, b] of breathWindows) {
      if (frame >= a && frame <= b) {
        const ramp = Math.min(10, Math.floor((b - a) / 3));
        if (ramp > 1 && frame < a + ramp) return interpolate(frame, [a, a + ramp], [speakVol, breathVol]) * fadeMult;
        if (ramp > 1 && frame > b - ramp) return interpolate(frame, [b - ramp, b], [breathVol, speakVol]) * fadeMult;
        return breathVol * fadeMult;
      }
    }
    return speakVol * fadeMult;
  };

  // 3-Act Crossfade weights with proportional fallback + perceptible emotional lift (Act 1 -> Act 2 -> Act 3)
  const xfadeFrames = Math.max(10, audioTracks?.music?.acts?.crossfade_frames ?? ACT_XFADE_FRAMES);
  const rawAct2 = audioTracks?.music?.acts?.act2_start_frame ?? Math.round((plan.musicActs?.act2StartSec ?? 0) * fps);
  const rawAct3 = audioTracks?.music?.acts?.act3_start_frame ?? Math.round((plan.musicActs?.act3StartSec ?? 0) * fps);
  const act2Frame =
    rawAct2 > 0 && rawAct2 < totalCompFrames - xfadeFrames
      ? rawAct2
      : Math.round(totalCompFrames * 0.28);
  const act3Frame =
    rawAct3 > act2Frame + xfadeFrames && rawAct3 < totalCompFrames - xfadeFrames
      ? rawAct3
      : Math.round(totalCompFrames * 0.65);
  const act1Vol = (frame: number): number => {
    const w = interpolate(frame, [act2Frame - xfadeFrames / 2, act2Frame + xfadeFrames / 2], [1, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    return masterMusicEnvelope(frame) * w * 0.86;
  };
  const act2Vol = (frame: number): number => {
    const fadeIn = interpolate(frame, [act2Frame - xfadeFrames / 2, act2Frame + xfadeFrames / 2], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    const fadeOut = interpolate(frame, [act3Frame - xfadeFrames / 2, act3Frame + xfadeFrames / 2], [1, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    return masterMusicEnvelope(frame) * fadeIn * fadeOut * 1.04;
  };
  const act3Vol = (frame: number): number => {
    const fadeIn = interpolate(frame, [act3Frame - xfadeFrames / 2, act3Frame + xfadeFrames / 2], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    return masterMusicEnvelope(frame) * fadeIn * 1.26;
  };

  // Separated ambient bed envelope (Etapa 5 Sound Director)
  const ambientTrack = audioTracks?.ambient;
  const ambientBaseVol = dbToLinear(ambientTrack?.gain_db ?? -32.0, 0.025);
  const ambientVol = (frame: number): number => {
    if (!ambientTrack?.enabled || ambientTrack.muted) return 0;
    const fi = Math.max(1, ambientTrack.fade_in_frames ?? 24);
    const fo = Math.max(1, ambientTrack.fade_out_frames ?? 36);
    let m = 1;
    if (frame < fi) m *= interpolate(frame, [0, fi], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
    if (frame > totalCompFrames - fo) {
      m *= interpolate(frame, [totalCompFrames - fo, totalCompFrames], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
    }
    return ambientBaseVol * m * shapedGain(frame, soundDesign?.dramatic_silences || [], -28);
  };

  // Exact frame-locked TransitionSeries durations (0-frame drift from voiceover!)
  const timelineEntries = React.useMemo(() => {
    const rawDurs = segments.map((seg, i) => {
      if (typeof seg.start_frame === 'number' && typeof seg.end_frame === 'number' && seg.end_frame > seg.start_frame) {
        return Math.max(1, seg.end_frame - seg.start_frame);
      }
      const fStart = Math.max(0, Math.round(seg.start_sec * fps));
      const fEnd =
        i < segments.length - 1
          ? Math.max(fStart + 1, Math.round(segments[i + 1].start_sec * fps))
          : Math.max(fStart + 1, Math.round(seg.end_sec * fps));
      return Math.max(1, fEnd - fStart);
    });

    return segments.map((seg, i) => {
      const nextSeg = segments[i + 1];
      const requestedTransFrames =
        typeof nextSeg?.transition_duration_frames === 'number'
          ? Math.max(0, Math.min(20, nextSeg.transition_duration_frames))
          : TRANSITION_FRAMES;
      const rawNextTransKind: TransitionKind =
        nextSeg?.transition_in &&
        nextSeg.transition_in !== 'none' &&
        nextSeg.cut_type !== 'hard_cut' &&
        requestedTransFrames > 0 &&
        rawDurs[i] > requestedTransFrames + 8 &&
        rawDurs[i + 1] > requestedTransFrames + 8
          ? nextSeg.transition_in
          : 'none';
      // Prevent semi-transparent text double-exposure between adjacent dense motion/text cards
      const bothDenseMotion =
        seg.visual_mode === 'REMOTION_COMPONENT' &&
        nextSeg?.visual_mode === 'REMOTION_COMPONENT';
      const nextTransKind: TransitionKind =
        bothDenseMotion && (rawNextTransKind === 'fade' || rawNextTransKind === 'dissolve' || rawNextTransKind === 'cross_zoom')
          ? (requestedTransFrames <= 6 ? 'none' : 'wipe')
          : rawNextTransKind;
      const transFrames = nextTransKind !== 'none' ? requestedTransFrames : 0;
      const compensatedDur = rawDurs[i] + transFrames;
      return { seg, compensatedDur, outTransition: nextTransKind, transFrames };
    });
  }, [segments, fps]);

  const allSfx = React.useMemo(() => {
    if (audioTracks?.sfx?.muted) return [];
    if (audioTracks?.sfx?.events && audioTracks.sfx.events.length > 0) {
      return audioTracks.sfx.events.map((ev) => ({
        atFrame: Math.max(0, Math.round(ev.at_frame)),
        sound: String(ev.sound || ''),
        volume: Number(ev.volume_db ?? -16),
      }));
    }
    const list: Array<{ atFrame: number; sound: string; volume: number }> = [];
    segments.forEach((seg) => {
      (seg.sfx_triggers || []).forEach((ev) => {
        list.push({
          atFrame: Math.max(0, Math.round(Number(ev.at_sec || 0) * fps)),
          sound: String(ev.sound || ''),
          volume: Number(ev.volume ?? -16),
        });
      });
    });
    return list;
  }, [audioTracks, segments, fps]);

  const renderIndividualSfx = !execution && !plan.sfxMixSrc && !audioTracks?.sfx?.muted;
  const sfxToMount = React.useMemo(() => {
    if (!renderIndividualSfx || allSfx.length === 0) return [];
    // Sort chronologically, deduplicate overlapping non-priority SFX (<6 frames) to avoid clipping/stacking,
    // and cap safely at MAX_INDIVIDUAL_SFX (64) distributed evenly across the full timeline if exceeded.
    const sorted = [...allSfx].sort((a, b) => a.atFrame - b.atFrame);
    const filtered: Array<{ atFrame: number; sound: string; volume: number }> = [];
    for (const ev of sorted) {
      const prev = filtered[filtered.length - 1];
      if (prev && ev.atFrame - prev.atFrame < MIN_SFX_GAP_FRAMES) {
        const evPri = isPrioritySfx(ev.sound);
        const prevPri = isPrioritySfx(prev.sound);
        if (evPri && !prevPri) {
          filtered[filtered.length - 1] = ev;
        }
        continue;
      }
      filtered.push(ev);
    }
    if (filtered.length <= MAX_INDIVIDUAL_SFX) return filtered;
    // Uniform temporal sampling so late-video payoff/resolution SFX are never truncated
    const step = (filtered.length - 1) / (MAX_INDIVIDUAL_SFX - 1);
    const sampled: Array<{ atFrame: number; sound: string; volume: number }> = [];
    for (let i = 0; i < MAX_INDIVIDUAL_SFX; i++) {
      sampled.push(filtered[Math.round(i * step)]);
    }
    return sampled;
  }, [renderIndividualSfx, allSfx]);

  // Merge plan.emphasisCues and plan.kinetic_typography_cues into one deduplicated EmphasisLayer feed
  const mergedEmphasisCues = React.useMemo<EmphasisCue[]>(() => {
    const out: EmphasisCue[] = [];
    const baseEmph = Array.isArray(plan.emphasisCues) ? plan.emphasisCues : [];
    for (const c of baseEmph) {
      if (c && c.text && Number(c.endMs) > Number(c.startMs)) {
        out.push(c);
      }
    }
    const kinCues = Array.isArray(plan.kinetic_typography_cues) ? plan.kinetic_typography_cues : [];
    for (let idx = 0; idx < kinCues.length; idx++) {
      const kc = kinCues[idx];
      if (!kc || !kc.text) continue;
      const startMs =
        typeof kc.start_ms === 'number' && Number.isFinite(kc.start_ms)
          ? kc.start_ms
          : Math.round((Number(kc.start_frame || 0) / fps) * 1000);
      const endMs =
        typeof kc.end_ms === 'number' && Number.isFinite(kc.end_ms)
          ? kc.end_ms
          : Math.round((Number(kc.end_frame || 0) / fps) * 1000);
      if (endMs <= startMs) continue;
      const normText = String(kc.text).trim().toUpperCase();
      const duplicate = out.some(
        (ex) =>
          String(ex.text || '').trim().toUpperCase() === normText &&
          Math.abs(ex.startMs - startMs) <= 450
      );
      if (duplicate) continue;
      out.push({
        id: kc.id || `kin_${idx + 1}`,
        text: String(kc.text).trim(),
        startMs,
        endMs,
        color: kc.color || '#00F5D4',
        secondaryColor: '#FFFFFF',
        layout: 'corner_stamp',
        animation: (kc.animation as TextAnimationKind) || 'pop',
      });
    }
    out.sort((a, b) => a.startMs - b.startMs);
    return out;
  }, [plan.emphasisCues, plan.kinetic_typography_cues, fps]);

  const effectiveVoiceSrc = audioTracks?.voice?.src || plan.voiceSrc;
  const voiceGainLin = audioTracks?.voice?.muted ? 0 : dbToLinear(audioTracks?.voice?.gain_db ?? 0, 1);

  return (
    <VideoThemeContext.Provider value={plan.theme || 'focus'}>
      <VideoPacingContext.Provider value={plan.pacing || 'dinamico'}>
        <VideoSeedContext.Provider value={plan.videoSeed || 'reinicia-v1'}>
          <BgLoopContext.Provider value={plan.bgLoopSrc || ''}>
            <VoiceAudioProvider voiceSrc={effectiveVoiceSrc}>
            <AbsoluteFill style={{ backgroundColor: DARK_BG }}>
              {plan.qa_capture ? <QAGeometry /> : null}
              <TransitionSeries>
                {timelineEntries.map(({ seg, compensatedDur, outTransition, transFrames }) => {
                  const pres = outTransition !== 'none' ? buildTransitionPresentation(outTransition) : null;
                  return (
                    <React.Fragment key={seg.scene_id}>
                      <TransitionSeries.Sequence durationInFrames={compensatedDur}>
                        <SceneRouter segment={seg} />
                      </TransitionSeries.Sequence>
                      {pres && transFrames > 0 ? (
                        <TransitionSeries.Transition
                          // eslint-disable-next-line @typescript-eslint/no-explicit-any
                          presentation={pres as any}
                          timing={linearTiming({ durationInFrames: transFrames })}
                        />
                      ) : null}
                    </React.Fragment>
                  );
                })}
              </TransitionSeries>

              {plan.introMode !== 'none' && Boolean(segments[0]?.title?.trim()) ? (
                <IntroHookOverlay
                  variant={plan.introVariant}
                  hookText={segments[0]?.title}
                  accent={segments[0]?.theme_color || '#00F5D4'}
                />
              ) : null}
              <TextureOverlayLayer variant={plan.textureOverlay || 'film_grain'} />
              <EditorialContextPill segments={segments} />
              <OpenLoopBadge openLoop={plan.openLoop} />
              <SilentCtaPill triggerSec={plan.silentCtaSec} />
              <ChapterProgressHUD chapters={plan.chapters} segments={segments} hudStyle={plan.hudStyle} />
              {execution ? <DirectedSubtitleRail execution={execution} segments={segments}
                config={resolvedCaptionConfig} emphasis={mergedEmphasisCues} /> : <ReiniciaBoxSubtitles
                segments={segments}
                maxWordsPerLine={4}
                captionConfig={plan.captionConfig || plan.visualPreset || mergedEmphasisCues.length > 0 ? resolvedCaptionConfig : undefined}
                emphasisCues={mergedEmphasisCues}
              />}

              {effectiveVoiceSrc && voiceGainLin > 0 ? (
                execution ? (
                  <Sequence from={0} durationInFrames={Math.max(1, audioTracks?.voice?.end_frame || totalCompFrames)}>
                    <Audio src={resolveAudioSrc(effectiveVoiceSrc)} volume={voiceGainLin} />
                  </Sequence>
                ) : <Audio src={resolveAudioSrc(effectiveVoiceSrc)} volume={voiceGainLin} />
              ) : null}
              {plan.musicActs && !audioTracks?.music?.muted ? (
                <>
                  <Audio src={resolveAudioSrc(plan.musicActs.act1)} loop loopVolumeCurveBehavior={execution ? 'extend' : 'repeat'} volume={act1Vol} />
                  <Audio src={resolveAudioSrc(plan.musicActs.act2)} loop loopVolumeCurveBehavior={execution ? 'extend' : 'repeat'} volume={act2Vol} />
                  <Audio src={resolveAudioSrc(plan.musicActs.act3)} loop loopVolumeCurveBehavior={execution ? 'extend' : 'repeat'} volume={act3Vol} />
                </>
              ) : plan.musicSrc && !audioTracks?.music?.muted ? (
                <Audio src={resolveAudioSrc(plan.musicSrc)} loop loopVolumeCurveBehavior={execution ? 'extend' : 'repeat'} volume={masterMusicEnvelope} />
              ) : null}
              {ambientTrack?.enabled && ambientTrack.src && !ambientTrack.muted ? (
                <Audio src={resolveAudioSrc(ambientTrack.src)} loop loopVolumeCurveBehavior={execution ? 'extend' : 'repeat'} volume={(frame) => ambientVol(frame) * bedSilence(frame)} />
              ) : null}
              {!execution && plan.sfxMixSrc && !audioTracks?.sfx?.muted ? <Audio src={resolveAudioSrc(plan.sfxMixSrc)} /> : null}

              {execution?.events.filter(ev =>
                ev.asset && (ev.kind === 'music' ? !audioTracks?.music?.muted :
                  ev.kind === 'ambient' ? !audioTracks?.ambient?.muted : !audioTracks?.sfx?.muted)
              ).map((ev, idx) => {
                const durationInFrames = ev.end_frame - ev.start_frame;
                const bed = ev.kind === 'music' || ev.kind === 'ambient';
                return (
                  <Sequence key={`f13-sound-${idx}`} from={ev.start_frame} durationInFrames={durationInFrames}>
                    <Audio src={resolveAudioSrc(ev.asset)} loop={bed} loopVolumeCurveBehavior="extend" volume={(local) => {
                      const fade = Math.max(0, Math.min(1, (local + 1) / (bed ? 8 : 2), (durationInFrames - local) / (bed ? 8 : 2)));
                      const global = local + ev.start_frame;
                      const gain = ev.kind === 'music' ? masterMusicEnvelope(global) / Math.max(speakVol, .001)
                        : ev.kind === 'ambient' ? bedSilence(global) : 1;
                      return fade * gain * Math.pow(10, Math.min(ev.gain_db, bed ? -18 : -12) / 20);
                    }} />
                  </Sequence>
                );
              })}
              {sfxToMount.map((ev, idx) => (
                <SFXTrigger
                  key={`sfx-${idx}-${ev.atFrame}`}
                  atFrame={ev.atFrame}
                  sound={ev.sound}
                  volume={ev.volume}
                  durationInFrames={(() => {
                    const cue = soundDesign?.selected?.find(item => item.sound.split('/').pop() === ev.sound.split('/').pop()
                      && Math.abs(item.at_sec * fps - ev.atFrame) <= 4);
                    return cue ? Math.ceil(cue.duration_sec * fps) : undefined;
                  })()}
                />
              ))}
              {plan.closing_plan?.enabled && Number(plan.closing_plan.visual_fade_out_frames || 0) > 1 ? (
                <ClosingFadeOverlay
                  totalFrames={totalCompFrames}
                  fadeOutFrames={Number(plan.closing_plan.visual_fade_out_frames)}
                />
              ) : null}
            </AbsoluteFill>
            </VoiceAudioProvider>
          </BgLoopContext.Provider>
        </VideoSeedContext.Provider>
      </VideoPacingContext.Provider>
    </VideoThemeContext.Provider>
  );
};

const DirectedSubtitleRail: React.FC<{
  execution: NonNullable<MasterEditPlan['sound_execution']>;
  segments: MasterEditPlan['segments'];
  config: MasterEditPlan['captionConfig'];
  emphasis: NonNullable<MasterEditPlan['emphasisCues']>;
}> = ({execution, segments, config, emphasis}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const now = frame / fps;
  const cue = execution.captions.find(row => row.start <= now && now < row.end);
  const active = segments.find(scene => scene.start_sec <= now && now < scene.end_sec) || null;
  const state = resolveSubtitleAndEmphasisState(active, config);
  const emphasisLayer = <EmphasisLayer cues={emphasis} enabled={state.showEmphasis}
    intensity={state.mergedCfg.intensity} cornerTopOffset={state.cornerTopOffset} cornerRightOffset={state.cornerRightOffset} />;
  if (!cue || state.suppressCaptions) return emphasisLayer;
  const vertical = height > width;
  const visualWeight = active?.visual_intensity === 'high' || active?.visual_intensity === 'peak' ? 1.07 : 1;
  const fontSize = Math.round(width * (vertical ? .049 : .024) * visualWeight);
  const tokens = cue.text.split(/(\s+)/);
  let index = 0;
  const opacity = state.isStaticScene || state.mergedCfg.animationsEnabled === false ? 1
    : Math.min(1, .65 + (now - cue.start) * 12);
  return (
    <>{emphasisLayer}<div data-f13-role="caption" style={{
      position: 'absolute', bottom: vertical ? '16%' : '7%', left: vertical ? '8%' : '10%',
      right: vertical ? '12%' : '10%', textAlign: 'center', fontFamily: 'Inter, sans-serif',
      fontWeight: 750, fontSize, lineHeight: 1.24, color: '#fff', zIndex: 2000,
      pointerEvents: 'none', opacity,
    }}>
      <div style={{
        display: 'inline-block', padding: '.22em .6em', borderRadius: '.25em', background: '#090d16ee',
        boxSizing: 'border-box', whiteSpace: 'pre-wrap', overflowWrap: 'anywhere', maxWidth: '100%',
        borderBottom: `2px solid ${cue.color}`,
      }}>
        {tokens.map((token, i) => {
          if (token.trim() === '') return token;
          const word = cue.words[index++];
          const active = word && word.start_sec <= now && now < word.end_sec;
          return <span key={i} style={{color: active ? cue.color : '#fff'}}>{token}</span>;
        })}
      </div>
    </div></>
  );
};

const EMPTY_MASTER_PLAN: MasterEditPlan = {
  fps: 30,
  width: 1920,
  height: 1080,
  introMode: 'direct',
  segments: [],
};

export const ReiniciaMasterComposition: React.FC = () => (
  <Composition
    id="ReiniciaMaster"
    component={ReiniciaMasterVideo as unknown as React.FC<Record<string, unknown>>}
    width={1920}
    height={1080}
    fps={30}
    durationInFrames={900}
    defaultProps={{ plan: EMPTY_MASTER_PLAN } as unknown as Record<string, unknown>}
    calculateMetadata={async ({ props }) => {
      const incoming = (props as unknown as Partial<ReiniciaMasterVideoProps>)?.plan;
      let plan: MasterEditPlan =
        incoming && Array.isArray(incoming.segments) ? incoming : EMPTY_MASTER_PLAN;

      if (
        plan.segments.length === 0 &&
        getStaticFiles().some((f) => f.name === 'master-plan.json')
      ) {
        try {
          const resp = await fetch(staticFile('master-plan.json'));
          if (resp.ok) {
            const loaded = (await resp.json()) as MasterEditPlan;
            if (loaded && Array.isArray(loaded.segments) && loaded.segments.length > 0) {
              plan = loaded;
            }
          }
        } catch {
          // Keep empty fallback
        }
      }

      const fps = plan.fps > 0 ? plan.fps : 30;
      const maxEndSec = plan.segments.reduce((acc, seg) => Math.max(acc, Number(seg.end_sec || 0)), 0);
      const durationInFrames = Math.max(1, plan.duration_frames || Math.round(maxEndSec * fps));
      return {
        durationInFrames,
        fps,
        width: plan.width || 1920,
        height: plan.height || 1080,
        props: { plan },
      };
    }}
  />
);
