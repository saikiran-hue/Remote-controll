import React from 'react';
import {
  AbsoluteFill,
  Audio,
  interpolate,
  OffthreadVideo,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {DepthSandwichHero} from '../components/DepthSandwichHero';
import {COLORS, FONTS, SPRING_SNAPPY} from '../theme';

const BADGES = ['AIR-GAPPED AI', 'CONSENT-FIRST', 'VARA-1 SERIES'];

export const Act7SandhyaFinale: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  const swapFrame = 42;
  const heroOp = interpolate(frame, [swapFrame, swapFrame + 16], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const ctaEnter = spring({
    frame: Math.max(0, frame - (swapFrame + 18)),
    fps,
    config: SPRING_SNAPPY,
  });

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg, overflow: 'hidden'}}>
      <Sequence from={4}>
        <Audio src={staticFile('tts/tts_finale.wav')} volume={1} />
      </Sequence>
      <Sequence from={swapFrame + 10}>
        <Audio src={staticFile('sfx/sub_impact.wav')} volume={0.65} />
      </Sequence>

      {/* Golden Sandhya Live Camera Arc Opening (unmounted once depth sandwich hits full opacity) */}
      {heroOp < 0.99 && (
        <AbsoluteFill
          style={{
            transform: `scale(${interpolate(frame, [0, durationInFrames], [1.0, 1.07])})`,
          }}
        >
          <OffthreadVideo
            src={staticFile('clips/s10.mp4')}
            muted
            style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: '50% 38%'}}
          />
        </AbsoluteFill>
      )}

      {/* Dissolve Smoothly Into Rotoscoped Depth Sandwich Finale Behind Both Subjects */}
      {frame >= swapFrame && (
        <Sequence from={swapFrame} durationInFrames={Math.max(1, durationInFrames - swapFrame)}>
          <AbsoluteFill style={{opacity: heroOp}}>
            <DepthSandwichHero
              bgVideo="clips/s10.mp4"
              fgCutoutImage="cutouts/ananya_acharya_fg.png"
              eyebrow="HOLOSPECTRA SANCTUARY"
              topLine="TRADITION."
              bottomLine="REMEMBERED."
              accentColor={COLORS.saffron}
              objectPosition="50% 35%"
            />
          </AbsoluteFill>
        </Sequence>
      )}

      {/* Staggered Frosted Glass Feature Pills + Finale Signoff */}
      {frame >= swapFrame + 12 && (
        <div
          style={{
            position: 'absolute',
            bottom: isVertical ? 180 : 88,
            left: 32,
            right: 32,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            gap: 16,
            zIndex: 35,
            opacity: interpolate(ctaEnter, [0, 0.4], [0, 1], {extrapolateRight: 'clamp'}),
            transform: `translateY(${interpolate(ctaEnter, [0, 1], [28, 0])}px)`,
          }}
        >
          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              justifyContent: 'center',
              gap: isVertical ? 10 : 16,
            }}
          >
            {BADGES.map((b, i) => {
              const pSp = spring({
                frame: Math.max(0, frame - (swapFrame + 18 + i * 6)),
                fps,
                config: SPRING_SNAPPY,
              });
              return (
                <div
                  key={b}
                  style={{
                    padding: isVertical ? '10px 18px' : '11px 24px',
                    borderRadius: 999,
                    background: 'linear-gradient(145deg, rgba(22, 15, 10, 0.93), rgba(11, 8, 6, 0.96))',
                    border: '1px solid rgba(245, 158, 11, 0.52)',
                    boxShadow: '0 10px 28px rgba(0, 0, 0, 0.65)',
                    fontFamily: FONTS.mono,
                    fontWeight: 700,
                    fontSize: isVertical ? 14 : 15,
                    letterSpacing: '0.12em',
                    color: COLORS.saffronBright,
                    scale: String(0.8 + 0.2 * pSp),
                    opacity: pSp,
                  }}
                >
                  {b}
                </div>
              );
            })}
          </div>

          <div
            style={{
              fontFamily: FONTS.sans,
              fontWeight: 700,
              fontSize: isVertical ? 17 : 19,
              letterSpacing: '0.16em',
              textTransform: 'uppercase',
              color: COLORS.cream,
              textShadow: '0 2px 12px rgba(0,0,0,0.9)',
            }}
          >
            SOVEREIGN BY DESIGN · BUILT FOR KASHI & BEYOND
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};
