import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { Player, type PlayerRef } from '@remotion/player';
import { ReiniciaMasterVideo } from '../ReiniciaMasterVideo';
import type { MasterEditPlan } from '../types/master';

/**
 * Embedded @remotion/player Preview Component mounted inside existing dashboard.py.
 *
 * Uses the EXACT SAME ReiniciaMasterVideo component and Central Timeline v2 JSON (`plan`)
 * as the final Remotion CLI render — guaranteeing 1:1 visual, subtitle, transition, and
 * multitrack audio parity without spawning a parallel app or full NLE editor.
 */

declare global {
  interface Window {
    ReiniciaTimelinePlayer?: {
      mount: (
        container: HTMLElement,
        plan: MasterEditPlan,
        callbacks?: PlayerCallbacks
      ) => {
        updatePlan: (nextPlan: MasterEditPlan) => void;
        seekToFrame: (frame: number) => void;
        togglePlay: () => void;
        unmount: () => void;
      };
      normalizePlan: (rawPlan: MasterEditPlan | null | undefined) => MasterEditPlan;
      version: string;
    };
  }
}

export interface PlayerCallbacks {
  onFrameChange?: (frame: number, sec: number, activeSceneId: string) => void;
}

const formatTimecode = (frame: number, fps: number): string => {
  const totalMs = Math.max(0, Math.round((frame / Math.max(1, fps)) * 1000));
  const mins = Math.floor(totalMs / 60000);
  const secs = Math.floor((totalMs % 60000) / 1000);
  const ms = totalMs % 1000;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}.${String(ms).padStart(3, '0')}`;
};

/**
 * Pure non-mutating compatibility adapter (P1.2.3):
 * - Preserves all Timeline Central v2 & P1.2/P1.2.2 fields intact (camera_motion,
 *   kinetic_typography_cues, visual_preset, visual_intensity, motion_design_profile_applied,
 *   DualSplit5050 compare_character/compare_image_src, audio_tracks, >24 SFX, etc.).
 * - Supports optional snake_case top-level aliases and legacy/historical plans without altering
 *   the original project files or caller payload.
 */
const normalizePlanForPlayer = (rawPlan: MasterEditPlan | null | undefined): MasterEditPlan => {
  const base = (rawPlan && typeof rawPlan === 'object' ? rawPlan : {}) as MasterEditPlan & Record<string, unknown>;
  const fps = typeof base.fps === 'number' && Number.isFinite(base.fps) && base.fps > 0 ? base.fps : 30;
  const rawSegments = Array.isArray(base.segments) ? base.segments : [];
  const segments = rawSegments.map((seg) => {
    const hasStartSec = typeof seg.start_sec === 'number' && Number.isFinite(seg.start_sec);
    const hasEndSec = typeof seg.end_sec === 'number' && Number.isFinite(seg.end_sec);
    if (hasStartSec && hasEndSec) return seg;
    const derivedStartSec =
      hasStartSec
        ? seg.start_sec
        : typeof seg.start_frame === 'number' && Number.isFinite(seg.start_frame)
          ? seg.start_frame / fps
          : 0;
    const derivedEndSec =
      hasEndSec
        ? seg.end_sec
        : typeof seg.end_frame === 'number' && Number.isFinite(seg.end_frame)
          ? seg.end_frame / fps
          : derivedStartSec + 1;
    return { ...seg, start_sec: derivedStartSec, end_sec: derivedEndSec };
  });
  const visualPreset =
    base.visualPreset ??
    (typeof base.visual_preset === 'string' && base.visual_preset ? (base.visual_preset as MasterEditPlan['visualPreset']) : undefined);
  const captionConfig =
    base.captionConfig ??
    (base.caption_config && typeof base.caption_config === 'object'
      ? (base.caption_config as MasterEditPlan['captionConfig'])
      : undefined);
  const emphasisCues =
    base.emphasisCues ??
    (Array.isArray(base.emphasis_cues) ? (base.emphasis_cues as MasterEditPlan['emphasisCues']) : undefined);

  return {
    ...base,
    fps,
    segments,
    ...(visualPreset !== undefined ? { visualPreset } : {}),
    ...(captionConfig !== undefined ? { captionConfig } : {}),
    ...(emphasisCues !== undefined ? { emphasisCues } : {}),
  };
};

const findSceneAtFrame = (segments: MasterEditPlan['segments'], frame: number, fps: number) => {
  const sec = frame / Math.max(1, fps);
  return (
    segments.find((s) => {
      if (typeof s.start_frame === 'number' && typeof s.end_frame === 'number') {
        return frame >= s.start_frame && frame < s.end_frame;
      }
      return sec >= Number(s.start_sec || 0) && sec < Number(s.end_sec || 0);
    }) || segments[0]
  );
};

const TimelinePlayerView: React.FC<{
  plan: MasterEditPlan;
  onRefReady?: (ref: PlayerRef | null) => void;
  callbacks?: PlayerCallbacks;
}> = ({ plan: rawPlan, onRefReady, callbacks }) => {
  const plan = useMemo(() => normalizePlanForPlayer(rawPlan), [rawPlan]);
  const playerRef = useRef<PlayerRef>(null);
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(false);

  const fps = plan.fps > 0 ? plan.fps : 30;
  const durationInFrames = useMemo(() => {
    if (plan.duration_frames && plan.duration_frames > 0) return plan.duration_frames;
    const maxEnd = (plan.segments || []).reduce((acc, s) => {
      if (typeof s.end_frame === 'number' && s.end_frame > 0) {
        return Math.max(acc, s.end_frame / fps);
      }
      return Math.max(acc, Number(s.end_sec || 0));
    }, 1);
    return Math.max(30, Math.ceil(maxEnd * fps));
  }, [plan, fps]);

  const activeScene = useMemo(() => {
    return findSceneAtFrame(plan.segments || [], frame, fps);
  }, [plan.segments, frame, fps]);

  useEffect(() => {
    onRefReady?.(playerRef.current);
  }, [onRefReady]);

  useEffect(() => {
    const p = playerRef.current;
    if (!p) return;
    const onFrame = () => {
      const f = p.getCurrentFrame();
      setFrame(f);
      const sec = f / fps;
      const sc = findSceneAtFrame(plan.segments || [], f, fps);
      callbacks?.onFrameChange?.(f, sec, sc?.scene_id || '');
    };
    const onPlay = () => setPlaying(true);
    const onPause = () => setPlaying(false);
    p.addEventListener('frameupdate', onFrame);
    p.addEventListener('play', onPlay);
    p.addEventListener('pause', onPause);
    return () => {
      p.removeEventListener('frameupdate', onFrame);
      p.removeEventListener('play', onPlay);
      p.removeEventListener('pause', onPause);
    };
  }, [fps, plan.segments, callbacks]);

  const togglePlay = () => {
    const p = playerRef.current;
    if (!p) return;
    if (playing) p.pause();
    else p.play();
  };

  const seekFrame = (f: number) => {
    const clamped = Math.max(0, Math.min(durationInFrames - 1, Math.round(f)));
    playerRef.current?.seekTo(clamped);
    setFrame(clamped);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10, fontFamily: 'Inter, system-ui, sans-serif' }}>
      <div
        style={{
          position: 'relative',
          width: '100%',
          aspectRatio: '16 / 9',
          borderRadius: 12,
          overflow: 'hidden',
          border: '1px solid #222E42',
          background: '#070A0F',
        }}
      >
        <Player
          ref={playerRef}
          component={ReiniciaMasterVideo as unknown as React.FC<Record<string, unknown>>}
          inputProps={{ plan }}
          durationInFrames={durationInFrames}
          compositionWidth={plan.width || 1920}
          compositionHeight={plan.height || 1080}
          fps={fps}
          numberOfSharedAudioTags={16}
          style={{ width: '100%', height: '100%' }}
          controls
          acknowledgeRemotionLicense
        />
      </div>

      {/* Synchronized Transport & Active Scene Readout */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          gap: 10,
          padding: '8px 12px',
          borderRadius: 10,
          background: '#0E141E',
          border: '1px solid #222E42',
          fontSize: 12,
          color: '#E2E8F0',
        }}
      >
        <button
          type="button"
          onClick={togglePlay}
          style={{
            padding: '5px 12px',
            borderRadius: 7,
            border: '1px solid #00F5D4',
            background: playing ? '#1e293b' : '#00F5D4',
            color: playing ? '#00F5D4' : '#070A0F',
            fontWeight: 800,
            cursor: 'pointer',
          }}
        >
          {playing ? '⏸ Pausar' : '▶ Previsualizar'}
        </button>
        <input
          type="range"
          min={0}
          max={Math.max(1, durationInFrames - 1)}
          value={frame}
          onChange={(e) => seekFrame(Number(e.target.value))}
          style={{ flex: 1, minWidth: 140, accentColor: '#00F5D4' }}
        />
        <span style={{ fontFamily: 'Consolas, monospace', color: '#00F5D4', fontWeight: 700 }}>
          {formatTimecode(frame, fps)} · f{frame}/{durationInFrames}
        </span>
        {activeScene ? (
          <span
            style={{
              fontFamily: 'Consolas, monospace',
              fontSize: 11,
              padding: '3px 8px',
              borderRadius: 999,
              background: '#151D29',
              border: `1px solid ${activeScene.theme_color || '#00F5D4'}`,
              color: activeScene.theme_color || '#00F5D4',
            }}
          >
            {activeScene.scene_id} · {activeScene.narrative_unit || 'ESCENA'} · {activeScene.cut_type || 'cut'}
          </span>
        ) : null}
      </div>

      {/* Clickable Scene Timeline Strip */}
      <div style={{ display: 'flex', gap: 6, overflowX: 'auto', paddingBottom: 4 }}>
        {(plan.segments || []).map((seg) => {
          const isCur = activeScene?.scene_id === seg.scene_id;
          const startF = typeof seg.start_frame === 'number' ? seg.start_frame : Math.round(seg.start_sec * fps);
          return (
            <button
              key={seg.scene_id}
              type="button"
              onClick={() => seekFrame(startF)}
              style={{
                flexShrink: 0,
                textAlign: 'left',
                padding: '6px 10px',
                borderRadius: 8,
                cursor: 'pointer',
                background: isCur ? 'rgba(0,245,212,0.16)' : '#111827',
                border: `1.5px solid ${isCur ? seg.theme_color || '#00F5D4' : '#243247'}`,
                color: '#F1F5F9',
                fontSize: 11,
              }}
            >
              <div style={{ fontWeight: 800, color: seg.theme_color || '#00F5D4' }}>
                {seg.narrative_unit || seg.scene_id} ({seg.cut_type || 'cut'})
              </div>
              <div style={{ color: '#94A3B8', fontSize: 10 }}>
                {seg.remotion_component || seg.visual_mode} · {Number(seg.start_sec ?? 0).toFixed(1)}s–{Number(seg.end_sec ?? 0).toFixed(1)}s
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
};

// Ensure Remotion staticFile() resolves via Flask's safe /remotion-public route inside the Dashboard
if (typeof window !== 'undefined' && !window.remotion_staticBase) {
  window.remotion_staticBase = '/remotion-public';
}

const roots = new WeakMap<HTMLElement, Root>();

if (typeof window !== 'undefined') {
  window.ReiniciaTimelinePlayer = {
    version: '4.0.544-react19',
    normalizePlan: normalizePlanForPlayer,
    mount(container: HTMLElement, initialPlan: MasterEditPlan, callbacks?: PlayerCallbacks) {
      let currentPlan = initialPlan;
      let playerRef: PlayerRef | null = null;
      let root = roots.get(container);
      if (!root) {
        root = createRoot(container);
        roots.set(container, root);
      }

      const renderCurrent = () => {
        root?.render(
          <TimelinePlayerView
            plan={currentPlan}
            callbacks={callbacks}
            onRefReady={(r) => {
              playerRef = r;
            }}
          />
        );
      };
      renderCurrent();

      return {
        updatePlan(nextPlan: MasterEditPlan) {
          currentPlan = nextPlan;
          renderCurrent();
        },
        seekToFrame(frame: number) {
          playerRef?.seekTo(Math.max(0, Math.round(frame)));
        },
        togglePlay() {
          if (!playerRef) return;
          if (playerRef.isPlaying()) playerRef.pause();
          else playerRef.play();
        },
        unmount() {
          root?.unmount();
          roots.delete(container);
        },
      };
    },
  };
}
