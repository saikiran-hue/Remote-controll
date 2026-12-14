import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  OffthreadVideo,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {BackdropBlueprint} from '../components/BackdropBlueprint';
import {COLORS, FONTS, SPRING_SNAPPY} from '../theme';

const NODES = [
  {title: 'AIR-GAPPED NPU', sub: 'Zero External Cloud Calls', xPct: 0.22, yPct: 0.29, enter: 15},
  {title: 'VOICEPRINT HASH', sub: 'Encrypted Local Enclave', xPct: 0.78, yPct: 0.29, enter: 30},
  {title: 'TRUSTEE KEY', sub: 'Mandir-Owned Custody', xPct: 0.22, yPct: 0.74, enter: 45},
  {title: 'ONE-WORD WIPE', sub: 'Instant Consent Erasure', xPct: 0.78, yPct: 0.74, enter: 60},
];

export const Act5OrbitalVault: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  const camScale = interpolate(frame, [0, durationInFrames], [1.0, 1.07], {
    extrapolateRight: 'clamp',
  });
  const pulse = 1 + 0.045 * Math.sin((frame / 15) * Math.PI * 2);
  const centerX = width * 0.5;
  const centerY = height * (isVertical ? 0.48 : 0.52);

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg, overflow: 'hidden'}}>
      <Sequence from={4}>
        <Audio src={staticFile('tts/tts_vault.wav')} volume={1} />
      </Sequence>
      {NODES.map((n) => (
        <Sequence key={n.title} from={n.enter}>
          <Audio src={staticFile('sfx/mouse-click.wav')} volume={0.45} />
        </Sequence>
      ))}

      <BackdropBlueprint tint="emerald" particleCount={14} />

      {/* Macro Edge Vault B-roll pushing subtly behind orbital graphics */}
      <AbsoluteFill
        style={{
          opacity: 0.42,
          transform: `scale(${camScale})`,
        }}
      >
        <OffthreadVideo
          src={staticFile('clips/s08.mp4')}
          muted
          style={{width: '100%', height: '100%', objectFit: 'cover'}}
        />
      </AbsoluteFill>
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(circle at 50% 52%, rgba(16, 185, 129, 0.14) 0%, rgba(7, 10, 8, 0.78) 72%)',
        }}
      />

      {/* Top Title */}
      <div
        style={{
          position: 'absolute',
          top: isVertical ? 148 : 54,
          left: 0,
          right: 0,
          textAlign: 'center',
          zIndex: 15,
        }}
      >
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: isVertical ? 16 : 17,
            letterSpacing: '0.24em',
            color: COLORS.emerald,
            textTransform: 'uppercase',
            marginBottom: 6,
          }}
        >
          ON-PREMISE SOVEREIGN ARCHITECTURE
        </div>
        <div
          style={{
            fontFamily: FONTS.display,
            fontSize: isVertical ? 56 : 64,
            color: COLORS.cream,
            letterSpacing: '0.02em',
            textTransform: 'uppercase',
          }}
        >
          ONE SEALED{' '}
          <span style={{color: COLORS.emerald, textShadow: '0 0 28px rgba(16,185,129,0.75)'}}>
            TEMPLE VAULT
          </span>
        </div>
      </div>

      {/* Glowing Curved Bezier Connector Lines */}
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 10}}
      >
        {NODES.map((node, i) => {
          const nx = width * (isVertical ? (i % 2 === 0 ? 0.27 : 0.73) : node.xPct);
          const ny = height * (isVertical ? (i < 2 ? 0.31 : 0.67) : node.yPct);
          const drawP = interpolate(frame, [node.enter - 6, node.enter + 14], [0, 1], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          });
          const midX = (centerX + nx) / 2;
          const pathLen = 700;
          return (
            <React.Fragment key={node.title}>
              <path
                d={`M ${centerX} ${centerY} Q ${midX} ${centerY}, ${nx} ${ny}`}
                fill="none"
                stroke={COLORS.emerald}
                strokeWidth={9}
                strokeOpacity={0.18}
                strokeDasharray={pathLen}
                strokeDashoffset={(1 - drawP) * pathLen}
              />
              <path
                d={`M ${centerX} ${centerY} Q ${midX} ${centerY}, ${nx} ${ny}`}
                fill="none"
                stroke={COLORS.emerald}
                strokeWidth={2.5}
                strokeOpacity={0.82}
                strokeDasharray={pathLen}
                strokeDashoffset={(1 - drawP) * pathLen}
              />
            </React.Fragment>
          );
        })}
      </svg>

      {/* Center Core Hardware Node */}
      <div
        style={{
          position: 'absolute',
          left: centerX,
          top: centerY,
          transform: `translate(-50%, -50%) scale(${pulse})`,
          width: isVertical ? 200 : 220,
          height: isVertical ? 200 : 220,
          borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(16, 185, 129, 0.32) 0%, rgba(8, 16, 13, 0.94) 72%)',
          border: '2px solid rgba(16, 185, 129, 0.85)',
          boxShadow: '0 0 60px rgba(16, 185, 129, 0.42), inset 0 0 26px rgba(16,185,129,0.28)',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          zIndex: 20,
        }}
      >
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: 13,
            letterSpacing: '0.2em',
            color: '#6EE7B7',
          }}
        >
          ON-SITE ENCLAVE
        </div>
        <div
          style={{
            fontFamily: FONTS.display,
            fontSize: isVertical ? 36 : 40,
            color: COLORS.cream,
            letterSpacing: '0.04em',
            marginTop: 4,
          }}
        >
          VARA-1
        </div>
        <div
          style={{
            marginTop: 6,
            padding: '4px 12px',
            borderRadius: 999,
            backgroundColor: 'rgba(16, 185, 129, 0.22)',
            border: '1px solid rgba(110, 231, 183, 0.45)',
            fontFamily: FONTS.mono,
            fontSize: 13,
            color: '#6EE7B7',
          }}
        >
          14ms LOCAL
        </div>
      </div>

      {/* 4 Orbiting Frosted Nodes */}
      {NODES.map((node, i) => {
        const sp = spring({frame: Math.max(0, frame - node.enter), fps, config: SPRING_SNAPPY});
        const nx = width * (isVertical ? (i % 2 === 0 ? 0.27 : 0.73) : node.xPct);
        const ny = height * (isVertical ? (i < 2 ? 0.31 : 0.67) : node.yPct);
        return (
          <div
            key={node.title}
            style={{
              position: 'absolute',
              left: nx,
              top: ny,
              transform: `translate(-50%, -50%) scale(${0.75 + 0.25 * sp})`,
              opacity: interpolate(sp, [0, 0.35], [0, 1], {extrapolateRight: 'clamp'}),
              minWidth: isVertical ? 230 : 280,
              padding: isVertical ? '14px 18px' : '16px 24px',
              borderRadius: 18,
              background: 'linear-gradient(145deg, rgba(13, 25, 21, 0.94), rgba(8, 15, 12, 0.97))',
              border: '1.5px solid rgba(16, 185, 129, 0.55)',
              boxShadow: '0 18px 42px rgba(0, 0, 0, 0.7), 0 0 20px rgba(16, 185, 129, 0.2)',
              zIndex: 22,
            }}
          >
            <div
              style={{
                fontFamily: FONTS.sans,
                fontWeight: 800,
                fontSize: isVertical ? 19 : 21,
                color: COLORS.cream,
                letterSpacing: '0.03em',
              }}
            >
              {node.title}
            </div>
            <div
              style={{
                marginTop: 4,
                fontFamily: FONTS.mono,
                fontSize: isVertical ? 13 : 14,
                color: '#6EE7B7',
              }}
            >
              {node.sub}
            </div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
