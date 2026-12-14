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
import {EditorialCaptions, type WordCaption} from '../components/EditorialCaptions';
import {COLORS, FONTS} from '../theme';

const PILLARS = [
  {num: '01', label: 'LISTEN', enterFrame: 138},
  {num: '02', label: 'REMEMBER', enterFrame: 192},
  {num: '03', label: 'STAY', enterFrame: 240},
];

export const Act3AcharyaLive: React.FC<{
  captions: WordCaption[];
}> = ({captions}) => {
  const frame = useCurrentFrame();
  const {durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  // 3-Stage Speech-Motivated Camera Punch-Ins (1.02 -> 1.14 on key conviction -> 1.07 settle)
  const camScale = interpolate(
    frame,
    [0, 128, 148, 212, 236, durationInFrames],
    [1.02, 1.045, 1.145, 1.135, 1.075, 1.09],
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.bezier(0.25, 0.1, 0.25, 1),
    },
  );

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg, overflow: 'hidden'}}>
      {/* Subtle tactile click accents synced to the Swiss margin index */}
      {PILLARS.map((p) => (
        <Sequence key={p.num} from={p.enterFrame}>
          <Audio src={staticFile('sfx/switch.wav')} volume={0.22} />
        </Sequence>
      ))}

      <AbsoluteFill
        style={{
          transform: `scale(${camScale})`,
          transformOrigin: isVertical ? '50% 26%' : '50% 34%',
        }}
      >
        <OffthreadVideo
          src={staticFile('clips/s06.mp4')}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            objectPosition: isVertical ? '50% 24%' : '50% 34%',
          }}
        />
      </AbsoluteFill>

      {/* Soft top-right corner gradient when index items enter (zero bordered boxes) */}
      {frame >= 134 && (
        <>
          <div
            style={{
              position: 'absolute',
              top: 0,
              right: 0,
              width: isVertical ? '72%' : '36%',
              height: isVertical ? '38%' : '38%',
              background:
                'radial-gradient(ellipse at 92% 12%, rgba(5,4,3,0.68) 0%, rgba(5,4,3,0.28) 54%, transparent 82%)',
              pointerEvents: 'none',
              zIndex: 22,
            }}
          />
          <div
            style={{
              position: 'absolute',
              top: isVertical ? 148 : 64,
              right: isVertical ? 54 : 74,
              paddingLeft: 18,
              borderLeft: '2px solid rgba(251, 191, 36, 0.65)',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'flex-start',
              gap: isVertical ? 10 : 14,
              pointerEvents: 'none',
              zIndex: 24,
            }}
          >
          {PILLARS.map((item) => {
            if (frame < item.enterFrame) return null;
            const localF = frame - item.enterFrame;
            const yShift = interpolate(localF, [0, 14], [100, 0], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            });
            const op = interpolate(localF, [0, 10], [0, 1], {extrapolateRight: 'clamp'});
            const isNewest =
              frame >= item.enterFrame &&
              (item.num === '03' || frame < PILLARS[PILLARS.indexOf(item) + 1].enterFrame);

            return (
              <div key={item.num} style={{overflow: 'hidden', opacity: op}}>
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'baseline',
                    gap: 10,
                    transform: `translateY(${yShift}%)`,
                    textShadow: '0 3px 14px rgba(0, 0, 0, 0.92)',
                  }}
                >
                  <span
                    style={{
                      fontFamily: FONTS.mono,
                      fontSize: isVertical ? 14 : 13,
                      fontWeight: 700,
                      color: COLORS.saffronBright,
                    }}
                  >
                    {item.num}
                  </span>
                  <span
                    style={{
                      fontFamily: FONTS.serif,
                      fontStyle: 'italic',
                      fontWeight: 700,
                      fontSize: isVertical ? 32 : 34,
                      color: isNewest ? '#FFFFFF' : 'rgba(250, 244, 236, 0.72)',
                      letterSpacing: '0.02em',
                    }}
                  >
                    {item.label}
                  </span>
                </div>
              </div>
            );
          })}
          </div>
        </>
      )}

      <EditorialCaptions captions={captions} />
    </AbsoluteFill>
  );
};
