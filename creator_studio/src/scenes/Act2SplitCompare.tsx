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
import {SelectionCalloutPill} from '../components/SelectionCalloutPill';
import {COLORS, FONTS, SPRING_HERO, SPRING_SNAPPY} from '../theme';

export const Act2SplitCompare: React.FC<{
  mode?: 'full' | 'short';
  revealStartFrame?: number;
}> = ({mode = 'full', revealStartFrame = 108}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isVertical = height > width;

  const badCardEnter = spring({frame, fps, config: SPRING_SNAPPY});
  const goodCardEnter = spring({
    frame: Math.max(0, frame - (mode === 'short' ? 18 : 26)),
    fps,
    config: SPRING_HERO,
  });

  // Push hero card to dominance on reveal beat
  const heroFocus = interpolate(frame, [revealStartFrame - 8, revealStartFrame + 16], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  // Live animated counter on Sanctuary card (counts 4,820 KB -> 0.0 KB SENT TO CLOUD)
  const cloudKb = interpolate(frame, [28, 74], [4820, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  // Warning X badge stamp at beat 2 (~frame 32)
  const stampPop = spring({frame: Math.max(0, frame - 32), fps, config: SPRING_SNAPPY});
  const stampScale = interpolate(stampPop, [0, 1], [1.9, 1]);

  const cardW = isVertical ? Math.round(width * 0.84) : Math.round(width * 0.43);
  const cardH = isVertical ? Math.round(height * 0.31) : Math.round(height * 0.56);

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg, overflow: 'hidden'}}>
      {/* Narration Tracks */}
      <Sequence from={4}>
        <Audio src={staticFile('tts/tts_trust_gap.wav')} volume={1} />
      </Sequence>
      {mode === 'full' && (
        <Sequence from={revealStartFrame}>
          <Audio src={staticFile('tts/tts_reveal.wav')} volume={1} />
        </Sequence>
      )}
      <Sequence from={32}>
        <Audio src={staticFile('sfx/shutter-modern.wav')} volume={0.55} />
      </Sequence>
      {mode === 'full' && (
        <Sequence from={revealStartFrame}>
          <Audio src={staticFile('sfx/switch.wav')} volume={0.55} />
        </Sequence>
      )}

      {/* Living Blueprint + Moving Temple Backdrop */}
      <BackdropBlueprint tint={heroFocus > 0.5 ? 'saffron' : 'crimson'} />
      <AbsoluteFill style={{opacity: 0.18}}>
        <OffthreadVideo
          src={staticFile('clips/s02.mp4')}
          muted
          style={{width: '100%', height: '100%', objectFit: 'cover'}}
        />
      </AbsoluteFill>

      {/* Top Comparative Header */}
      <div
        style={{
          position: 'absolute',
          top: isVertical ? 148 : 54,
          left: 0,
          right: 0,
          textAlign: 'center',
          zIndex: 20,
        }}
      >
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: isVertical ? 16 : 18,
            letterSpacing: '0.22em',
            color: heroFocus > 0.5 ? COLORS.saffron : COLORS.crimson,
            textTransform: 'uppercase',
            marginBottom: 6,
          }}
        >
          THE PRIVACY ARCHITECTURE SHIFT
        </div>
        <div
          style={{
            fontFamily: FONTS.display,
            fontSize: isVertical ? 58 : 66,
            lineHeight: 0.98,
            color: COLORS.cream,
            letterSpacing: '0.02em',
            textTransform: 'uppercase',
          }}
        >
          PUBLIC CLOUD{' '}
          <span style={{fontFamily: FONTS.serif, fontStyle: 'italic', color: COLORS.saffron, textTransform: 'none'}}>
            vs.
          </span>{' '}
          SANCTUARY VAULT
        </div>
      </div>

      {/* Overlapping Dual Split Cards (@Creativeeditss $10 vs $199 Comparison Style) */}
      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          perspective: 1500,
          paddingTop: isVertical ? 110 : 72,
        }}
      >
        <div
          style={{
            position: 'relative',
            display: 'flex',
            flexDirection: isVertical ? 'column' : 'row',
            alignItems: 'center',
            justifyContent: 'center',
            gap: isVertical ? 26 : 0,
          }}
        >
          {/* LEFT / TOP CARD: Generic Cloud AI (Desaturated + Red Warning Reticle) */}
          <div
            style={{
              position: 'relative',
              width: cardW,
              height: cardH,
              borderRadius: 26,
              overflow: 'hidden',
              backgroundColor: '#130D0D',
              border: '2px solid rgba(239, 68, 68, 0.65)',
              boxShadow: '0 26px 65px rgba(0, 0, 0, 0.85)',
              transform: isVertical
                ? `translateX(${interpolate(heroFocus, [0, 1], [-18, -36])}px) rotateZ(-2.5deg) scale(${0.96 - heroFocus * 0.06})`
                : `translateX(${interpolate(heroFocus, [0, 1], [34, -20])}px) rotateY(9deg) rotateZ(-2deg) scale(${0.94 - heroFocus * 0.06})`,
              opacity: interpolate(badCardEnter, [0, 1], [0, 1 - heroFocus * 0.25]),
              zIndex: 1,
            }}
          >
            <Img
              src={staticFile('refs/ananya_acharya_twoshot_gray.png')}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
              }}
            />
            {/* Top-left danger badge */}
            <div
              style={{
                position: 'absolute',
                top: 18,
                left: 18,
                padding: '7px 16px',
                borderRadius: 999,
                backgroundColor: COLORS.crimson,
                fontFamily: FONTS.mono,
                fontSize: 15,
                fontWeight: 800,
                color: '#fff',
              }}
            >
              GENERIC CLOUD AI
            </div>

            {/* Center Red Reticle + Glossy X Tile */}
            <div
              style={{
                position: 'absolute',
                inset: 0,
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center',
                alignItems: 'center',
                opacity: interpolate(stampPop, [0, 0.3], [0, 1], {extrapolateRight: 'clamp'}),
                transform: `scale(${stampScale})`,
              }}
            >
              <div
                style={{
                  width: 74,
                  height: 74,
                  borderRadius: 20,
                  background: 'linear-gradient(135deg, #EF4444, #991B1B)',
                  border: '2px solid rgba(255,255,255,0.65)',
                  boxShadow: '0 0 36px rgba(239, 68, 68, 0.85)',
                  display: 'flex',
                  justifyContent: 'center',
                  alignItems: 'center',
                  fontFamily: FONTS.sans,
                  fontWeight: 900,
                  fontSize: 42,
                  color: '#fff',
                }}
              >
                ✕
              </div>
              <div
                style={{
                  marginTop: 14,
                  padding: '8px 18px',
                  borderRadius: 12,
                  backgroundColor: 'rgba(15, 6, 6, 0.88)',
                  border: '1px solid rgba(239, 68, 68, 0.5)',
                  fontFamily: FONTS.sans,
                  fontWeight: 700,
                  fontSize: isVertical ? 19 : 21,
                  color: '#FCA5A5',
                  textAlign: 'center',
                }}
              >
                Streams Faces & Prayers Externally
              </div>
            </div>
          </div>

          {/* RIGHT / BOTTOM HERO CARD: HoloSpectra Sanctuary (Live Steadicam Video + Counter) */}
          <div
            style={{
              position: 'relative',
              width: cardW,
              height: cardH,
              borderRadius: 28,
              overflow: 'hidden',
              backgroundColor: '#120C08',
              border: `2.5px solid ${COLORS.saffron}`,
              boxShadow: `0 32px 95px rgba(0, 0, 0, 0.92), 0 0 ${28 + heroFocus * 28}px rgba(245, 158, 11, 0.42)`,
              transform: isVertical
                ? `translateX(${interpolate(heroFocus, [0, 1], [18, 0])}px) scale(${0.96 + goodCardEnter * 0.04 + heroFocus * 0.04})`
                : `translateX(${interpolate(heroFocus, [0, 1], [-28, -52])}px) rotateY(${interpolate(heroFocus, [0, 1], [-7, -2])}deg) scale(${0.96 + heroFocus * 0.08})`,
              opacity: interpolate(goodCardEnter, [0, 0.4], [0, 1], {extrapolateRight: 'clamp'}),
              zIndex: 5,
            }}
          >
            <OffthreadVideo
              src={staticFile('clips/s05.mp4')}
              muted
              style={{width: '100%', height: '100%', objectFit: 'cover'}}
            />
            <div
              style={{
                position: 'absolute',
                inset: 0,
                background: 'linear-gradient(to top, rgba(8,5,4,0.88) 0%, transparent 52%)',
              }}
            />
            {/* Top-left bright pill */}
            <div
              style={{
                position: 'absolute',
                top: 18,
                left: 18,
                padding: '7px 16px',
                borderRadius: 999,
                backgroundColor: COLORS.saffron,
                fontFamily: FONTS.mono,
                fontSize: 15,
                fontWeight: 800,
                color: '#190E02',
                boxShadow: `0 0 22px rgba(245,158,11,0.7)`,
              }}
            >
              HOLOSPECTRA SANCTUARY
            </div>

            {/* Top-right live telemetry counter */}
            <div
              style={{
                position: 'absolute',
                top: 18,
                right: 18,
                padding: '7px 14px',
                borderRadius: 12,
                backgroundColor: 'rgba(6, 28, 20, 0.88)',
                border: '1px solid rgba(16, 185, 129, 0.55)',
                fontFamily: FONTS.mono,
                fontSize: 14,
                fontWeight: 700,
                color: '#6EE7B7',
                fontVariantNumeric: 'tabular-nums',
              }}
            >
              {`CLOUD SENT: ${cloudKb < 1 ? '0.0 KB' : `${Math.round(cloudKb)} KB`}`}
            </div>

            {/* Bottom callout caption inside hero card */}
            <div
              style={{
                position: 'absolute',
                bottom: 20,
                left: 22,
                right: 22,
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'flex-end',
                gap: 12,
              }}
            >
              <div>
                <div
                  style={{
                    fontFamily: FONTS.display,
                    fontSize: isVertical ? 34 : 38,
                    lineHeight: 1.0,
                    color: COLORS.cream,
                    letterSpacing: '0.02em',
                  }}
                >
                  ENTIRELY INSIDE TEMPLE WALLS
                </div>
                <div
                  style={{
                    marginTop: 4,
                    fontFamily: FONTS.sans,
                    fontSize: isVertical ? 16 : 17,
                    color: COLORS.muted,
                  }}
                >
                  Photorealistic Acharya · 100% Air-Gapped Custody
                </div>
              </div>
            </div>
          </div>
        </div>
      </AbsoluteFill>

      {/* Bottom Beat Callout Selection Pill */}
      {frame >= 64 && (
        <div
          style={{
            position: 'absolute',
            bottom: isVertical ? 175 : 54,
            left: 0,
            right: 0,
            display: 'flex',
            justifyContent: 'center',
            zIndex: 25,
          }}
        >
          <SelectionCalloutPill
            enterFrame={64}
            text="0.0 KB LEAVES THE SHRINE"
            sublabel="SOVEREIGN EDGE APPLIANCE"
            accentColor={COLORS.emerald}
            isVertical={isVertical}
          />
        </div>
      )}
    </AbsoluteFill>
  );
};
