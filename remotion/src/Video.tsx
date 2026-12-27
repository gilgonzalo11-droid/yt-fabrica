import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Loop,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { INTRO, Intro } from "./Intro";

export interface Scene {
  tipo: "img" | "clip" | "cita";
  src?: string;
  audio?: string;
  texto?: string;
  text?: string;
  autor?: string;
  frames?: number;
  clipFrames?: number;
}

export interface SubtitleCue {
  from: number;
  durationInFrames: number;
  texto: string;
}

export interface VideoProps {
  titulo?: string;
  sub?: string;
  subtitulo?: string;
  musica?: string;
  voz?: string;
  job?: string;
  subtitulos?: SubtitleCue[];
  escenas: Scene[];
}

export const sceneDurationFrames = (scene: Scene): number => {
  const n = Number(scene.frames);
  return Number.isFinite(n) && n > 0 ? Math.round(n) : 150;
};

interface SubsProps {
  texto: string;
  totalFrames: number;
}

export const Subs: React.FC<SubsProps> = ({ texto, totalFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const words = texto.trim().split(/\s+/).filter(Boolean);
  if (words.length === 0 || totalFrames <= 0) return null;

  const usableFrames = Math.max(1, totalFrames);
  const framesPerWord = usableFrames / words.length;
  const activeIdx = Math.min(
    words.length - 1,
    Math.max(0, Math.floor(frame / Math.max(0.01, framesPerWord)))
  );

  const blockStart = Math.floor(activeIdx / 5) * 5;
  const blockWords = words.slice(blockStart, blockStart + 5);

  return (
    <div
      style={{
        position: "absolute",
        bottom: 90,
        left: 100,
        right: 100,
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        flexWrap: "wrap",
        gap: "12px 18px",
        zIndex: 20,
        pointerEvents: "none",
      }}
    >
      {blockWords.map((word, offset) => {
        const globalIdx = blockStart + offset;
        const isActive = globalIdx === activeIdx;
        const wordStartFrame = Math.floor(globalIdx * framesPerWord);
        const pop = isActive
          ? spring({
              frame: Math.max(0, frame - wordStartFrame),
              fps,
              config: { damping: 10, stiffness: 220 },
            })
          : 0;
        const scale = isActive ? interpolate(pop, [0, 1], [1.0, 1.12]) : 1;

        return (
          <span
            key={globalIdx}
            style={{
              display: "inline-block",
              fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif",
              fontSize: 62,
              fontWeight: 800,
              lineHeight: 1.15,
              color: isActive ? "#f5c542" : "#ffffff",
              transform: `scale(${scale})`,
              textShadow:
                "0 4px 12px rgba(0,0,0,0.95), 0 0 4px rgba(0,0,0,0.95), 2px 2px 0 #000, -2px -2px 0 #000",
            }}
          >
            {word}
          </span>
        );
      })}
    </div>
  );
};

interface MusicaProps {
  src: string;
  escenas: Scene[];
  introFrames: number;
  totalFrames: number;
  hasMasterVoice?: boolean;
}

export const Musica: React.FC<MusicaProps> = ({
  src,
  escenas,
  introFrames,
  totalFrames,
  hasMasterVoice = false,
}) => {
  const segments = React.useMemo(() => {
    const list: Array<{ from: number; to: number; targetVol: number }> = [];
    let cursor = 0;
    if (introFrames > 0) {
      list.push({ from: 0, to: introFrames, targetVol: 0.2 });
      cursor = introFrames;
    }
    for (const sc of escenas) {
      const dur = sceneDurationFrames(sc);
      const hasVoice = Boolean((hasMasterVoice || sc.audio) && sc.tipo !== "cita");
      list.push({
        from: cursor,
        to: cursor + dur,
        targetVol: hasVoice ? 0.08 : 0.2,
      });
      cursor += dur;
    }
    return list;
  }, [escenas, introFrames, hasMasterVoice]);

  return (
    <Audio
      src={staticFile(src)}
      loop
      volume={(f) => {
        let baseVol = 0.2;
        for (const seg of segments) {
          if (f >= seg.from && f < seg.to) {
            baseVol = seg.targetVol;
            break;
          }
        }

        const fadeIn = interpolate(f, [0, 60], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });

        const fadeOutStart = Math.max(0, totalFrames - 90);
        const fadeOut =
          totalFrames > 90
            ? interpolate(f, [fadeOutStart, totalFrames], [1, 0], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              })
            : 1;

        return baseVol * fadeIn * fadeOut;
      }}
    />
  );
};

const SceneItem: React.FC<{ scene: Scene; durationFrames: number; suppressSubs?: boolean }> = ({
  scene,
  durationFrames,
  suppressSubs = false,
}) => {
  const frame = useCurrentFrame();
  const fadeLen = Math.min(10, Math.max(1, Math.floor(durationFrames / 3)));

  const opacityIn = interpolate(frame, [0, fadeLen], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const opacityOut = interpolate(
    frame,
    [Math.max(fadeLen, durationFrames - fadeLen), durationFrames],
    [1, 0],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );
  const sceneOpacity = opacityIn * opacityOut;

  const kenBurnsScale = interpolate(frame, [0, durationFrames], [1, 1.1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const clipLoopDuration = Math.max(1, Number(scene.clipFrames) || durationFrames);

  return (
    <AbsoluteFill style={{ opacity: sceneOpacity, backgroundColor: "#050508" }}>
      {scene.tipo === "img" && scene.src ? (
        <AbsoluteFill style={{ overflow: "hidden" }}>
          <Img
            src={staticFile(scene.src)}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `scale(${kenBurnsScale})`,
              filter: "contrast(1.06) saturate(1.1)",
            }}
          />
        </AbsoluteFill>
      ) : null}

      {scene.tipo === "clip" && scene.src ? (
        <AbsoluteFill style={{ overflow: "hidden" }}>
          <Loop durationInFrames={clipLoopDuration}>
            <OffthreadVideo
              src={staticFile(scene.src)}
              muted
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
              }}
            />
          </Loop>
        </AbsoluteFill>
      ) : null}

      {scene.tipo === "cita" ? (
        <AbsoluteFill
          style={{
            background: "linear-gradient(135deg, #12121f, #2a1b3d)",
            justifyContent: "center",
            alignItems: "center",
            padding: "0 140px",
            textAlign: "center",
            fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif",
          }}
        >
          <div
            style={{
              width: 96,
              height: 5,
              borderRadius: 999,
              backgroundColor: "#f5c542",
              marginBottom: 40,
            }}
          />
          <p
            style={{
              margin: 0,
              color: "#ffffff",
              fontSize: 80,
              fontWeight: 700,
              lineHeight: 1.24,
              textShadow: "0 10px 30px rgba(0, 0, 0, 0.65)",
            }}
          >
            {scene.text ?? scene.texto ?? ""}
          </p>
          {scene.autor ? (
            <span
              style={{
                marginTop: 34,
                color: "#f5c542",
                fontSize: 34,
                fontWeight: 600,
                letterSpacing: "0.04em",
              }}
            >
              — {scene.autor}
            </span>
          ) : null}
        </AbsoluteFill>
      ) : null}

      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.58) 100%)",
          pointerEvents: "none",
          zIndex: 10,
        }}
      />

      {scene.audio ? <Audio src={staticFile(scene.audio)} /> : null}

      {!suppressSubs && scene.tipo !== "cita" && (scene.text ?? scene.texto) ? (
        <Subs texto={(scene.text ?? scene.texto) as string} totalFrames={durationFrames} />
      ) : null}
    </AbsoluteFill>
  );
};

export const Video: React.FC<VideoProps> = ({
  titulo,
  sub,
  subtitulo,
  musica,
  voz,
  subtitulos = [],
  escenas = [],
}) => {
  const introFrames = titulo ? INTRO : 0;
  let offset = introFrames;

  const timeline = escenas.map((scene, index) => {
    const dur = sceneDurationFrames(scene);
    const from = offset;
    offset += dur;
    return { scene, dur, from, index };
  });

  const totalFrames = Math.max(1, offset);
  const bodyFrames = Math.max(1, totalFrames - introFrames);
  const hasGlobalSubs = Array.isArray(subtitulos) && subtitulos.length > 0;

  return (
    <AbsoluteFill style={{ backgroundColor: "#050508" }}>
      {introFrames > 0 && titulo ? (
        <Sequence from={0} durationInFrames={introFrames}>
          <Intro titulo={titulo} sub={sub ?? subtitulo} />
        </Sequence>
      ) : null}

      {timeline.map(({ scene, dur, from, index }) => (
        <Sequence key={index} from={from} durationInFrames={dur}>
          <SceneItem scene={scene} durationFrames={dur} suppressSubs={hasGlobalSubs} />
        </Sequence>
      ))}

      {voz ? (
        <Sequence from={introFrames} durationInFrames={bodyFrames}>
          <Audio src={staticFile(voz)} />
        </Sequence>
      ) : null}

      {hasGlobalSubs
        ? subtitulos.map((cue, idx) => {
            const cueDur = Math.max(1, Math.round(Number(cue.durationInFrames) || 1));
            const cueFrom = introFrames + Math.max(0, Math.round(Number(cue.from) || 0));
            return cue.texto ? (
              <Sequence key={`sub-${idx}`} from={cueFrom} durationInFrames={cueDur}>
                <Subs texto={cue.texto} totalFrames={cueDur} />
              </Sequence>
            ) : null;
          })
        : null}

      {musica ? (
        <Musica
          src={musica}
          escenas={escenas}
          introFrames={introFrames}
          totalFrames={totalFrames}
          hasMasterVoice={Boolean(voz)}
        />
      ) : null}
    </AbsoluteFill>
  );
};
