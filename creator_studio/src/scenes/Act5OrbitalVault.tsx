import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {COLORS, FONTS} from '../theme';

type CalloutSpec = {
  metric: string;
  sub: string;
  enter: number;
  // Coordinates in normalized [0..1] viewport space
  ax16: number;
  ay16: number;
  ex16: number;
  ey16: number;
  lx16: number;
  ly16: number;
  align16: 'left' | 'right';
  ax9: number;
  ay9: number;
  ex9: number;
  ey9: number;
  lx9: number;
  ly9: number;
  align9: 'left' | 'right';
};

const CALLOUTS: CalloutSpec[] = [
  {
    metric: '0.0 KB',
    sub: 'External Cloud Traffic',
    enter: 18,
    ax16: 0.41,
    ay16: 0.51,
    ex16: 0.30,
    ey16: 0.36,
    lx16: 0.08,
    ly16: 0.36,
    align16: 'left',
    ax9: 0.36,
    ay9: 0.50,
    ex9: 0.24,
    ey9: 0.33,
    lx9: 0.07,
    ly9: 0.33,
    align9: 'left',
  },
  {
    metric: 'AES-256',
    sub: 'Mandir-Owned Enclave',
    enter: 46,
    ax16: 0.61,
    ay16: 0.47,
    ex16: 0.72,
    ey16: 0.35,
    lx16: 0.92,
    ly16: 0.35,
    align16: 'right',
    ax9: 0.66,
    ay9: 0.48,
    ex9: 0.76,
    ey9: 0.38,
    lx9: 0.93,
    ly9: 0.38,
    align9: 'right',
  },
  {
    metric: '14 ms',
    sub: 'Local Neural Inference',
    enter: 74,
    ax16: 0.55,
    ay16: 0.59,
    ex16: 0.68,
    ey16: 0.72,
    lx16: 0.92,
    ly16: 0.72,
    align16: 'right',
    ax9: 0.54,
    ay9: 0.58,
    ex9: 0.34,
    ey9: 0.72,
    lx9: 0.07,
    ly9: 0.72,
    align9: 'left',
  },
];

export const Act5OrbitalVault: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  const camScale = interpolate(frame, [0, durationInFrames], [1.02, 1.09], {
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.25, 0.1, 0.25, 1),
  });

  const titleOp = interpolate(frame, [2, 14], [0, 1], {extrapolateRight: 'clamp'});
  const titleY = interpolate(frame, [2, 16], [100, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const dotPulse = 1 + 0.18 * Math.sin(frame * 0.24);

  return (
    <AbsoluteFill style={{backgroundColor: '#050403', overflow: 'hidden'}}>
      <Sequence from={4}>
        <Audio src={staticFile('tts/tts_vault.wav')} volume={1} />
      </Sequence>
      {CALLOUTS.map((c) => (
        <Sequence key={c.metric} from={c.enter}>
          <Audio src={staticFile('sfx/mouse-click.wav')} volume={0.22} />
        </Sequence>
      ))}

      {/* 100% Full-Screen Vivid Macro VARA-1 Sanctuary Hardware B-Roll */}
      <AbsoluteFill
        style={{
          transform: `scale(${camScale})`,
          transformOrigin: '50% 52%',
        }}
      >
        <OffthreadVideo
          src={staticFile('clips/s08.mp4')}
          muted
          style={{width: '100%', height: '100%', objectFit: 'cover'}}
        />
      </AbsoluteFill>

      {/* Soft side-edge & top editorial contrast gradient keeping center hardware razor crisp */}
      <AbsoluteFill
        style={{
          background: isVertical
            ? 'linear-gradient(to bottom, rgba(5,4,3,0.72) 0%, rgba(5,4,3,0.12) 45%, rgba(5,4,3,0.68) 100%)'
            : 'linear-gradient(90deg, rgba(5,4,3,0.72) 0%, rgba(5,4,3,0.08) 38%, rgba(5,4,3,0.08) 62%, rgba(5,4,3,0.74) 100%), linear-gradient(to bottom, rgba(5,4,3,0.62) 0%, transparent 32%)',
          pointerEvents: 'none',
        }}
      />

      {/* Top Architectural Header (Boxless) */}
      <div
        style={{
          position: 'absolute',
          top: isVertical ? 120 : 54,
          left: 40,
          right: 40,
          textAlign: 'center',
          opacity: titleOp,
          pointerEvents: 'none',
          zIndex: 15,
        }}
      >
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: isVertical ? 14 : 14,
            fontWeight: 700,
            letterSpacing: '0.26em',
            color: COLORS.saffronBright,
            textTransform: 'uppercase',
            marginBottom: 6,
            textShadow: '0 2px 10px rgba(0,0,0,0.9)',
          }}
        >
          VARA-1 HARDWARE ENCLAVE
        </div>
        <div style={{overflow: 'hidden'}}>
          <div
            style={{
              fontFamily: FONTS.display,
              fontSize: isVertical ? 54 : 62,
              lineHeight: 0.96,
              color: COLORS.cream,
              letterSpacing: '0.02em',
              textTransform: 'uppercase',
              transform: `translateY(${titleY}%)`,
              textShadow: '0 4px 20px rgba(0,0,0,0.92)',
            }}
          >
            SILICON INSIDE THE SANCTUM
          </div>
        </div>
      </div>

      {/* SVG Pinpoint Leader Lines radiating straight from VARA-1 Brass Chassis */}
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 18}}
      >
        {CALLOUTS.map((c) => {
          const ax = width * (isVertical ? c.ax9 : c.ax16);
          const ay = height * (isVertical ? c.ay9 : c.ay16);
          const ex = width * (isVertical ? c.ex9 : c.ex16);
          const ey = height * (isVertical ? c.ey9 : c.ey16);
          const lx = width * (isVertical ? c.lx9 : c.lx16);
          const ly = height * (isVertical ? c.ly9 : c.ly16);

          const drawP = interpolate(frame, [c.enter, c.enter + 18], [0, 1], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          });
          if (drawP <= 0.01) return null;

          const pathLen = 900;
          const d = `M ${ax} ${ay} L ${ex} ${ey} L ${lx} ${ly}`;
          const anchorOp = interpolate(frame, [c.enter - 4, c.enter + 4], [0, 1], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
          });

          return (
            <g key={c.metric}>
              {/* Outer pulsing soft amber halo + solid inner pinpoint dot */}
              <circle
                cx={ax}
                cy={ay}
                r={12 * dotPulse}
                fill={COLORS.saffronBright}
                fillOpacity={anchorOp * 0.24}
              />
              <circle cx={ax} cy={ay} r={4.5} fill="#FAF4EC" fillOpacity={anchorOp} />

              {/* Crisp architectural hairline pointer */}
              <path
                d={d}
                fill="none"
                stroke={COLORS.saffronBright}
                strokeWidth={1.75}
                strokeOpacity={0.86}
                strokeDasharray={pathLen}
                strokeDashoffset={(1 - drawP) * pathLen}
              />
            </g>
          );
        })}
      </svg>

      {/* Boxless Architectural Telemetry Typography Anchored to Leader Endpoints */}
      {CALLOUTS.map((c) => {
        const align = isVertical ? c.align9 : c.align16;
        const lx = width * (isVertical ? c.lx9 : c.lx16);
        const ly = height * (isVertical ? c.ly9 : c.ly16);

        const textP = interpolate(frame, [c.enter + 6, c.enter + 20], [0, 1], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.bezier(0.16, 1, 0.3, 1),
        });
        if (textP <= 0.01) return null;

        return (
          <div
            key={c.metric}
            style={{
              position: 'absolute',
              left: align === 'left' ? lx : undefined,
              right: align === 'right' ? width - lx : undefined,
              top: ly - (isVertical ? 76 : 84),
              textAlign: align,
              opacity: textP,
              transform: `translateY(${interpolate(textP, [0, 1], [14, 0])}px)`,
              pointerEvents: 'none',
              zIndex: 20,
            }}
          >
            <div
              style={{
                fontFamily: FONTS.display,
                fontSize: isVertical ? 54 : 62,
                lineHeight: 0.94,
                letterSpacing: '0.02em',
                color: COLORS.cream,
                textShadow: '0 4px 18px rgba(0, 0, 0, 0.92)',
              }}
            >
              {c.metric}
            </div>
            <div
              style={{
                marginTop: 4,
                fontFamily: FONTS.serif,
                fontStyle: 'italic',
                fontWeight: 700,
                fontSize: isVertical ? 22 : 24,
                color: COLORS.saffronBright,
                textShadow: '0 2px 12px rgba(0, 0, 0, 0.92)',
              }}
            >
              {c.sub}
            </div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
