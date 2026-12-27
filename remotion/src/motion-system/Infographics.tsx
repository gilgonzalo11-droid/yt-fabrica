import React from 'react';
import { Img } from 'remotion';
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { REINICIA_BRAND_PALETTE, resolveFontFamily } from './presets';
import { SceneArtContext } from '../components/motion/shared';

/** Reusable hand-drawn SVG underline animated via strokeDashoffset. */
export const DrawnUnderline: React.FC<{
  width?: number;
  color?: string;
  delayFrames?: number;
}> = ({ width = 340, color = REINICIA_BRAND_PALETTE.EL_AHORA, delayFrames = 6 }) => {
  const frame = useCurrentFrame();
  const p = interpolate(Math.max(0, frame - delayFrames), [0, 18], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const len = width + 40;
  return (
    <svg width={width} height={18} viewBox={`0 0 ${width} 18`} style={{ display: 'block', overflow: 'visible' }}>
      <path
        d={`M 4 12 Q ${width * 0.5} 3 ${width - 4} 11`}
        fill="none"
        stroke={color}
        strokeWidth={5}
        strokeLinecap="round"
        strokeDasharray={len}
        strokeDashoffset={len * (1 - p)}
      />
    </svg>
  );
};

/** Hand-drawn animated SVG highlight circle around key text/numbers. */
export const HandDrawnCircle: React.FC<{
  color?: string;
  children: React.ReactNode;
  delayFrames?: number;
}> = ({ color = REINICIA_BRAND_PALETTE.EL_HOY, children, delayFrames = 8 }) => {
  const frame = useCurrentFrame();
  const p = interpolate(Math.max(0, frame - delayFrames), [0, 22], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const perim = 560;
  return (
    <span style={{ position: 'relative', display: 'inline-block', padding: '6px 20px' }}>
      {children}
      <svg
        viewBox="0 0 220 90"
        preserveAspectRatio="none"
        style={{ position: 'absolute', inset: -6, width: 'calc(100% + 12px)', height: 'calc(100% + 12px)', pointerEvents: 'none' }}
      >
        <ellipse
          cx="110"
          cy="45"
          rx="102"
          ry="38"
          fill="none"
          stroke={color}
          strokeWidth="4"
          strokeLinecap="round"
          strokeDasharray={perim}
          strokeDashoffset={perim * (1 - p)}
        />
      </svg>
    </span>
  );
};

/** Animated marker highlighter sweep behind a phrase. */
export const MarkerHighlighter: React.FC<{
  text: string;
  color?: string;
  textColor?: string;
  delayFrames?: number;
}> = ({ text, color = REINICIA_BRAND_PALETTE.EL_AHORA, textColor = '#070A0F', delayFrames = 4 }) => {
  const frame = useCurrentFrame();
  const pct = interpolate(Math.max(0, frame - delayFrames), [0, 14], [0, 100], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  return (
    <span
      style={{
        display: 'inline-block',
        padding: '2px 12px',
        borderRadius: 6,
        background: `linear-gradient(90deg, ${color} ${pct.toFixed(1)}%, transparent ${pct.toFixed(1)}%)`,
        color: pct > 35 ? textColor : '#FFFFFF',
        fontWeight: 800,
      }}
    >
      {text}
    </span>
  );
};

/** Data-driven animated progress bar (always clearly labeled whether real data or conceptual). */
export const AnimatedProgressBar: React.FC<{
  label: string;
  valuePct: number;
  valueLabel?: string;
  color?: string;
  delayFrames?: number;
}> = ({ label, valuePct, valueLabel, color = REINICIA_BRAND_PALETTE.EL_HOY, delayFrames = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: Math.max(0, frame - delayFrames), fps, config: { damping: 18, stiffness: 120, mass: 0.9 } });
  const clamped = Math.max(0, Math.min(100, valuePct)) * s;

  return (
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 8 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: resolveFontFamily('space_grotesk'), fontSize: 24, fontWeight: 700, color: '#F1F5F9' }}>
        <span>{label}</span>
        <span style={{ color }}>{valueLabel ?? `${Math.round(clamped)}%`}</span>
      </div>
      <div style={{ width: '100%', height: 18, borderRadius: 99, background: 'rgba(255,255,255,0.08)', overflow: 'hidden', border: '1px solid rgba(255,255,255,0.12)' }}>
        <div style={{ width: `${clamped.toFixed(1)}%`, height: '100%', borderRadius: 99, background: color, boxShadow: `0 0 18px ${color}66` }} />
      </div>
    </div>
  );
};

/** Ascending numeric counter with explicit data-nature badge (never presents conceptual numbers as studies). */
export const AscendingCounter: React.FC<{
  target: number;
  suffix?: string;
  label: string;
  dataTag?: string;
  color?: string;
}> = ({ target, suffix = '', label, dataTag = 'ILUSTRACIÓN CONCEPTUAL', color = REINICIA_BRAND_PALETTE.EL_HOY }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame, fps, config: { damping: 18, stiffness: 110, mass: 1 } });
  const val = Math.round(target * p);
  return (
    <div style={{ padding: '20px 26px', borderRadius: 16, background: '#0D131D', border: `1px solid ${color}55`, textAlign: 'center' }}>
      <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 16, letterSpacing: '0.14em', color: '#94A3B8', marginBottom: 6 }}>
        {dataTag}
      </div>
      <div style={{ fontFamily: resolveFontFamily('anton'), fontSize: 78, lineHeight: 1, color }}>
        {`${val}${suffix}`}
      </div>
      <div style={{ fontFamily: resolveFontFamily('inter'), fontSize: 21, fontWeight: 600, color: '#E2E8F0', marginTop: 6 }}>
        {label}
      </div>
    </div>
  );
};

/** Two-column visual comparison / Before & After panel. */
export const TwoWayComparison: React.FC<{
  leftTag: string;
  leftTitle: string;
  leftPoints: string[];
  leftColor?: string;
  leftImage?: string;
  rightImage?: string;
  rightTag: string;
  rightTitle: string;
  rightPoints: string[];
  rightColor?: string;
}> = ({
  leftTag,
  leftTitle,
  leftPoints,
  leftColor = REINICIA_BRAND_PALETTE.EL_AHORA,
  leftImage,
  rightImage,
  rightTag,
  rightTitle,
  rightPoints,
  rightColor = REINICIA_BRAND_PALETTE.EL_HOY,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const art = React.useContext(SceneArtContext);
  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const bodyInk = art.isLight ? '#334155' : '#F1F5F9';
  const cardBg = art.surface ?? (isLight ? '#FFFFFF' : 'rgba(13, 19, 29, 0.92)');
  const cardRadius = art.cardRadius ?? 20;
  const pL = spring({ frame, fps, config: { damping: 16, stiffness: 150 } });
  const pR = spring({ frame: Math.max(0, frame - 8), fps, config: { damping: 16, stiffness: 150 } });

  const renderCard = (tag: string, title: string, points: string[], col: string, p: number, fromLeft: boolean, image?: string) => (
    <div
      style={{
        flex: 1,
        minWidth: 0,
        overflowWrap: 'anywhere',
        background: cardBg,
        border: `2px solid ${col}66`,
        borderTop: `6px solid ${col}`,
        borderRadius: cardRadius,
        padding: '34px 38px',
        opacity: p,
        transform: `translateX(${((1 - p) * (fromLeft ? -36 : 36)).toFixed(1)}px)`,
        boxShadow: isLight ? '0 18px 40px rgba(15,23,42,0.12)' : '0 22px 52px rgba(0,0,0,0.58)',
      }}
    >
      {image ? <Img src={image} style={{ width: '100%', height: 208, objectFit: 'cover', borderRadius: 8, marginBottom: 16 }} /> : null}
      {tag ? <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 18, fontWeight: 800, letterSpacing: '0.14em', color: isLight && col === '#FFD400' ? '#B45309' : col, marginBottom: 10 }}>
        ● {tag}
      </div> : null}
      <div style={{ fontFamily: resolveFontFamily('space_grotesk'), fontSize: 44, fontWeight: 800, color: ink, marginBottom: 22, lineHeight: 1.12 }}>
        {title}
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
        {points.slice(0, 4).map((pt, i) => (
          <div key={i} style={{ display: 'flex', gap: 14, alignItems: 'flex-start', fontFamily: resolveFontFamily('inter'), fontSize: 30, fontWeight: 600, color: bodyInk, lineHeight: 1.34 }}>
            <span style={{ color: isLight && col === '#FFD400' ? '#B45309' : col, fontWeight: 800 }}>▸</span>
            <span>{pt}</span>
          </div>
        ))}
      </div>
    </div>
  );

  return (
    <div style={{ display: 'flex', gap: 28, width: '100%', maxWidth: 1580, alignItems: 'stretch' }}>
      {renderCard(leftTag, leftTitle, leftPoints, leftColor, pL, true, leftImage)}
      {renderCard(rightTag, rightTitle, rightPoints, rightColor, pR, false, rightImage)}
    </div>
  );
};

/** Horizontal animated timeline with progressive connecting track. */
export const HorizontalTimeline: React.FC<{
  steps: Array<{ time: string; title: string; detail?: string }>;
  accentColor?: string;
}> = ({ steps, accentColor = REINICIA_BRAND_PALETTE.EL_HOY }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const linePct = interpolate(frame, [4, 34], [0, 100], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <div style={{ position: 'relative', width: '100%', maxWidth: 1580, paddingTop: 24 }}>
      <div style={{ position: 'absolute', top: 44, left: 40, right: 40, height: 5, background: 'rgba(255,255,255,0.12)', borderRadius: 4 }}>
        <div style={{ width: `${linePct.toFixed(1)}%`, height: '100%', background: accentColor, borderRadius: 4, boxShadow: `0 0 16px ${accentColor}` }} />
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: `repeat(${Math.max(1, Math.min(4, steps.length))}, 1fr)`, gap: 20 }}>
        {steps.slice(0, 4).map((st, idx) => {
          const s = spring({ frame: Math.max(0, frame - idx * 8), fps, config: { damping: 14, stiffness: 180 } });
          return (
            <div key={idx} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', opacity: s, transform: `translateY(${((1 - s) * 20).toFixed(1)}px)` }}>
              <div style={{ width: 42, height: 42, borderRadius: 99, background: '#070A0F', border: `4px solid ${accentColor}`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 18, fontWeight: 800, color: accentColor, zIndex: 2 }}>
                {idx + 1}
              </div>
              <div style={{ marginTop: 14, fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 16, fontWeight: 700, color: accentColor, letterSpacing: '0.1em' }}>
                {st.time}
              </div>
              <div style={{ marginTop: 6, fontFamily: resolveFontFamily('space_grotesk'), fontSize: 26, fontWeight: 800, color: '#FFFFFF' }}>
                {st.title}
              </div>
              {st.detail ? (
                <div style={{ marginTop: 6, fontFamily: resolveFontFamily('inter'), fontSize: 20, color: '#94A3B8', lineHeight: 1.3 }}>
                  {st.detail}
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** Cause -> Mechanism -> Consequence flow diagram with animated SVG arrows. */
export const CauseConsequenceMap: React.FC<{
  nodes: Array<{ tag: string; title: string; detail?: string; color?: string }>;
  accentColor?: string;
}> = ({ nodes, accentColor = REINICIA_BRAND_PALETTE.EL_HOY }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 18, width: '100%', maxWidth: 1600 }}>
      {nodes.slice(0, 3).map((n, idx) => {
        const s = spring({ frame: Math.max(0, frame - idx * 10), fps, config: { damping: 15, stiffness: 170 } });
        const col = n.color || accentColor;
        return (
          <React.Fragment key={idx}>
            <div
              style={{
                flex: 1,
                background: '#0D131D',
                border: `2px solid ${col}77`,
                borderRadius: 16,
                padding: '22px 24px',
                opacity: s,
                transform: `scale(${(0.9 + 0.1 * s).toFixed(3)})`,
              }}
            >
              <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 16, fontWeight: 700, color: col, letterSpacing: '0.14em' }}>
                {n.tag}
              </div>
              <div style={{ fontFamily: resolveFontFamily('space_grotesk'), fontSize: 30, fontWeight: 800, color: '#FFFFFF', marginTop: 8 }}>
                {n.title}
              </div>
              {n.detail ? (
                <div style={{ fontFamily: resolveFontFamily('inter'), fontSize: 20, color: '#CBD5E1', marginTop: 8, lineHeight: 1.35 }}>
                  {n.detail}
                </div>
              ) : null}
            </div>
            {idx < Math.min(3, nodes.length) - 1 ? (
              <svg width={52} height={32} viewBox="0 0 52 32" style={{ flexShrink: 0, opacity: s }}>
                <path d="M4 16 H42 M32 7 L44 16 L32 25" fill="none" stroke={accentColor} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            ) : null}
          </React.Fragment>
        );
      })}
    </div>
  );
};

/** Data-driven vertical bar chart with explicit source/conceptual disclaimer. */
export const SimpleBarChart: React.FC<{
  title: string;
  bars: Array<{ label: string; value: number; unit?: string; color?: string }>;
  sourceLabel?: string;
  accentColor?: string;
}> = ({
  title,
  bars,
  sourceLabel = 'Ilustración conceptual basada en el guion',
  accentColor = REINICIA_BRAND_PALETTE.EL_HOY,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const maxVal = Math.max(1, ...bars.map((b) => Math.abs(b.value)));

  return (
    <div style={{ width: '100%', maxWidth: 1440, background: '#0D131D', border: '1px solid rgba(255,255,255,0.12)', borderRadius: 18, padding: '26px 32px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 22 }}>
        <div style={{ fontFamily: resolveFontFamily('space_grotesk'), fontSize: 32, fontWeight: 800, color: '#FFFFFF' }}>{title}</div>
        <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 16, color: '#94A3B8' }}>{sourceLabel}</div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        {bars.slice(0, 5).map((b, i) => {
          const s = spring({ frame: Math.max(0, frame - i * 6), fps, config: { damping: 16, stiffness: 130 } });
          const pct = Math.max(4, (Math.abs(b.value) / maxVal) * 100 * s);
          const col = b.color || accentColor;
          return (
            <div key={i} style={{ display: 'grid', gridTemplateColumns: '260px 1fr 110px', alignItems: 'center', gap: 16 }}>
              <div style={{ fontFamily: resolveFontFamily('inter'), fontSize: 22, fontWeight: 600, color: '#E2E8F0' }}>{b.label}</div>
              <div style={{ height: 26, borderRadius: 8, background: 'rgba(255,255,255,0.07)', overflow: 'hidden' }}>
                <div style={{ width: `${pct.toFixed(1)}%`, height: '100%', borderRadius: 8, background: col, boxShadow: `0 0 16px ${col}55` }} />
              </div>
              <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 22, fontWeight: 700, color: col, textAlign: 'right' }}>
                {`${Math.round(b.value * s)}${b.unit || ''}`}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** Decision Tree binary fork graphic (Loop vs System). */
export const DecisionTreeGraphic: React.FC<{
  rootQuestion: string;
  leftBranch: { condition: string; outcome: string; color?: string };
  rightBranch: { condition: string; outcome: string; color?: string };
}> = ({ rootQuestion, leftBranch, rightBranch }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sRoot = spring({ frame, fps, config: { damping: 16, stiffness: 170 } });
  const sBranch = spring({ frame: Math.max(0, frame - 10), fps, config: { damping: 16, stiffness: 150 } });
  const cL = leftBranch.color || REINICIA_BRAND_PALETTE.EL_AHORA;
  const cR = rightBranch.color || REINICIA_BRAND_PALETTE.EL_HOY;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 22, width: '100%', maxWidth: 1460 }}>
      <div
        style={{
          padding: '18px 34px',
          borderRadius: 16,
          background: '#131C2B',
          border: '2px solid rgba(255,255,255,0.22)',
          fontFamily: resolveFontFamily('space_grotesk'),
          fontSize: 32,
          fontWeight: 800,
          color: '#FFFFFF',
          opacity: sRoot,
          transform: `scale(${(0.92 + 0.08 * sRoot).toFixed(3)})`,
        }}
      >
        {rootQuestion}
      </div>
      <div style={{ display: 'flex', gap: 36, width: '100%', opacity: sBranch, transform: `translateY(${((1 - sBranch) * 18).toFixed(1)}px)` }}>
        {[
          { ...leftBranch, col: cL },
          { ...rightBranch, col: cR },
        ].map((b, i) => (
          <div key={i} style={{ flex: 1, background: '#0D131D', border: `2px solid ${b.col}77`, borderRadius: 16, padding: '22px 26px' }}>
            <div style={{ fontFamily: resolveFontFamily('jetbrains_mono'), fontSize: 16, fontWeight: 700, color: b.col, letterSpacing: '0.12em' }}>
              {b.condition}
            </div>
            <div style={{ fontFamily: resolveFontFamily('inter'), fontSize: 26, fontWeight: 700, color: '#FFFFFF', marginTop: 10 }}>
              {b.outcome}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

/** Countdown / rule timer card (e.g. 2-minute rule). */
export const CountdownTimerGraphic: React.FC<{
  secondsTotal: number;
  label: string;
  accentColor?: string;
}> = ({ secondsTotal, label, accentColor = REINICIA_BRAND_PALETTE.EL_HOY }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames - 1));
  const rem = Math.max(0, Math.round(secondsTotal * (1 - progress * 0.4)));
  const mm = String(Math.floor(rem / 60)).padStart(2, '0');
  const ss = String(rem % 60).padStart(2, '0');
  const ring = 2 * Math.PI * 64;

  return (
    <div style={{ display: 'inline-flex', alignItems: 'center', gap: 28, padding: '22px 34px', borderRadius: 20, background: '#0D131D', border: `2px solid ${accentColor}66` }}>
      <svg width={150} height={150} viewBox="0 0 150 150">
        <circle cx="75" cy="75" r="64" fill="none" stroke="rgba(255,255,255,0.12)" strokeWidth="10" />
        <circle
          cx="75"
          cy="75"
          r="64"
          fill="none"
          stroke={accentColor}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={ring}
          strokeDashoffset={ring * progress * 0.4}
          transform="rotate(-90 75 75)"
        />
        <text x="75" y="84" textAnchor="middle" fill="#FFFFFF" fontFamily={resolveFontFamily('jetbrains_mono')} fontSize="30" fontWeight="700">
          {`${mm}:${ss}`}
        </text>
      </svg>
      <div style={{ fontFamily: resolveFontFamily('space_grotesk'), fontSize: 32, fontWeight: 800, color: '#FFFFFF', maxWidth: 420 }}>
        {label}
      </div>
    </div>
  );
};
