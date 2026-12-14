import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {TransitionSeries, linearTiming} from '@remotion/transitions';
import timelineData from './data/timeline.json';
import {ViewfinderHud} from './components/ViewfinderHud';
import type {WordCaption} from './components/KineticPillCaptions';
import {Act1DeckHook} from './scenes/Act1DeckHook';
import {Act2SplitCompare} from './scenes/Act2SplitCompare';
import {Act3AcharyaLive} from './scenes/Act3AcharyaLive';
import {Act4ConsentSpotlight} from './scenes/Act4ConsentSpotlight';
import {Act5OrbitalVault} from './scenes/Act5OrbitalVault';
import {Act6MemoryClimax} from './scenes/Act6MemoryClimax';
import {Act7SandhyaFinale} from './scenes/Act7SandhyaFinale';
import {whipBlur} from './transitions/WhipBlurPresentation';
import {COLORS} from './theme';

export const HoloSpectraCreatorVideo: React.FC<{
  mode: 'full' | 'short';
}> = ({mode}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const tf = timelineData.transitionFrames;
  const acts = mode === 'full' ? timelineData.acts16x9 : timelineData.actsShort;
  const s06Caps = timelineData.dialogue.s06.captions as WordCaption[];
  const s07Caps = timelineData.dialogue.s07.captions as WordCaption[];
  const s07Windows = timelineData.dialogue.s07.turn_windows;
  const s09Caps = timelineData.dialogue.s09.captions as WordCaption[];

  const actDurations =
    mode === 'full'
      ? [acts.act1, acts.act2, acts.act3, acts.act4, (acts as typeof timelineData.acts16x9).act5, acts.act6, acts.act7]
      : [acts.act1, acts.act2, acts.act3, acts.act4, acts.act6, acts.act7];

  const actLabels =
    mode === 'full'
      ? [
          'ACT 01 // DAWN AT KASHI',
          'ACT 02 // PRIVACY SHIFT',
          'ACT 03 // LIVE ACHARYA',
          'ACT 04 // CONSENT SEALED',
          'ACT 05 // AIR-GAPPED VAULT',
          'ACT 06 // 14-DAY MEMORY',
          'ACT 07 // TRADITION REMEMBERED',
        ]
      : [
          '01 // DAWN AT KASHI',
          '02 // CLOUD VS SANCTUARY',
          '03 // LIVE ACHARYA',
          '04 // CONSENT SEALED',
          '05 // DAY 14 MEMORY',
          '06 // SOVEREIGN FINALE',
        ];

  // Calculate exact start frame of each transition cut
  const cutStarts: number[] = [];
  const actStarts: number[] = [0];
  let cursor = 0;
  for (let i = 0; i < actDurations.length - 1; i++) {
    cursor += actDurations[i] - tf;
    cutStarts.push(cursor);
    actStarts.push(cursor);
  }

  let currentActLabel = actLabels[0];
  for (let i = 0; i < actStarts.length; i++) {
    if (frame >= actStarts[i]) {
      currentActLabel = actLabels[i];
    }
  }

  // Smooth speech-ducked 120 BPM beat bed volume envelope (swells cleanly across transitions & hook)
  const computeBeatVolume = (f: number): number => {
    const introBoost = Math.max(0, 1 - f / (fps * 1.9)) * 0.16;
    const peakBoost = cutStarts.reduce((best, cs) => {
      const dist = f - (cs + tf * 0.5);
      const bump = Math.exp(-(dist * dist) / 160) * 0.18;
      return Math.max(best, bump);
    }, 0);
    return Math.min(0.28, 0.068 + introBoost + peakBoost);
  };

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg}}>
      {/* Global 120 BPM Beat Bed (speech-ducked dynamically) */}
      <Audio
        src={staticFile('sfx/beat_bed_120bpm.wav')}
        volume={computeBeatVolume}
        loop
      />

      {/* Pre-transition Riser Swells & Cut Impacts synced to every whip boundary */}
      {cutStarts.map((cs, idx) => (
        <React.Fragment key={idx}>
          <Sequence from={Math.max(0, cs - 22)}>
            <Audio src={staticFile('sfx/riser_swell.wav')} volume={0.26} />
          </Sequence>
          <Sequence from={cs}>
            <Audio src={staticFile('sfx/whip.wav')} volume={0.58} />
          </Sequence>
          <Sequence from={cs + 4}>
            <Audio src={staticFile('sfx/sub_impact.wav')} volume={0.44} />
          </Sequence>
        </React.Fragment>
      ))}

      {/* Main 7-Act (or 6-Act Short) Transition Timeline */}
      <TransitionSeries>
        <TransitionSeries.Sequence durationInFrames={acts.act1}>
          <Act1DeckHook />
        </TransitionSeries.Sequence>

        <TransitionSeries.Transition
          presentation={whipBlur({direction: 'from-right', flareColor: COLORS.saffron})}
          timing={linearTiming({durationInFrames: tf})}
        />

        <TransitionSeries.Sequence durationInFrames={acts.act2}>
          <Act2SplitCompare mode={mode} revealStartFrame={mode === 'full' ? 112 : 76} />
        </TransitionSeries.Sequence>

        <TransitionSeries.Transition
          presentation={whipBlur({direction: 'from-left', flareColor: COLORS.saffron})}
          timing={linearTiming({durationInFrames: tf})}
        />

        <TransitionSeries.Sequence durationInFrames={acts.act3}>
          <Act3AcharyaLive captions={s06Caps} />
        </TransitionSeries.Sequence>

        <TransitionSeries.Transition
          presentation={whipBlur({direction: 'from-right', flareColor: COLORS.emerald})}
          timing={linearTiming({durationInFrames: tf})}
        />

        <TransitionSeries.Sequence durationInFrames={acts.act4}>
          <Act4ConsentSpotlight captions={s07Caps} turnWindows={s07Windows} />
        </TransitionSeries.Sequence>

        {mode === 'full' && (
          <>
            <TransitionSeries.Transition
              presentation={whipBlur({direction: 'from-left', flareColor: COLORS.emerald})}
              timing={linearTiming({durationInFrames: tf})}
            />
            <TransitionSeries.Sequence durationInFrames={(acts as typeof timelineData.acts16x9).act5}>
              <Act5OrbitalVault />
            </TransitionSeries.Sequence>
          </>
        )}

        <TransitionSeries.Transition
          presentation={whipBlur({direction: 'from-right', flareColor: COLORS.saffronBright})}
          timing={linearTiming({durationInFrames: tf})}
        />

        <TransitionSeries.Sequence durationInFrames={acts.act6}>
          <Act6MemoryClimax captions={s09Caps} hookFrames={acts.act6Hook} mode={mode} />
        </TransitionSeries.Sequence>

        <TransitionSeries.Transition
          presentation={whipBlur({direction: 'from-left', flareColor: COLORS.saffron})}
          timing={linearTiming({durationInFrames: tf})}
        />

        <TransitionSeries.Sequence durationInFrames={acts.act7}>
          <Act7SandhyaFinale />
        </TransitionSeries.Sequence>
      </TransitionSeries>

      {/* Persistent Minimalist Viewfinder HUD (never resets across cuts) */}
      <ViewfinderHud label={currentActLabel} />
    </AbsoluteFill>
  );
};
