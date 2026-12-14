import React from 'react';
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  OffthreadVideo,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {COLORS, FONTS, SPRING_HERO} from '../theme';

export const DepthSandwichHero: React.FC<{
  bgRefImage?: string;
  bgVideo?: string;
  fgCutoutImage: string;
  topLine: string;
  bottomLine: string;
  accentColor?: string;
  eyebrow?: string;
  objectPosition?: string;
}> = ({
  bgRefImage,
  bgVideo,
  fgCutoutImage,
  topLine,
  bottomLine,
  accentColor = COLORS.saffron,
  eyebrow,
  objectPosition = '50% 35%',
}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  const progress = Math.min(1, frame / Math.max(1, durationInFrames - 1));
  const bgScale = interpolate(progress, [0, 1], [1.0, 1.055]);
  const fgScale = interpolate(progress, [0, 1], [1.0, 1.075]);

  const titleEnter = spring({
    frame: Math.max(0, frame - 4),
    fps,
    config: SPRING_HERO,
  });

  const textY = interpolate(titleEnter, [0, 1], [44, 0]);
  const textOpacity = interpolate(frame, [2, 12], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const topFontSize = isVertical ? 92 : 132;
  const botFontSize = isVertical ? 102 : 148;
  const bottomHex = accentColor === COLORS.saffron ? COLORS.saffronBright : accentColor;

  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: COLORS.bg}}>
      {/* LAYER 1: Background video or plate pushing smoothly */}
      <AbsoluteFill
        style={{
          transform: `scale(${bgScale})`,
          transformOrigin: '50% 55%',
        }}
      >
        {bgVideo ? (
          <OffthreadVideo
            src={staticFile(bgVideo)}
            muted
            style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition}}
          />
        ) : bgRefImage ? (
          <Img
            src={staticFile(bgRefImage)}
            style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition}}
          />
        ) : null}
      </AbsoluteFill>

      {/* Atmospheric behind-subject radial vignette to boost typography separation */}
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(ellipse at 50% 38%, rgba(8,5,4,0.40) 0%, rgba(8,5,4,0.76) 72%, rgba(4,2,2,0.94) 100%)',
        }}
      />

      {/* LAYER 2: Giant Dual-Color Condensed Display Text MASKED BEHIND Foreground Subject */}
      <AbsoluteFill
        style={{
          justifyContent: 'flex-start',
          alignItems: 'center',
          paddingTop: isVertical ? Math.round(height * 0.19) : Math.round(height * 0.135),
          opacity: textOpacity,
          transform: `translateY(${textY}px) scale(${0.93 + 0.07 * titleEnter})`,
          pointerEvents: 'none',
        }}
      >
        <div
          style={{
            fontFamily: FONTS.display,
            fontSize: topFontSize,
            lineHeight: 0.94,
            letterSpacing: '0.02em',
            textTransform: 'uppercase',
            color: COLORS.cream,
            textAlign: 'center',
            textShadow: '0 8px 30px rgba(0, 0, 0, 0.90)',
            maxWidth: isVertical ? '92%' : '88%',
          }}
        >
          {topLine}
        </div>
        <div
          style={{
            marginTop: isVertical ? 6 : 4,
            fontFamily: FONTS.display,
            fontSize: botFontSize,
            lineHeight: 0.94,
            letterSpacing: '0.025em',
            textTransform: 'uppercase',
            color: bottomHex,
            textAlign: 'center',
            textShadow: '0 6px 24px rgba(0, 0, 0, 0.92), 0 0 26px rgba(245, 158, 11, 0.55)',
            maxWidth: isVertical ? '94%' : '90%',
          }}
        >
          {bottomLine}
        </div>
      </AbsoluteFill>

      {/* LAYER 3: Rotoscoped Foreground Subject Cutout overlapping lower edge of display headline */}
      <AbsoluteFill
        style={{
          transform: isVertical
            ? `scale(${fgScale})`
            : `translateY(8%) scale(${fgScale})`,
          transformOrigin: isVertical ? '50% 85%' : '50% 72%',
          pointerEvents: 'none',
        }}
      >
        {isVertical ? (
          <Img
            src={staticFile(fgCutoutImage)}
            style={{
              position: 'absolute',
              bottom: 0,
              left: '-18%',
              width: '136%',
              height: '72%',
              objectFit: 'contain',
              objectPosition: '50% 100%',
            }}
          />
        ) : (
          <Img
            src={staticFile(fgCutoutImage)}
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              objectPosition,
            }}
          />
        )}
      </AbsoluteFill>

      {/* Top Eyebrow Pill Floating Clean ABOVE Cutout */}
      {eyebrow && (
        <div
          style={{
            position: 'absolute',
            top: isVertical ? Math.round(height * 0.14) : 84,
            left: 0,
            right: 0,
            display: 'flex',
            justifyContent: 'center',
            opacity: textOpacity,
            zIndex: 25,
            pointerEvents: 'none',
          }}
        >
          <div
            style={{
              padding: '6px 18px',
              borderRadius: 999,
              background: 'linear-gradient(145deg, rgba(22, 15, 11, 0.93), rgba(12, 8, 6, 0.96))',
              border: '1px solid rgba(245, 158, 11, 0.45)',
              boxShadow: '0 10px 26px rgba(0,0,0,0.55)',
              fontFamily: FONTS.mono,
              fontSize: isVertical ? 15 : 16,
              fontWeight: 700,
              letterSpacing: '0.22em',
              color: bottomHex,
              textTransform: 'uppercase',
            }}
          >
            {eyebrow}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};
