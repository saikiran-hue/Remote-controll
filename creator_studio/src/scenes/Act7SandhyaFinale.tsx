import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  interpolate,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {COLORS, FONTS} from '../theme';

export const Act7SandhyaFinale: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  const camScale = interpolate(frame, [0, durationInFrames], [1.0, 1.075], {
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.25, 0.1, 0.25, 1),
  });

  // Monumental Trailer Typography reveals cleanly after golden sunset opens
  const titleIn = interpolate(frame, [30, 48], [105, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  const bigIn = interpolate(frame, [36, 56], [105, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  const titleOp = interpolate(frame, [26, 40], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const trackingEm = interpolate(frame, [36, durationInFrames], [0.09, 0.04], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const ruleW = interpolate(frame, [28, 52], [0, isVertical ? 64 : 110], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const leakOp = interpolate(frame, [26, 60, durationInFrames], [0, 0.24, 0.16], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const footerOp = interpolate(frame, [54, 72], [0, 0.88], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{backgroundColor: '#050403', overflow: 'hidden'}}>
      <Sequence from={4}>
        <Audio src={staticFile('tts/tts_finale.wav')} volume={1} />
      </Sequence>

      {/* 100% Full-Bleed Intact Golden Sandhya Courtyard Footage (ZERO Cutout Overlay!) */}
      <AbsoluteFill
        style={{
          transform: `scale(${camScale})`,
          transformOrigin: '50% 42%',
        }}
      >
        <OffthreadVideo
          src={staticFile('clips/s10.mp4')}
          muted
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            objectPosition: isVertical ? '50% 40%' : '50% 38%',
          }}
        />
      </AbsoluteFill>

      {/* Subtle warm golden sun flare drifting gently over courtyard */}
      {leakOp > 0.01 && (
        <Img
          src={staticFile('textures/light_leak_gold.png')}
          style={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            opacity: leakOp,
            transform: `translateX(${interpolate(frame, [0, durationInFrames], [6, -6])}%)`,
            pointerEvents: 'none',
          }}
        />
      )}

      {/* Radial theatrical vignette so trailer typography has monumental contrast */}
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(ellipse at 50% 48%, rgba(4,2,1,0.18) 0%, rgba(4,2,1,0.72) 100%)',
          pointerEvents: 'none',
        }}
      />

      {/* Monumental Centered Cinema Trailer End-Title (Zero Borders / Badges) */}
      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          paddingBottom: isVertical ? 140 : 40,
          opacity: titleOp,
          pointerEvents: 'none',
          zIndex: 20,
        }}
      >
        <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '0 40px'}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 18, marginBottom: 14}}>
            <div style={{width: ruleW, height: 1, backgroundColor: COLORS.saffronBright}} />
            <span
              style={{
                fontFamily: FONTS.mono,
                fontSize: isVertical ? 14 : 15,
                fontWeight: 700,
                letterSpacing: '0.28em',
                color: COLORS.saffronBright,
                textTransform: 'uppercase',
                textShadow: '0 2px 12px rgba(0,0,0,0.9)',
              }}
            >
              HOLOSPECTRA SANCTUARY
            </span>
            <div style={{width: ruleW, height: 1, backgroundColor: COLORS.saffronBright}} />
          </div>

          <div style={{overflow: 'hidden'}}>
            <div
              style={{
                fontFamily: FONTS.serif,
                fontStyle: 'italic',
                fontWeight: 700,
                fontSize: isVertical ? 68 : 84,
                lineHeight: 1.0,
                color: COLORS.cream,
                transform: `translateY(${titleIn}%)`,
                textShadow: '0 8px 28px rgba(0, 0, 0, 0.92)',
              }}
            >
              Tradition,
            </div>
          </div>

          <div style={{overflow: 'hidden', marginTop: 4}}>
            <div
              style={{
                fontFamily: FONTS.display,
                fontSize: isVertical ? 96 : 134,
                lineHeight: 0.95,
                letterSpacing: `${trackingEm}em`,
                color: COLORS.saffronBright,
                textTransform: 'uppercase',
                transform: `translateY(${bigIn}%)`,
                textShadow: '0 10px 36px rgba(0, 0, 0, 0.94)',
              }}
            >
              REMEMBERED.
            </div>
          </div>
        </div>
      </AbsoluteFill>

      {/* Clean Trailer Signoff Line Safely Above Lower 2.39:1 Letterbox Bar */}
      <div
        style={{
          position: 'absolute',
          left: 48,
          right: 48,
          bottom: isVertical ? 148 : 150,
          textAlign: 'center',
          opacity: footerOp,
          fontFamily: FONTS.mono,
          fontSize: isVertical ? 14 : 14,
          fontWeight: 600,
          letterSpacing: '0.24em',
          color: COLORS.cream,
          textTransform: 'uppercase',
          textShadow: '0 2px 12px rgba(0, 0, 0, 0.94)',
          pointerEvents: 'none',
          zIndex: 25,
        }}
      >
        AIR-GAPPED AI · CONSENT-FIRST · BUILT FOR KASHI & BEYOND
      </div>
    </AbsoluteFill>
  );
};
