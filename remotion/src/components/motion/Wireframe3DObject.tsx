import React from 'react';
import { Easing, interpolate, random, useCurrentFrame } from 'remotion';

type Vec3 = readonly [number, number, number];

function rotatePoint(p: Vec3, ax: number, ay: number, az: number): Vec3 {
  let [x, y, z] = p;
  // Rotate Y
  const cy = Math.cos(ay);
  const sy = Math.sin(ay);
  [x, z] = [x * cy + z * sy, -x * sy + z * cy];
  // Rotate X
  const cx = Math.cos(ax);
  const sx = Math.sin(ax);
  [y, z] = [y * cx - z * sx, y * sx + z * cx];
  // Rotate Z
  const cz = Math.cos(az);
  const sz = Math.sin(az);
  [x, y] = [x * cz - y * sz, x * sz + y * cz];
  return [x, y, z];
}

function project(p: Vec3, scale: number, cx: number, cy: number): [number, number] {
  const fov = 4.2;
  const dist = fov / (fov + p[2] * 0.42);
  return [cx + p[0] * scale * dist, cy + p[1] * scale * dist];
}

const CUBE_VERTS: Vec3[] = [
  [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
  [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1],
];
const CUBE_EDGES: Array<[number, number]> = [
  [0, 1], [1, 2], [2, 3], [3, 0],
  [4, 5], [5, 6], [6, 7], [7, 4],
  [0, 4], [1, 5], [2, 6], [3, 7],
];

const HOURGLASS_VERTS: Vec3[] = [
  [-0.9, -1.25, -0.9], [0.9, -1.25, -0.9], [0.9, -1.25, 0.9], [-0.9, -1.25, 0.9],
  [0, 0, 0],
  [-0.9, 1.25, -0.9], [0.9, 1.25, -0.9], [0.9, 1.25, 0.9], [-0.9, 1.25, 0.9],
];
const HOURGLASS_EDGES: Array<[number, number]> = [
  [0, 1], [1, 2], [2, 3], [3, 0],
  [5, 6], [6, 7], [7, 8], [8, 5],
  [0, 4], [1, 4], [2, 4], [3, 4],
  [5, 4], [6, 4], [7, 4], [8, 4],
];

const COMPASS_VERTS: Vec3[] = [
  [0, -1.45, 0], [0, 1.45, 0], [-1.35, 0, 0], [1.35, 0, 0], [0, 0, -0.65], [0, 0, 0.65],
];
const COMPASS_EDGES: Array<[number, number]> = [
  [0, 2], [2, 1], [1, 3], [3, 0],
  [0, 4], [1, 4], [2, 4], [3, 4],
  [0, 5], [1, 5], [2, 5], [3, 5],
];

const SPHERE_PARTICLES: Array<{ chaos: Vec3; order: Vec3 }> = Array.from({ length: 64 }, (_, i) => {
  // Golden-angle Fibonacci sphere coordinates for ordered state
  const y = 1 - (i / 63) * 2;
  const r = Math.sqrt(Math.max(0, 1 - y * y));
  const theta = 2.39996323 * i;
  const ox = Math.cos(theta) * r * 1.35;
  const oy = y * 1.35;
  const oz = Math.sin(theta) * r * 1.35;
  return {
    order: [ox, oy, oz],
    chaos: [
      (random(`sp-cx-${i}`) * 2 - 1) * 2.2,
      (random(`sp-cy-${i}`) * 2 - 1) * 2.0,
      (random(`sp-cz-${i}`) * 2 - 1) * 2.0,
    ],
  };
});

/**
 * Minimalist 3D Wireframe / Frosted-Glass Geometric Object:
 * Exact 3D rotation matrix + perspective projection rendered in crisp SVG
 * (hourglass, compass, assembling cube, or chaos-to-order 3D particle sphere)
 * with zero WebGL headless GPU crash risk.
 */
export const Wireframe3DObject: React.FC<{
  shape?: 'cube' | 'hourglass' | 'compass' | 'particle_sphere';
  color?: string;
  size?: number;
  opacity?: number;
}> = ({ shape = 'cube', color = '#00F5D4', size = 540, opacity = 0.34 }) => {
  const frame = useCurrentFrame();
  const ay = frame * 0.022;
  const ax = 0.36 + Math.sin(frame * 0.015) * 0.14;
  const az = shape === 'hourglass' ? 0.08 : frame * 0.008;
  const cx = size / 2;
  const cy = size / 2;
  const sc = size * 0.25;

  if (shape === 'particle_sphere') {
    const orderP = interpolate(frame, [6, 52], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.inOut(Easing.cubic),
    });
    const projPts = SPHERE_PARTICLES.map((sp) => {
      const blended: Vec3 = [
        sp.chaos[0] + (sp.order[0] - sp.chaos[0]) * orderP,
        sp.chaos[1] + (sp.order[1] - sp.chaos[1]) * orderP,
        sp.chaos[2] + (sp.order[2] - sp.chaos[2]) * orderP,
      ];
      const rot = rotatePoint(blended, ax, ay, az);
      return { p2: project(rot, sc, cx, cy), z: rot[2] };
    });
    return (
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} style={{ opacity, pointerEvents: 'none' }}>
        <circle cx={cx} cy={cy} r={size * 0.36} fill="none" stroke={color} strokeWidth="1" strokeDasharray="5 9" opacity={0.25 + orderP * 0.4} />
        {projPts.map((pt, idx) => {
          const next = projPts[(idx + 1) % projPts.length];
          const rad = Math.max(2, 4.4 - pt.z * 0.8);
          return (
            <g key={idx}>
              {orderP > 0.45 && idx % 2 === 0 ? (
                <line
                  x1={pt.p2[0].toFixed(1)}
                  y1={pt.p2[1].toFixed(1)}
                  x2={next.p2[0].toFixed(1)}
                  y2={next.p2[1].toFixed(1)}
                  stroke={color}
                  strokeWidth="1"
                  strokeOpacity={0.22 * orderP}
                />
              ) : null}
              <circle
                cx={pt.p2[0].toFixed(1)}
                cy={pt.p2[1].toFixed(1)}
                r={rad.toFixed(1)}
                fill={idx % 5 === 0 ? '#FFFFFF' : color}
                opacity={Math.max(0.3, Math.min(1, 0.72 - pt.z * 0.22))}
              />
            </g>
          );
        })}
      </svg>
    );
  }

  const explode =
    shape === 'cube'
      ? interpolate(frame, [0, 28], [1.38, 1.0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
      : 1.0;

  const baseVerts = shape === 'hourglass' ? HOURGLASS_VERTS : shape === 'compass' ? COMPASS_VERTS : CUBE_VERTS;
  const edges = shape === 'hourglass' ? HOURGLASS_EDGES : shape === 'compass' ? COMPASS_EDGES : CUBE_EDGES;

  const pts = baseVerts.map((v) => {
    const scaled: Vec3 = [v[0] * explode, v[1] * explode, v[2] * explode];
    const rot = rotatePoint(scaled, ax, ay, az);
    return { p2: project(rot, sc, cx, cy), z: rot[2] };
  });

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} style={{ opacity, pointerEvents: 'none' }}>
      {/* Soft orbital halo ring */}
      <circle cx={cx} cy={cy} r={size * 0.41} fill="none" stroke={color} strokeWidth="1" strokeDasharray="6 10" opacity="0.45" />
      {edges.map(([a, b], idx) => {
        const pa = pts[a];
        const pb = pts[b];
        const depthAlpha = Math.max(0.28, Math.min(1, 0.68 - ((pa.z + pb.z) / 2) * 0.22));
        return (
          <line
            key={idx}
            x1={pa.p2[0].toFixed(1)}
            y1={pa.p2[1].toFixed(1)}
            x2={pb.p2[0].toFixed(1)}
            y2={pb.p2[1].toFixed(1)}
            stroke={color}
            strokeWidth={depthAlpha > 0.7 ? 2.4 : 1.4}
            strokeOpacity={depthAlpha}
            strokeLinecap="round"
          />
        );
      })}
      {pts.map((pt, idx) => (
        <circle key={idx} cx={pt.p2[0].toFixed(1)} cy={pt.p2[1].toFixed(1)} r={3.5} fill="#FFFFFF" opacity="0.82" />
      ))}
    </svg>
  );
};
