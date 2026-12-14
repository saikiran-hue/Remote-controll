import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {noise2D} from '@remotion/noise';

type TintMode = 'saffron' | 'crimson' | 'emerald';

const TINT_RGBA: Record<TintMode, {core: string; mid: string; line: string; dot: string}> = {
  saffron: {
    core: 'rgba(245, 158, 11, 0.20)',
    mid: 'rgba(128, 44, 14, 0.26)',
    line: 'rgba(245, 158, 11, 0.13)',
    dot: '#F59E0B',
  },
  crimson: {
    core: 'rgba(239, 68, 68, 0.20)',
    mid: 'rgba(95, 16, 16, 0.26)',
    line: 'rgba(239, 68, 68, 0.13)',
    dot: '#EF4444',
  },
  emerald: {
    core: 'rgba(16, 185, 129, 0.18)',
    mid: 'rgba(10, 62, 48, 0.26)',
    line: 'rgba(16, 185, 129, 0.14)',
    dot: '#10B981',
  },
};

export const BackdropBlueprint: React.FC<{
  tint?: TintMode;
  showProtractor?: boolean;
  particleCount?: number;
}> = ({tint = 'saffron', showProtractor = true, particleCount = 16}) => {
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const c = TINT_RGBA[tint];
  const minDim = Math.min(width, height);
  const pulse = 1 + 0.04 * Math.sin(frame * 0.105);
  const slowRot = frame * 0.12;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#070403',
        overflow: 'hidden',
        pointerEvents: 'none',
      }}
    >
      {/* Animated radial glow core */}
      <div
        style={{
          position: 'absolute',
          inset: '-15%',
          background: `radial-gradient(circle at 50% 45%, ${c.core} 0%, ${c.mid} 38%, rgba(7, 4, 3, 0.98) 78%)`,
          scale: String(pulse),
        }}
      />

      {/* Technical architectural grid */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          backgroundImage: `linear-gradient(${c.line} 1px, transparent 1px), linear-gradient(90deg, ${c.line} 1px, transparent 1px)`,
          backgroundSize: '84px 84px',
          opacity: 0.24,
        }}
      />

      {/* Protractor concentric degree rings (15° / 30° radial ticks) */}
      {showProtractor && (
        <svg
          width={width}
          height={height}
          viewBox={`0 0 ${width} ${height}`}
          style={{
            position: 'absolute',
            inset: 0,
            opacity: 0.45,
          }}
        >
          <g transform={`translate(${width / 2}, ${height / 2}) rotate(${slowRot})`}>
            {[0.24, 0.38, 0.54].map((ratio, idx) => (
              <circle
                key={idx}
                r={minDim * ratio}
                fill="none"
                stroke={c.dot}
                strokeOpacity={0.18 - idx * 0.04}
                strokeWidth={1.2}
                strokeDasharray={idx === 1 ? '8 10' : undefined}
              />
            ))}
            {Array.from({length: 24}).map((_, i) => {
              const ang = (i * 15 * Math.PI) / 180;
              const r1 = minDim * 0.24;
              const r2 = minDim * (i % 2 === 0 ? 0.56 : 0.40);
              return (
                <line
                  key={i}
                  x1={Math.cos(ang) * r1}
                  y1={Math.sin(ang) * r1}
                  x2={Math.cos(ang) * r2}
                  y2={Math.sin(ang) * r2}
                  stroke={c.dot}
                  strokeOpacity={i % 2 === 0 ? 0.14 : 0.07}
                  strokeWidth={1}
                />
              );
            })}
          </g>
        </svg>
      )}

      {/* Drifting procedural golden/accent dust particles */}
      {Array.from({length: particleCount}).map((_, idx) => {
        const bx = ((idx * 173 + 61) % 100) / 100;
        const by = ((idx * 257 + 37) % 100) / 100;
        const nx = noise2D(`px-${idx}`, frame * 0.008, idx * 0.3) * 70;
        const ny = noise2D(`py-${idx}`, idx * 0.3, frame * 0.008) * 70 - (frame * 0.45) % 160;
        const size = 3 + (idx % 4) * 2.2;
        const op = 0.16 + 0.22 * (0.5 + 0.5 * noise2D(`po-${idx}`, frame * 0.02, idx));
        return (
          <div
            key={idx}
            style={{
              position: 'absolute',
              left: bx * width + nx,
              top: ((by * height + ny + height * 2) % height),
              width: size * 2.2,
              height: size * 2.2,
              borderRadius: '50%',
              background: `radial-gradient(circle, ${c.dot} 0%, transparent 70%)`,
              opacity: op,
            }}
          />
        );
      })}

      {/* Deep cinematic edge vignette */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background:
            'radial-gradient(ellipse at 50% 50%, transparent 48%, rgba(0,0,0,0.72) 100%)',
        }}
      />
    </AbsoluteFill>
  );
};
