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
import {KineticPillCaptions, type WordCaption} from '../components/KineticPillCaptions';
import {COLORS, FONTS, SPRING_SNAPPY} from '../theme';

export const Act4ConsentSpotlight: React.FC<{
  captions: WordCaption[];
  turnWindows: Array<{turn_index: number; start_sec: number; end_sec: number}>;
}> = ({captions, turnWindows}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;
  const sec = frame / fps;

  const t1Start = turnWindows[1]?.start_sec ?? 4.01;
  const t2Start = turnWindows[2]?.start_sec ?? 8.2;

  // Pan focus cleanly between Ananya (left) and Acharyaji (right), especially helpful on 9:16
  const focusSide = interpolate(
    sec,
    [t1Start - 0.35, t1Start + 0.15, t2Start - 0.35, t2Start + 0.15],
    [1, 0, 0, 1],
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.bezier(0.65, 0, 0.35, 1),
    },
  );

  // Subtle spotlight X coordinate in viewport %
  const spotX = interpolate(focusSide, [0, 1], [31, 69]);
  const spotY = 44;

  // On vertical 9:16, track the active speaker gently in X crop
  const cropX = isVertical ? `${interpolate(focusSide, [0, 1], [24, 76])}%` : '50%';
  const camScale = interpolate(frame, [0, durationInFrames], [1.0, 1.04], {
    extrapolateRight: 'clamp',
  });

  // iOS Frosted Consent Banner when Ananya grants permission (t1Start + 0.5s)
  const bannerFrame = Math.round((t1Start + 0.4) * fps);
  const bannerSpring = spring({
    frame: Math.max(0, frame - bannerFrame),
    fps,
    config: SPRING_SNAPPY,
  });
  const bannerVis = frame >= bannerFrame;
  const bannerY = interpolate(bannerSpring, [0, 1], [-90, 0]);

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg, overflow: 'hidden'}}>
      {/* Spotlight lock click + Consent chime SFX */}
      <Sequence from={Math.max(0, Math.round((t1Start - 0.1) * fps))}>
        <Audio src={staticFile('sfx/shutter-modern.wav')} volume={0.5} />
      </Sequence>
      <Sequence from={bannerFrame}>
        <Audio src={staticFile('sfx/ding.wav')} volume={0.65} />
      </Sequence>

      <AbsoluteFill
        style={{
          transform: `scale(${camScale})`,
          transformOrigin: '50% 45%',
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

      {/* Dynamic radial spotlight vignette following active speaker */}
      <AbsoluteFill
        style={{
          background: isVertical
            ? 'radial-gradient(circle at 50% 44%, transparent 32%, rgba(6,4,3,0.62) 78%)'
            : `radial-gradient(circle at ${spotX}% ${spotY}%, transparent 22%, rgba(6, 4, 3, 0.58) 68%)`,
          pointerEvents: 'none',
        }}
      />

      {/* Glowing Corner-Bracket Focus Reticle around Ananya/Acharyaji */}
      {!isVertical && (
        <div
          style={{
            position: 'absolute',
            left: `${spotX}%`,
            top: `${spotY}%`,
            width: 310,
            height: 360,
            transform: 'translate(-50%, -50%)',
            pointerEvents: 'none',
          }}
        >
          {[
            {top: 0, left: 0, borderTop: `3px solid ${COLORS.saffron}`, borderLeft: `3px solid ${COLORS.saffron}`},
            {top: 0, right: 0, borderTop: `3px solid ${COLORS.saffron}`, borderRight: `3px solid ${COLORS.saffron}`},
            {bottom: 0, left: 0, borderBottom: `3px solid ${COLORS.saffron}`, borderLeft: `3px solid ${COLORS.saffron}`},
            {bottom: 0, right: 0, borderBottom: `3px solid ${COLORS.saffron}`, borderRight: `3px solid ${COLORS.saffron}`},
          ].map((st, idx) => (
            <span
              key={idx}
              style={{
                position: 'absolute',
                width: 26,
                height: 26,
                borderRadius: 4,
                boxShadow: `0 0 12px ${COLORS.saffron}`,
                ...st,
              }}
            />
          ))}
        </div>
      )}

      {/* iOS-Style Frosted Consent Notification Banner */}
      {bannerVis && (
        <div
          style={{
            position: 'absolute',
            top: isVertical ? 196 : 108,
            left: 0,
            right: 0,
            display: 'flex',
            justifyContent: 'center',
            transform: `translateY(${bannerY}px)`,
            opacity: interpolate(bannerSpring, [0, 0.4], [0, 1], {extrapolateRight: 'clamp'}),
            zIndex: 25,
            pointerEvents: 'none',
          }}
        >
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 16,
              padding: isVertical ? '14px 22px' : '14px 26px',
              borderRadius: 20,
              background: 'linear-gradient(145deg, rgba(12, 32, 24, 0.95), rgba(7, 19, 15, 0.97))',
              border: '1.5px solid rgba(16, 185, 129, 0.65)',
              boxShadow: '0 18px 46px rgba(0, 0, 0, 0.72), 0 0 28px rgba(16, 185, 129, 0.28)',
            }}
          >
            <div
              style={{
                width: 36,
                height: 36,
                borderRadius: '50%',
                backgroundColor: COLORS.emerald,
                display: 'flex',
                justifyContent: 'center',
                alignItems: 'center',
                fontFamily: FONTS.sans,
                fontWeight: 900,
                fontSize: 20,
                color: '#042217',
              }}
            >
              ✓
            </div>
            <div>
              <div
                style={{
                  fontFamily: FONTS.sans,
                  fontWeight: 800,
                  fontSize: isVertical ? 18 : 19,
                  color: COLORS.cream,
                  letterSpacing: '0.02em',
                }}
              >
                CONSENT GRANTED · PRAYER SEALED
              </div>
              <div
                style={{
                  fontFamily: FONTS.mono,
                  fontSize: isVertical ? 13 : 14,
                  color: '#6EE7B7',
                }}
              >
                AES-256 Encrypted · Stored On-Device Only
              </div>
            </div>
          </div>
        </div>
      )}

      <KineticPillCaptions captions={captions} accentColor={COLORS.saffron} />
    </AbsoluteFill>
  );
};
