import React from 'react';
import {
  AbsoluteFill,
  Audio,
  interpolate,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {KineticPillCaptions, type WordCaption} from '../components/KineticPillCaptions';
import {SelectionCalloutPill} from '../components/SelectionCalloutPill';
import {COLORS} from '../theme';

export const Act3AcharyaLive: React.FC<{
  captions: WordCaption[];
}> = ({captions}) => {
  const frame = useCurrentFrame();
  const {durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  // Subtle Steadicam micro-push so the static tripod shot never feels dead
  const camScale = interpolate(frame, [0, durationInFrames], [1.0, 1.045], {
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg, overflow: 'hidden'}}>
      <AbsoluteFill
        style={{
          transform: `scale(${camScale})`,
          transformOrigin: isVertical ? '50% 30%' : '50% 42%',
        }}
      >
        <OffthreadVideo
          src={staticFile('clips/s06.mp4')}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            objectPosition: isVertical ? '50% 24%' : '50% 35%',
          }}
        />
      </AbsoluteFill>

      {/* Bottom dark gradient scrim for effortless caption legibility */}
      <AbsoluteFill
        style={{
          background:
            'linear-gradient(to bottom, rgba(0,0,0,0.30) 0%, transparent 25%, transparent 62%, rgba(6,4,3,0.82) 100%)',
          pointerEvents: 'none',
        }}
      />

      {/* Beat-Timed Selection-Handle Pill Callouts synced to "I listen, I remember, and I stay" */}
      <Sequence from={138}>
        <Audio src={staticFile('sfx/mouse-click.wav')} volume={0.55} />
      </Sequence>
      <Sequence from={192}>
        <Audio src={staticFile('sfx/mouse-click.wav')} volume={0.55} />
      </Sequence>
      <Sequence from={240}>
        <Audio src={staticFile('sfx/mouse-click.wav')} volume={0.55} />
      </Sequence>

      <div
        style={{
          position: 'absolute',
          top: isVertical ? 210 : 126,
          right: isVertical ? 48 : 66,
          left: isVertical ? 48 : undefined,
          display: 'flex',
          flexDirection: isVertical ? 'row' : 'column',
          flexWrap: 'wrap',
          justifyContent: isVertical ? 'center' : 'flex-start',
          alignItems: isVertical ? 'center' : 'flex-end',
          gap: isVertical ? 14 : 18,
          zIndex: 25,
        }}
      >
        {frame >= 138 && (
          <SelectionCalloutPill
            enterFrame={138}
            text="I LISTEN"
            sublabel="ZERO RUSH"
            accentColor={COLORS.saffron}
            showCursor={!isVertical}
            isVertical={isVertical}
          />
        )}
        {frame >= 192 && (
          <SelectionCalloutPill
            enterFrame={192}
            text="I REMEMBER"
            sublabel="ON-DEVICE VAULT"
            accentColor={COLORS.saffronBright}
            showCursor={!isVertical}
            isVertical={isVertical}
          />
        )}
        {frame >= 240 && (
          <SelectionCalloutPill
            enterFrame={240}
            text="I STAY"
            sublabel="24×7 PRESENCE"
            accentColor={COLORS.emerald}
            showCursor
            isVertical={isVertical}
          />
        )}
      </div>

      <KineticPillCaptions captions={captions} />
    </AbsoluteFill>
  );
};
