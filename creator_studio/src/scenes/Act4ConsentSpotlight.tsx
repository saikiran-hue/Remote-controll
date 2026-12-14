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
import {EditorialCaptions, type WordCaption} from '../components/EditorialCaptions';
import {COLORS, FONTS, SPRING_SNAPPY} from '../theme';

export const Act4ConsentSpotlight: React.FC<{
  captions: WordCaption[];
  turnWindows: Array<{turn_index: number; start_sec: number; end_sec: number}>;
}> = ({captions, turnWindows}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isVertical = height > width;
  const sec = frame / fps;

  const t1Start = turnWindows[1]?.start_sec ?? 4.01;
  const t2Start = turnWindows[2]?.start_sec ?? 8.2;

  // Dynamic Multi-Cam Reframing between wide, Ananya close-up (left), and Acharyaji reaction (right)
  const focusSide = interpolate(
    sec,
    [t1Start - 0.35, t1Start + 0.18, t2Start - 0.35, t2Start + 0.18],
    [0.5, 0, 0, 1],
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.bezier(0.65, 0, 0.35, 1),
    },
  );

  // Subtle multi-cam crop even in 16:9: wide (1.03) -> Ananya punch-in (1.14) -> Acharyaji settle (1.08)
  const camScale = isVertical
    ? 1.03
    : interpolate(
        sec,
        [0, t1Start - 0.3, t1Start + 0.25, t2Start - 0.3, t2Start + 0.25],
        [1.02, 1.04, 1.14, 1.13, 1.07],
        {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: Easing.bezier(0.45, 0, 0.25, 1),
        },
      );

  const originX = isVertical ? 50 : interpolate(focusSide, [0, 0.5, 1], [27, 50, 68]);
  const cropX = isVertical ? `${interpolate(focusSide, [0, 1], [24, 76])}%` : '50%';

  // Sleek Translucent Capsule slides in gently at consent chime, auto-dismisses cleanly after ~3.3s
  const bannerFrame = Math.round((t1Start + 0.35) * fps);
  const bannerExit = bannerFrame + 95;
  const bannerIn = spring({
    frame: Math.max(0, frame - bannerFrame),
    fps,
    config: SPRING_SNAPPY,
  });
  const bannerOut = interpolate(frame, [bannerExit, bannerExit + 14], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.7, 0, 0.84, 0),
  });
  const showBanner = frame >= bannerFrame && bannerOut < 0.99;
  const bannerY = interpolate(bannerIn, [0, 1], [-48, 0]) - bannerOut * 48;
  const bannerOp = Math.min(interpolate(bannerIn, [0, 0.4], [0, 1], {extrapolateRight: 'clamp'}), 1 - bannerOut);

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg, overflow: 'hidden'}}>
      {/* Gentle chime right when Ananya grants permission (after raw prayer silence) */}
      <Sequence from={bannerFrame}>
        <Audio src={staticFile('sfx/ding.wav')} volume={0.34} />
      </Sequence>

      <AbsoluteFill
        style={{
          transform: `scale(${camScale})`,
          transformOrigin: `${originX}% 38%`,
        }}
      >
        <OffthreadVideo
          src={staticFile('clips/s07.mp4')}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            objectPosition: `${cropX} 36%`,
          }}
        />
      </AbsoluteFill>

      {/* Auto-Dismissing Minimalist iOS Dynamic Capsule (no loud green neon border) */}
      {showBanner && (
        <div
          style={{
            position: 'absolute',
            top: isVertical ? 146 : 44,
            left: 0,
            right: 0,
            display: 'flex',
            justifyContent: 'center',
            transform: `translateY(${bannerY}px)`,
            opacity: bannerOp,
            zIndex: 26,
            pointerEvents: 'none',
          }}
        >
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 12,
              padding: '10px 20px',
              borderRadius: 999,
              backgroundColor: 'rgba(14, 12, 10, 0.84)',
              border: '1px solid rgba(250, 244, 236, 0.16)',
              boxShadow: '0 14px 36px rgba(0, 0, 0, 0.55)',
            }}
          >
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: '50%',
                backgroundColor: COLORS.saffronBright,
              }}
            />
            <span
              style={{
                fontFamily: FONTS.sans,
                fontWeight: 700,
                fontSize: isVertical ? 16 : 16,
                color: COLORS.cream,
                letterSpacing: '0.01em',
              }}
            >
              Prayer Sealed · Temple Custody
            </span>
            <span
              style={{
                fontFamily: FONTS.mono,
                fontSize: 12,
                color: COLORS.saffronBright,
                opacity: 0.9,
              }}
            >
              AES-256
            </span>
          </div>
        </div>
      )}

      <EditorialCaptions captions={captions} />
    </AbsoluteFill>
  );
};
