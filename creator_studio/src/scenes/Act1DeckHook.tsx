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
import {BrushHighlight} from '../components/BrushHighlight';
import {COLORS, FONTS} from '../theme';

export const Act1DeckHook: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  // Phase 1 (0..82f): Cold-Open Full-Bleed Moving Pilgrims + Rolling Counter & Marigold Brush
  const smashFrame = 80;
  const isPortraitPhase = frame >= smashFrame;

  const crowdScale = interpolate(frame, [0, smashFrame], [1.0, 1.13], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.25, 0.1, 0.25, 1),
  });

  const counterNum = Math.round(
    interpolate(frame, [4, 52], [1200, 10000], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.bezier(0.16, 1, 0.3, 1),
    }),
  );

  const hookReveal = interpolate(frame, [2, 16], [100, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  // Flash optical light leak right across shutter smash frame 76..86
  const flashOp = interpolate(frame, [76, 80, 86], [0, 0.92, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  // Phase 2 (80..end): Pixel-Registered Magazine Cover Rotoscope Behind Acharyaji
  const p2Frame = Math.max(0, frame - smashFrame);
  const p2Dur = Math.max(1, durationInFrames - smashFrame);
  const bgPush = interpolate(p2Frame, [0, p2Dur], [1.0, 1.035], {extrapolateRight: 'clamp'});
  const fgPush = interpolate(p2Frame, [0, p2Dur], [1.0, 1.062], {extrapolateRight: 'clamp'});

  const headlineReveal = interpolate(p2Frame, [2, 18], [105, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  const subReveal = interpolate(p2Frame, [8, 22], [105, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg, overflow: 'hidden'}}>
      <Sequence from={4}>
        <Audio src={staticFile('tts/tts_hook.wav')} volume={1} />
      </Sequence>
      <Sequence from={78}>
        <Audio src={staticFile('sfx/shutter-old.wav')} volume={0.62} />
      </Sequence>

      {/* PHASE 1: Vivid Cold-Open Kashi Footsteps */}
      {!isPortraitPhase && (
        <AbsoluteFill>
          <AbsoluteFill
            style={{
              transform: `scale(${crowdScale})`,
              transformOrigin: '50% 48%',
            }}
          >
            <OffthreadVideo
              src={staticFile('clips/s02.mp4')}
              muted
              style={{width: '100%', height: '100%', objectFit: 'cover'}}
            />
          </AbsoluteFill>

          {/* Soft bottom cinema contrast gradient (no heavy wall) */}
          <AbsoluteFill
            style={{
              background:
                'linear-gradient(to top, rgba(6,4,3,0.78) 0%, rgba(6,4,3,0.22) 48%, rgba(6,4,3,0.34) 100%)',
              pointerEvents: 'none',
            }}
          />

          {/* Baseline-Masked Large Editorial Number + Brushed Subhead */}
          <div
            style={{
              position: 'absolute',
              left: isVertical ? 56 : 110,
              right: isVertical ? 56 : 110,
              bottom: isVertical ? 260 : 118,
              display: 'flex',
              flexDirection: 'column',
              alignItems: isVertical ? 'center' : 'flex-start',
              pointerEvents: 'none',
            }}
          >
            <div style={{overflow: 'hidden'}}>
              <div
                style={{
                  fontFamily: FONTS.display,
                  fontSize: isVertical ? 128 : 158,
                  lineHeight: 0.92,
                  color: COLORS.cream,
                  letterSpacing: '0.015em',
                  fontVariantNumeric: 'tabular-nums',
                  transform: `translateY(${hookReveal}%)`,
                  textShadow: '0 8px 34px rgba(0,0,0,0.88)',
                }}
              >
                {counterNum.toLocaleString('en-US')}
              </div>
            </div>

            <div
              style={{
                position: 'relative',
                marginTop: 8,
                overflow: 'hidden',
                padding: '6px 16px 8px 0px',
              }}
            >
              <BrushHighlight
                enterFrame={10}
                durationFrames={16}
                variant="gold"
                style={{
                  position: 'absolute',
                  left: -10,
                  bottom: 2,
                  width: isVertical ? 470 : 520,
                  height: 36,
                  objectFit: 'fill',
                  opacity: 0.92,
                }}
              />
              <div
                style={{
                  position: 'relative',
                  fontFamily: FONTS.serif,
                  fontStyle: 'italic',
                  fontWeight: 700,
                  fontSize: isVertical ? 40 : 48,
                  color: '#FFFFFF',
                  transform: `translateY(${hookReveal}%)`,
                  textShadow: '0 4px 16px rgba(0,0,0,0.92)',
                }}
              >
                footsteps every morning
              </div>
            </div>
          </div>
        </AbsoluteFill>
      )}

      {/* PHASE 2: Pixel-Registered Magazine Portrait Depth Sandwich Behind Acharyaji */}
      {isPortraitPhase && (
        <AbsoluteFill>
          {/* LAYER 1: Real background photo/motion (identical framing with foreground!) */}
          <AbsoluteFill
            style={{
              transform: `scale(${bgPush})`,
              transformOrigin: isVertical ? '50% 60%' : '50% 28%',
            }}
          >
            <Img
              src={staticFile(isVertical ? 'refs/temple_dawn_corridor.png' : 'refs/acharya_closeup.png')}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                objectPosition: isVertical ? '50% 50%' : '50% 25%',
              }}
            />
          </AbsoluteFill>

          {/* Subtle top warm darkening scrim so big behind-head text stays sculptural */}
          <AbsoluteFill
            style={{
              background: isVertical
                ? 'linear-gradient(to bottom, rgba(6,4,3,0.68) 0%, rgba(6,4,3,0.18) 54%, rgba(6,4,3,0.52) 100%)'
                : 'linear-gradient(to bottom, rgba(6,4,3,0.62) 0%, rgba(6,4,3,0.14) 55%, rgba(6,4,3,0.48) 100%)',
              pointerEvents: 'none',
            }}
          />

          {/* LAYER 2: Editorial Italic Above Crown + Giant Display Type MASKED BEHIND Acharyaji */}
          <div
            style={{
              position: 'absolute',
              top: isVertical ? Math.round(height * 0.14) : 44,
              left: 36,
              right: 36,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              pointerEvents: 'none',
            }}
          >
            <div style={{overflow: 'hidden', marginBottom: 4}}>
              <div
                style={{
                  fontFamily: FONTS.serif,
                  fontStyle: 'italic',
                  fontWeight: 700,
                  fontSize: isVertical ? 38 : 42,
                  color: COLORS.cream,
                  textAlign: 'center',
                  transform: `translateY(${subReveal}%)`,
                  textShadow: '0 4px 20px rgba(0, 0, 0, 0.94)',
                }}
              >
                Just three fleeting seconds —
              </div>
            </div>
            <div style={{overflow: 'hidden'}}>
              <div
                style={{
                  fontFamily: FONTS.display,
                  fontSize: isVertical ? 128 : 168,
                  lineHeight: 0.92,
                  letterSpacing: '0.02em',
                  color: COLORS.saffronBright,
                  textTransform: 'uppercase',
                  textAlign: 'center',
                  transform: `translateY(${headlineReveal}%)`,
                  textShadow: '0 8px 34px rgba(0, 0, 0, 0.88)',
                }}
              >
                AT THE SANCTUM
              </div>
            </div>
          </div>

          {/* LAYER 3: Registered Foreground Acharyaji Cutout (identical scale/origin -> zero ghosting) */}
          <AbsoluteFill
            style={{
              transform: `scale(${fgPush})`,
              transformOrigin: isVertical ? '50% 88%' : '50% 28%',
              pointerEvents: 'none',
            }}
          >
            {isVertical ? (
              <Img
                src={staticFile('cutouts/acharya_closeup_fg.png')}
                style={{
                  position: 'absolute',
                  bottom: 0,
                  left: '-14%',
                  width: '128%',
                  height: '68%',
                  objectFit: 'contain',
                  objectPosition: '50% 100%',
                }}
              />
            ) : (
              <Img
                src={staticFile('cutouts/acharya_closeup_fg.png')}
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'cover',
                  objectPosition: '50% 25%',
                }}
              />
            )}
          </AbsoluteFill>
        </AbsoluteFill>
      )}

      {/* Optical Gold Film Flash over the Smash Cut */}
      {flashOp > 0.01 && (
        <AbsoluteFill style={{opacity: flashOp, pointerEvents: 'none'}}>
          <Img
            src={staticFile('textures/light_leak_gold.png')}
            style={{width: '100%', height: '100%', objectFit: 'cover'}}
          />
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
