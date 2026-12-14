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
import {KineticPillCaptions, type WordCaption} from '../components/KineticPillCaptions';
import {COLORS, FONTS, SPRING_SNAPPY} from '../theme';

export const Act6MemoryClimax: React.FC<{
  captions: WordCaption[];
  hookFrames: number;
  mode?: 'full' | 'short';
}> = ({captions, hookFrames, mode = 'full'}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  // Phase A: Rolling DAY 01 -> DAY 14 digital LED timer badge over atmospheric twoshot
  const dayVal = Math.round(
    interpolate(frame, [6, Math.max(24, hookFrames - 18)], [1, 14], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.bezier(0.16, 1, 0.3, 1),
    }),
  );
  const timerPop = spring({frame, fps, config: SPRING_SNAPPY});

  // Recognition badge drops in soon after reunion starts
  const recFrame = hookFrames + 14;
  const recSpring = spring({
    frame: Math.max(0, frame - recFrame),
    fps,
    config: SPRING_SNAPPY,
  });

  // In full 16:9, play full 16s reunion; in short mode, track active speaker smoothly across Turn 0 & Turn 1
  const subFrame = Math.max(0, frame - hookFrames);
  const subSec = subFrame / fps;
  const panFocus = isVertical
    ? interpolate(subSec, [5.1, 5.7, 9.5, 10.2], [72, 26, 26, 62], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 50;

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg, overflow: 'hidden'}}>
      {/* Phase A: Pre-reunion narration (full mode) + timer tick/whoosh */}
      {mode === 'full' && (
        <Sequence from={3} durationInFrames={Math.max(1, hookFrames - 2)}>
          <Audio src={staticFile('tts/tts_return.wav')} volume={1} />
        </Sequence>
      )}
      <Sequence from={0}>
        <Audio src={staticFile('sfx/shutter-modern.wav')} volume={0.5} />
      </Sequence>
      <Sequence from={Math.max(0, hookFrames - 4)}>
        <Audio src={staticFile('sfx/whip.wav')} volume={0.65} />
      </Sequence>
      <Sequence from={recFrame}>
        <Audio src={staticFile('sfx/ding.wav')} volume={0.6} />
      </Sequence>

      {/* PHASE A (0 .. hookFrames): DAY 01 -> DAY 14 Kinetic Timer Opener */}
      {frame < hookFrames && (
        <AbsoluteFill>
          <BackdropBlueprint tint="saffron" />
          <AbsoluteFill style={{opacity: 0.34}}>
            <Img
              src={staticFile('refs/ananya_acharya_twoshot_blur.png')}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                transform: `scale(${interpolate(frame, [0, hookFrames], [1.0, 1.08])})`,
              }}
            />
          </AbsoluteFill>

          <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
            <div
              style={{
                padding: isVertical ? '26px 40px' : '28px 54px',
                borderRadius: 28,
                background: 'linear-gradient(145deg, rgba(22, 15, 10, 0.94), rgba(11, 8, 6, 0.97))',
                border: `2px solid ${COLORS.saffron}`,
                boxShadow: `0 28px 80px rgba(0,0,0,0.85), 0 0 42px rgba(245, 158, 11, 0.35)`,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                scale: String(0.84 + 0.16 * timerPop),
              }}
            >
              <div
                style={{
                  fontFamily: FONTS.mono,
                  fontSize: isVertical ? 16 : 18,
                  letterSpacing: '0.26em',
                  color: COLORS.muted,
                  textTransform: 'uppercase',
                  marginBottom: 8,
                }}
              >
                RETURN VISIT · TIMELINE
              </div>
              <div
                style={{
                  fontFamily: FONTS.mono,
                  fontSize: isVertical ? 82 : 96,
                  fontWeight: 800,
                  lineHeight: 1.0,
                  color: COLORS.saffronBright,
                  fontVariantNumeric: 'tabular-nums',
                  textShadow: `0 0 32px ${COLORS.saffron}`,
                }}
              >
                {`DAY ${String(dayVal).padStart(2, '0')}`}
              </div>
              <div
                style={{
                  marginTop: 14,
                  fontFamily: FONTS.serif,
                  fontStyle: 'italic',
                  fontSize: isVertical ? 30 : 36,
                  color: COLORS.cream,
                }}
              >
                And Acharyaji remembers what mattered.
              </div>
            </div>
          </AbsoluteFill>
        </AbsoluteFill>
      )}

      {/* PHASE B (hookFrames .. end): Flow +6s Extended Reunion Live Video */}
      {frame >= hookFrames && (
        <Sequence from={hookFrames} durationInFrames={Math.max(1, durationInFrames - hookFrames)}>
          <AbsoluteFill>
            <OffthreadVideo
              src={staticFile('clips/s09.mp4')}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                objectPosition: `${panFocus}% 36%`,
              }}
            />
            <AbsoluteFill
              style={{
                background:
                  'linear-gradient(to bottom, rgba(0,0,0,0.28) 0%, transparent 25%, transparent 62%, rgba(6,4,3,0.82) 100%)',
                pointerEvents: 'none',
              }}
            />

            {/* Top Recognition Pill */}
            <div
              style={{
                position: 'absolute',
                top: isVertical ? 194 : 104,
                left: 0,
                right: 0,
                display: 'flex',
                justifyContent: 'center',
                opacity: interpolate(recSpring, [0, 0.4], [0, 1], {extrapolateRight: 'clamp'}),
                transform: `translateY(${interpolate(recSpring, [0, 1], [-40, 0])}px)`,
                zIndex: 25,
                pointerEvents: 'none',
              }}
            >
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 14,
                  padding: isVertical ? '12px 22px' : '12px 26px',
                  borderRadius: 999,
                  background: 'linear-gradient(145deg, rgba(22, 15, 10, 0.94), rgba(11, 8, 6, 0.97))',
                  border: `1.5px solid ${COLORS.saffron}`,
                  boxShadow: `0 16px 40px rgba(0,0,0,0.7), 0 0 24px rgba(245,158,11,0.3)`,
                }}
              >
                <span
                  style={{
                    width: 12,
                    height: 12,
                    borderRadius: '50%',
                    backgroundColor: COLORS.saffronBright,
                    boxShadow: `0 0 12px ${COLORS.saffronBright}`,
                  }}
                />
                <span
                  style={{
                    fontFamily: FONTS.sans,
                    fontWeight: 800,
                    fontSize: isVertical ? 17 : 18,
                    color: COLORS.cream,
                  }}
                >
                  RECOGNISED LOCALLY · ANANYA
                </span>
                <span
                  style={{
                    fontFamily: FONTS.mono,
                    fontSize: isVertical ? 13 : 14,
                    color: COLORS.saffron,
                  }}
                >
                  LAST VISIT: 14 DAYS AGO
                </span>
              </div>
            </div>

            <KineticPillCaptions captions={captions} accentColor={COLORS.saffronBright} />
          </AbsoluteFill>
        </Sequence>
      )}
    </AbsoluteFill>
  );
};
