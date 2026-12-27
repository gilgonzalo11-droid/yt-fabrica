import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export const INTRO = 120;

export interface IntroProps {
  titulo: string;
  sub?: string;
  subtitulo?: string;
}

export const Intro: React.FC<IntroProps> = ({ titulo, sub, subtitulo }) => {
  const subtitleText = sub ?? subtitulo;
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const rings = [
    { size: 420, border: "rgba(245, 197, 66, 0.25)", speed: 0.7 },
    { size: 620, border: "rgba(255, 255, 255, 0.14)", speed: -0.5 },
    { size: 840, border: "rgba(245, 197, 66, 0.16)", speed: 0.35 },
    { size: 1080, border: "rgba(255, 255, 255, 0.08)", speed: -0.22 },
  ];

  const titleSpring = spring({
    frame,
    fps,
    config: { damping: 14, stiffness: 100 },
  });

  const dividerWidth = interpolate(frame, [0, 30], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const fadeOut = interpolate(frame, [100, 120], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const subtitleOpacity = interpolate(frame, [20, 42], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        background: "radial-gradient(circle at center, #1b1b2f 0%, #050508 100%)",
        justifyContent: "center",
        alignItems: "center",
        fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif",
        overflow: "hidden",
        opacity: fadeOut,
      }}
    >
      {rings.map((ring, idx) => {
        const ringScale = spring({
          frame: Math.max(0, frame - idx * 3),
          fps,
          config: { damping: 14, stiffness: 80 },
        });
        const rotation = frame * ring.speed * (idx % 2 === 0 ? 1 : -1);
        return (
          <div
            key={idx}
            style={{
              position: "absolute",
              width: ring.size,
              height: ring.size,
              borderRadius: "50%",
              border: `2px dashed ${ring.border}`,
              transform: `scale(${ringScale}) rotate(${rotation}deg)`,
              pointerEvents: "none",
            }}
          />
        );
      })}

      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
          maxWidth: 1520,
          padding: "0 60px",
          transform: `scale(${interpolate(titleSpring, [0, 1], [0.92, 1])})`,
          opacity: titleSpring,
        }}
      >
        <h1
          style={{
            margin: 0,
            color: "#ffffff",
            fontSize: 104,
            fontWeight: 800,
            lineHeight: 1.06,
            letterSpacing: "-0.02em",
            textShadow: "0 10px 34px rgba(0, 0, 0, 0.75)",
          }}
        >
          {titulo}
        </h1>

        <div
          style={{
            marginTop: 28,
            marginBottom: subtitleText ? 24 : 0,
            height: 6,
            width: `${dividerWidth}%`,
            maxWidth: 720,
            borderRadius: 999,
            backgroundColor: "#f5c542",
            boxShadow: "0 0 22px rgba(245, 197, 66, 0.5)",
          }}
        />

        {subtitleText ? (
          <p
            style={{
              margin: 0,
              color: "#f5c542",
              fontSize: 40,
              fontWeight: 600,
              letterSpacing: "0.02em",
              opacity: subtitleOpacity,
              textShadow: "0 4px 18px rgba(0, 0, 0, 0.7)",
            }}
          >
            {subtitleText}
          </p>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};
