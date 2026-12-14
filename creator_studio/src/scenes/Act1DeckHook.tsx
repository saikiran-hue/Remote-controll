import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  interpolate,
  OffthreadVideo,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {BackdropBlueprint} from '../components/BackdropBlueprint';
import {DepthSandwichHero} from '../components/DepthSandwichHero';
import {COLORS, FONTS, SPRING_SNAPPY} from '../theme';

export const Act1DeckHook: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  // Phase 1 (0..62f): 3D Fanned Card Deck Hook -> Zoom through center card bezel into Phase 2
  const zoomStart = 50;
  const zoomEnd = 68;
  const zoomT = interpolate(frame, [zoomStart, zoomEnd], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.76, 0, 0.24, 1),
  });

  const deckEntrance = spring({frame, fps, config: SPRING_SNAPPY});
  const leftFan = spring({frame: Math.max(0, frame - 6), fps, config: SPRING_SNAPPY});
  const rightFan = spring({frame: Math.max(0, frame - 10), fps, config: SPRING_SNAPPY});

  const centerScale = interpolate(zoomT, [0, 1], [0.92 + 0.08 * deckEntrance, 3.3]);
  const sideFlyOut = interpolate(zoomT, [0, 1], [0, isVertical ? 540 : 880]);
  const deckLayerOp = interpolate(frame, [62, 70], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const cardW = isVertical ? Math.round(width * 0.56) : Math.round(width * 0.29);
  const cardH = Math.round(cardW * (isVertical ? 1.25 : 0.72));
  const fanX = isVertical ? Math.round(width * 0.23) : Math.round(width * 0.26);

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg, overflow: 'hidden'}}>
      {/* Narration + Beat SFX */}
      <Sequence from={4}>
        <Audio src={staticFile('tts/tts_hook.wav')} volume={1} />
      </Sequence>
      <Audio src={staticFile('sfx/sub_impact.wav')} volume={0.7} />
      <Sequence from={8}>
        <Audio src={staticFile('sfx/mouse-click.wav')} volume={0.5} />
      </Sequence>
      <Sequence from={50}>
        <Audio src={staticFile('sfx/whoosh.wav')} volume={0.75} />
      </Sequence>
      <Sequence from={62}>
        <Audio src={staticFile('sfx/sub_impact.wav')} volume={0.6} />
      </Sequence>

      {/* PHASE 2: Rotoscoped Depth Sandwich Behind Acharyaji Cutout (60f..end) */}
      {frame >= 56 && (
        <Sequence from={56} durationInFrames={Math.max(1, durationInFrames - 56)}>
          <DepthSandwichHero
            bgVideo="clips/s02.mp4"
            fgCutoutImage="cutouts/acharya_closeup_fg.png"
            eyebrow="KASHI DARSHAN REALITY"
            topLine="10,000 PILGRIMS"
            bottomLine="3 SECONDS EACH"
            accentColor={COLORS.saffron}
            objectPosition="50% 25%"
          />
        </Sequence>
      )}

      {/* PHASE 1: 3D Fanned Card Deck Hook over Moving B-Roll + Blueprint Grid */}
      {deckLayerOp > 0.01 && (
        <AbsoluteFill style={{opacity: deckLayerOp}}>
          <BackdropBlueprint tint="saffron" />
          <AbsoluteFill style={{opacity: 0.28}}>
            <OffthreadVideo
              src={staticFile('clips/s02.mp4')}
              muted
              style={{width: '100%', height: '100%', objectFit: 'cover'}}
            />
          </AbsoluteFill>
          <AbsoluteFill
            style={{
              background:
                'radial-gradient(circle at 50% 48%, rgba(245,158,11,0.12) 0%, rgba(8,5,4,0.82) 72%)',
            }}
          />

          {/* Top Kinetic Hook Header */}
          <div
            style={{
              position: 'absolute',
              top: isVertical ? height * 0.14 : 68,
              left: 0,
              right: 0,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              opacity: interpolate(zoomT, [0, 0.35], [1, 0], {extrapolateRight: 'clamp'}),
              scale: String(0.9 + 0.1 * deckEntrance),
            }}
          >
            <div
              style={{
                fontFamily: FONTS.mono,
                fontSize: isVertical ? 16 : 17,
                letterSpacing: '0.24em',
                color: COLORS.saffron,
                textTransform: 'uppercase',
                marginBottom: 8,
              }}
            >
              EVERY DAWN AT VARANASI
            </div>
            <div
              style={{
                fontFamily: FONTS.display,
                fontSize: isVertical ? 64 : 74,
                lineHeight: 0.96,
                letterSpacing: '0.02em',
                color: COLORS.cream,
                textAlign: 'center',
                textTransform: 'uppercase',
              }}
            >
              PRESENCE <span style={{color: COLORS.saffron, textShadow: `0 0 28px ${COLORS.saffron}`}}>AT SCALE</span>
            </div>
          </div>

          {/* 3D Perspective Fanned Deck */}
          <AbsoluteFill
            style={{
              justifyContent: 'center',
              alignItems: 'center',
              perspective: 1400,
              paddingTop: isVertical ? 120 : 80,
            }}
          >
            {/* Left Fanned Card */}
            <div
              style={{
                position: 'absolute',
                width: cardW,
                height: cardH,
                borderRadius: 24,
                overflow: 'hidden',
                backgroundColor: '#090604',
                border: '1.5px solid rgba(239, 68, 68, 0.55)',
                boxShadow: '0 24px 60px rgba(0,0,0,0.75)',
                transform: `translateX(${-fanX * leftFan - sideFlyOut}px) translateY(22px) rotateZ(-9deg) rotateY(16deg) scale(0.92)`,
                opacity: leftFan,
              }}
            >
              <Img
                src={staticFile('refs/temple_dawn_corridor.png')}
                style={{width: '100%', height: '100%', objectFit: 'cover', opacity: 0.80}}
              />
              <div
                style={{
                  position: 'absolute',
                  bottom: 16,
                  left: 16,
                  padding: '6px 14px',
                  borderRadius: 999,
                  backgroundColor: 'rgba(239, 68, 68, 0.92)',
                  fontFamily: FONTS.mono,
                  fontSize: 14,
                  fontWeight: 700,
                  color: '#fff',
                }}
              >
                3s PER PILGRIM
              </div>
            </div>

            {/* Right Fanned Card */}
            <div
              style={{
                position: 'absolute',
                width: cardW,
                height: cardH,
                borderRadius: 24,
                overflow: 'hidden',
                backgroundColor: '#090604',
                border: '1.5px solid rgba(16, 185, 129, 0.55)',
                boxShadow: '0 24px 60px rgba(0,0,0,0.75)',
                transform: `translateX(${fanX * rightFan + sideFlyOut}px) translateY(22px) rotateZ(9deg) rotateY(-16deg) scale(0.92)`,
                opacity: rightFan,
              }}
            >
              <Img
                src={staticFile('refs/edge_sanctuary_unit.png')}
                style={{width: '100%', height: '100%', objectFit: 'cover', opacity: 0.80}}
              />
              <div
                style={{
                  position: 'absolute',
                  bottom: 16,
                  right: 16,
                  padding: '6px 14px',
                  borderRadius: 999,
                  backgroundColor: 'rgba(16, 185, 129, 0.92)',
                  fontFamily: FONTS.mono,
                  fontSize: 14,
                  fontWeight: 700,
                  color: '#041E15',
                }}
              >
                ZERO CLOUD
              </div>
            </div>

            {/* Center Hero Card (Camera Zooms Straight Through This Card) */}
            <div
              style={{
                position: 'relative',
                width: Math.round(cardW * 1.12),
                height: Math.round(cardH * 1.12),
                borderRadius: 28,
                overflow: 'hidden',
                border: `2px solid ${COLORS.saffron}`,
                boxShadow: `0 30px 90px rgba(0,0,0,0.9), 0 0 42px rgba(245, 158, 11, 0.35)`,
                transform: `scale(${centerScale})`,
                zIndex: 5,
              }}
            >
              <Img
                src={staticFile('refs/acharya_closeup.png')}
                style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: '50% 25%'}}
              />
              <div
                style={{
                  position: 'absolute',
                  inset: 0,
                  background: 'linear-gradient(to top, rgba(8,5,4,0.86) 0%, transparent 55%)',
                }}
              />
              <div
                style={{
                  position: 'absolute',
                  top: 16,
                  left: 16,
                  padding: '6px 14px',
                  borderRadius: 999,
                  backgroundColor: COLORS.saffron,
                  fontFamily: FONTS.mono,
                  fontSize: 14,
                  fontWeight: 800,
                  color: '#1A0E04',
                }}
              >
                HOLOSPECTRA 4K
              </div>
              <div
                style={{
                  position: 'absolute',
                  bottom: 18,
                  left: 20,
                  right: 20,
                  fontFamily: FONTS.display,
                  fontSize: isVertical ? 32 : 34,
                  color: COLORS.cream,
                  letterSpacing: '0.03em',
                }}
              >
                SOVEREIGN ACHARYA
              </div>
            </div>
          </AbsoluteFill>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
