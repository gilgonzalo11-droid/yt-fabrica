import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  SafeAreaFrame,
  type MotionSceneProps,
  clampStr,
  usePacingConfig,
  usePacingSpring,
  useThemeSpec,
} from './shared';

const AXES = ['ENERGÍA', 'FOCO', 'CALMA', 'ACCIÓN', 'CLARIDAD'] as const;
const AHORA_VALS = [0.42, 0.28, 0.30, 0.35, 0.32];
const HOY_VALS = [0.86, 0.92, 0.84, 0.90, 0.94];

function polygonPoints(vals: number[], cx: number, cy: number, radius: number): string {
  return vals
    .map((v, idx) => {
      const ang = -Math.PI / 2 + (idx * 2 * Math.PI) / vals.length;
      const x = cx + Math.cos(ang) * radius * v;
      const y = cy + Math.sin(ang) * radius * v;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(' ');
}

/**
 * 5-Axis SVG Spider / Radar Chart ("Gráfico de radar · El Ahora vs El Hoy"):
 * Vertices stretch live with spring() comparing El Ahora (yellow compact inner profile)
 * against El Hoy (mint expanded system profile) across Energía, Foco, Calma, Acción, Claridad.
 */
export const RadarSkillsCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();
  const { springConfig } = usePacingConfig();

  const headline = clampStr(title ?? props?.title, 'PERFIL MENTAL · ANTES VS HOY', 34);
  const headP = usePacingSpring(2);
  const ahoraP = spring({ frame: Math.max(0, frame - 6), fps, config: springConfig });
  const hoyP = spring({ frame: Math.max(0, frame - 22), fps, config: { damping: 14, stiffness: 95, mass: 1.1 } });

  const cx = 310;
  const cy = 280;
  const R = 215;

  const curAhora = AHORA_VALS.map((v) => v * ahoraP);
  const curHoy = HOY_VALS.map((v, i) => AHORA_VALS[i] + (v - AHORA_VALS[i]) * hoyP);

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'grid', gridTemplateColumns: '640px 1fr', gap: 48, alignItems: 'center' }}>
        {/* Left: 5-Axis Animated Spider Radar */}
        <svg width="620" height="560" viewBox="0 0 620 560" style={{ margin: '0 auto' }}>
          {/* Concentric pentagon grid rings */}
          {[0.25, 0.5, 0.75, 1.0].map((lvl) => (
            <polygon
              key={lvl}
              points={polygonPoints([lvl, lvl, lvl, lvl, lvl], cx, cy, R)}
              fill="none"
              stroke="rgba(255,255,255,0.12)"
              strokeWidth="1.5"
            />
          ))}
          {/* Axis spokes + labels */}
          {AXES.map((lbl, idx) => {
            const ang = -Math.PI / 2 + (idx * 2 * Math.PI) / AXES.length;
            const x2 = cx + Math.cos(ang) * R;
            const y2 = cy + Math.sin(ang) * R;
            const tx = cx + Math.cos(ang) * (R + 36);
            const ty = cy + Math.sin(ang) * (R + 30);
            return (
              <g key={lbl}>
                <line x1={cx} y1={cy} x2={x2} y2={y2} stroke="rgba(255,255,255,0.14)" strokeWidth="1.5" />
                <text x={tx} y={ty} textAnchor="middle" fill="#E2E8F0" fontFamily={FONT_MONO} fontSize="16" fontWeight="800">
                  {lbl}
                </text>
              </g>
            );
          })}

          {/* El Hoy Expanded Mint Polygon */}
          <polygon
            points={polygonPoints(curHoy, cx, cy, R)}
            fill="rgba(0, 245, 212, 0.24)"
            stroke="#00F5D4"
            strokeWidth="3.5"
          />
          {/* El Ahora Compact Amber Polygon */}
          <polygon
            points={polygonPoints(curAhora, cx, cy, R)}
            fill="rgba(255, 214, 10, 0.22)"
            stroke="#FFD60A"
            strokeWidth="3"
            strokeDasharray="6 6"
          />
        </svg>

        {/* Right: Legend & Comparison Breakdown */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 22, opacity: headP }}>
          <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 700, letterSpacing: '0.18em', color: '#00F5D4' }}>
            DIAGNÓSTICO DE 5 EJES
          </div>
          <div style={{ fontFamily: theme.displayFont, fontSize: 54, fontWeight: 800, color: '#FFFFFF', lineHeight: 1.05 }}>
            {headline}
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 14, marginTop: 6 }}>
            <div style={{ padding: '18px 24px', borderRadius: 18, background: 'rgba(255,214,10,0.10)', border: '1.5px solid rgba(255,214,10,0.55)' }}>
              <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: '#FFD60A', marginBottom: 4 }}>
                ● EL AHORA (PILOTO AUTOMÁTICO)
              </div>
              <div style={{ fontSize: 20, color: '#E2E8F0' }}>
                Energía dispersa, poca calma y decisiones tomadas bajo fatiga.
              </div>
            </div>
            <div style={{ padding: '18px 24px', borderRadius: 18, background: 'rgba(0,245,212,0.12)', border: '1.5px solid #00F5D4' }}>
              <div style={{ fontFamily: FONT_MONO, fontSize: 16, fontWeight: 800, color: '#00F5D4', marginBottom: 4 }}>
                ● EL HOY (SISTEMA ACTIVO)
              </div>
              <div style={{ fontSize: 20, color: '#FFFFFF', fontWeight: 600 }}>
                Foco, claridad y acción consistente sin depender de motivación.
              </div>
            </div>
          </div>
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
