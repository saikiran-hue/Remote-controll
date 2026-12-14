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
import {EditorialCaptions, type WordCaption} from '../components/EditorialCaptions';
import {COLORS, FONTS} from '../theme';

const STRIP_FRAMES = [
  'refs/temple_dawn_corridor.png',
  'refs/edge_sanctuary_unit.png',
  'refs/acharya_kiosk_wide.png',
];

export const Act6MemoryClimax: React.FC<{
  captions: WordCaption[];
  hookFrames: number;
  mode?: 'full' | 'short';
}> = ({captions, hookFrames, mode = 'full'}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  // Phase A (0 .. hookFrames): 35mm Film Contact-Sheet Time-Scrub
  const dayVal = Math.round(
    interpolate(frame, [4, Math.max(20, hookFrames - 22)], [1, 14], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.bezier(0.16, 1, 0.3, 1),
    }),
  );

  const stripX = interpolate(frame, [0, hookFrames], [width * 0.06, -width * 0.62], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.35, 0.1, 0.25, 1),
  });

  // Phase B (hookFrames .. end): Reunion Live Action + Motivated Emotional Climax Push-In
  const subFrame = Math.max(0, frame - hookFrames);
  const subSec = subFrame / fps;

  const panFocus = isVertical
    ? interpolate(subSec, [5.1, 5.7, 9.5, 10.2], [72, 26, 26, 62], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 50;

  // Push smoothly right as Ananya delivers "Everything succeeded, Acharyaji — he came home today!"
  const reunionPush = interpolate(subSec, [0, 4.9, 5.6, 9.4, 15.5], [1.0, 1.03, 1.12, 1.13, 1.07], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.25, 0.1, 0.25, 1),
  });

  // Auto-fading documentary date/recognition stamp (no pill border box)
  const tagIn = interpolate(subFrame, [6, 18], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const tagOut = interpolate(subFrame, [84, 102], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const tagOp = Math.min(tagIn, tagOut);

  const frameCardW = isVertical ? 640 : 780;
  const frameCardH = Math.round(frameCardW * (isVertical ? 1.15 : 0.64));

  return (
    <AbsoluteFill style={{backgroundColor: '#0A0806', overflow: 'hidden'}}>
      {/* Phase A Narration (full mode) + 35mm contact sheet mechanical shutter ticks */}
      {mode === 'full' && (
        <Sequence from={3} durationInFrames={Math.max(1, hookFrames - 2)}>
          <Audio src={staticFile('tts/tts_return.wav')} volume={1} />
        </Sequence>
      )}
      <Sequence from={6}>
        <Audio src={staticFile('sfx/shutter-old.wav')} volume={0.44} />
      </Sequence>
      {hookFrames >= 90 && (
        <>
          <Sequence from={44}>
            <Audio src={staticFile('sfx/switch.wav')} volume={0.34} />
          </Sequence>
          <Sequence from={82}>
            <Audio src={staticFile('sfx/shutter-old.wav')} volume={0.48} />
          </Sequence>
        </>
      )}

      {/* PHASE A (0 .. hookFrames): 35mm Contact-Sheet Film Scrub */}
      {frame < hookFrames && (
        <AbsoluteFill style={{backgroundColor: '#0B0806'}}>
          {/* Scrolling Film Strip of Kashi Photographs */}
          <div
            style={{
              position: 'absolute',
              top: '50%',
              left: 0,
              display: 'flex',
              alignItems: 'center',
              gap: isVertical ? 28 : 42,
              transform: `translate(${stripX}px, -54%)`,
            }}
          >
            {STRIP_FRAMES.map((src, idx) => (
              <div
                key={idx}
                style={{
                  width: frameCardW,
                  height: frameCardH,
                  padding: '14px 12px',
                  backgroundColor: '#17120E',
                  border: '1px solid rgba(250, 244, 236, 0.14)',
                  boxShadow: '0 22px 54px rgba(0, 0, 0, 0.72)',
                  flexShrink: 0,
                }}
              >
                <Img
                  src={staticFile(src)}
                  style={{width: '100%', height: '100%', objectFit: 'cover'}}
                />
              </div>
            ))}
          </div>

          {/* Warm darkening vignette pulling eye cleanly to Day counter */}
          <AbsoluteFill
            style={{
              background:
                'radial-gradient(ellipse at 50% 50%, rgba(10,8,6,0.34) 0%, rgba(6,4,3,0.88) 78%)',
              pointerEvents: 'none',
            }}
          />

          {/* Bold Editorial Timeline Flip Display */}
          <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', pointerEvents: 'none'}}>
            <div style={{textAlign: 'center', padding: '0 40px'}}>
              <div
                style={{
                  fontFamily: FONTS.mono,
                  fontSize: isVertical ? 16 : 16,
                  fontWeight: 700,
                  letterSpacing: '0.28em',
                  color: COLORS.cream,
                  opacity: 0.78,
                  marginBottom: 8,
                }}
              >
                RETURN TO KASHI
              </div>
              <div
                style={{
                  fontFamily: FONTS.display,
                  fontSize: isVertical ? 108 : 138,
                  lineHeight: 0.94,
                  color: COLORS.saffronBright,
                  fontVariantNumeric: 'tabular-nums',
                  textShadow: '0 10px 36px rgba(0, 0, 0, 0.92)',
                }}
              >
                {dayVal >= 14 ? '14 DAYS LATER' : `DAY ${String(dayVal).padStart(2, '0')}`}
              </div>
              <div
                style={{
                  marginTop: 12,
                  fontFamily: FONTS.serif,
                  fontStyle: 'italic',
                  fontWeight: 700,
                  fontSize: isVertical ? 32 : 38,
                  color: COLORS.cream,
                  textShadow: '0 4px 18px rgba(0, 0, 0, 0.92)',
                }}
              >
                And Acharyaji remembers what mattered most.
              </div>
            </div>
          </AbsoluteFill>
        </AbsoluteFill>
      )}

      {/* PHASE B (hookFrames .. end): Reunion Live Action with Motivated Climax Push-In */}
      {frame >= hookFrames && (
        <Sequence from={hookFrames} durationInFrames={Math.max(1, durationInFrames - hookFrames)}>
          <AbsoluteFill
            style={{
              transform: `scale(${reunionPush})`,
              transformOrigin: isVertical ? `${panFocus}% 36%` : '34% 38%',
            }}
          >
            <OffthreadVideo
              src={staticFile('clips/s09.mp4')}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                objectPosition: `${panFocus}% 36%`,
              }}
            />
          </AbsoluteFill>

          {/* Auto-Fading Upper-Left Documentary Timestamp (no box/pill border) */}
          {tagOp > 0.01 && (
            <div
              style={{
                position: 'absolute',
                top: isVertical ? 132 : 52,
                left: isVertical ? 52 : 76,
                opacity: tagOp,
                paddingLeft: 14,
                borderLeft: `2px solid ${COLORS.saffronBright}`,
                pointerEvents: 'none',
                zIndex: 25,
                textShadow: '0 2px 12px rgba(0, 0, 0, 0.92)',
              }}
            >
              <div
                style={{
                  fontFamily: FONTS.mono,
                  fontSize: 13,
                  fontWeight: 700,
                  letterSpacing: '0.20em',
                  color: COLORS.saffronBright,
                }}
              >
                14 DAYS LATER · KASHI
              </div>
              <div
                style={{
                  marginTop: 2,
                  fontFamily: FONTS.serif,
                  fontStyle: 'italic',
                  fontWeight: 700,
                  fontSize: isVertical ? 24 : 24,
                  color: COLORS.cream,
                }}
              >
                Recognised locally · Ananya
              </div>
            </div>
          )}

          <EditorialCaptions captions={captions} />
        </Sequence>
      )}
    </AbsoluteFill>
  );
};
