import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  Sequence,
  staticFile,
  useCurrentFrame,
} from 'remotion';
import {TransitionSeries, linearTiming} from '@remotion/transitions';
import timelineData from './data/timeline.json';
import {CinemaPostOverlay} from './components/CinemaPostOverlay';
import type {WordCaption} from './components/EditorialCaptions';
import {Act1DeckHook} from './scenes/Act1DeckHook';
import {Act2SplitCompare} from './scenes/Act2SplitCompare';
import {Act3AcharyaLive} from './scenes/Act3AcharyaLive';
import {Act4ConsentSpotlight} from './scenes/Act4ConsentSpotlight';
import {Act5OrbitalVault} from './scenes/Act5OrbitalVault';
import {Act6MemoryClimax} from './scenes/Act6MemoryClimax';
import {Act7SandhyaFinale} from './scenes/Act7SandhyaFinale';
import {
  opticalFilmBurn,
  paperSlideUp,
  zoomThroughCut,
} from './transitions/CinemaTransitions';
import {COLORS} from './theme';

export const HoloSpectraCreatorVideo: React.FC<{
  mode: 'full' | 'short';
}> = ({mode}) => {
  const frame = useCurrentFrame();

  const acts = mode === 'full' ? timelineData.acts16x9 : timelineData.actsShort;
  const s06Caps = timelineData.dialogue.s06.captions as WordCaption[];
  const s07Caps = timelineData.dialogue.s07.captions as WordCaption[];
  const s07Windows = timelineData.dialogue.s07.turn_windows;
  const s09Caps = timelineData.dialogue.s09.captions as WordCaption[];

  const dossierEnd = acts.act2DossierEnd;
  const silenceEnd = acts.act2SilenceEnd;

  // Compute exact timeline coordinates across varied transitions
  let s1 = 0;
  let s2 = 0;
  let s3 = 0;
  let s4 = 0;
  let s5 = 0;
  let s6 = 0;
  let s7 = 0;
  let totalDur = 0;

  if (mode === 'full') {
    const tr = timelineData.transitions16x9;
    const a16 = timelineData.acts16x9;
    s1 = 0;
    s2 = s1 + a16.act1 - tr.t12;
    s3 = s2 + a16.act2 - tr.t23;
    s4 = s3 + a16.act3 - tr.t34;
    s5 = s4 + a16.act4 - tr.t45;
    s6 = s5 + a16.act5 - tr.t56;
    s7 = s6 + a16.act6 - tr.t67;
    totalDur = s7 + a16.act7;
  } else {
    const tr = timelineData.transitionsShort;
    const aSh = timelineData.actsShort;
    s1 = 0;
    s2 = s1 + aSh.act1 - tr.t12;
    s3 = s2 + aSh.act2 - tr.t23;
    s4 = s3 + aSh.act3 - tr.t34;
    s6 = s4 + aSh.act4 - tr.t46;
    s7 = s6 + aSh.act6 - tr.t67;
    totalDur = s7 + aSh.act7;
  }

  // Movement 3 start (right as Act 2b Steadicam reveal breaks out of silence)
  const m3Start = s2 + silenceEnd;
  const m3Dur = Math.max(30, s4 - m3Start + 6);

  // Movement 4 start (only after raw acoustic silence + consent chime inside Act 4)
  const m4Start = s4 + 132;
  const m4End = mode === 'full' ? s5 + 4 : s6;
  const m4Dur = Math.max(30, m4End - m4Start);

  // Movement 6 spans Reunion Climax + Golden Finale
  const m6Start = s6 + 4;
  const m6Dur = Math.max(30, totalDur - m6Start);

  // Animated 2.39:1 anamorphic letterbox bars (only active on 16:9 reveal & finale beats)
  let letterboxProgress = 0;
  if (mode === 'full') {
    const revealBar =
      interpolate(frame, [m3Start - 2, m3Start + 14], [0, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: Easing.bezier(0.16, 1, 0.3, 1),
      }) *
      interpolate(frame, [s3 - 10, s3 + 6], [1, 0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
    const finaleBar = interpolate(frame, [s7 - 6, s7 + 12], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.bezier(0.16, 1, 0.3, 1),
    });
    letterboxProgress = Math.max(revealBar, finaleBar);
  }

  // Dynamic smooth speech-ducking envelopes per score movement
  const volM1 = (f: number) => {
    const fadeIn = interpolate(f, [0, 8], [0, 1], {extrapolateRight: 'clamp'});
    const duck = interpolate(f, [8, 16, 152, 168], [0.22, 0.115, 0.115, 0.16], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    const tail = interpolate(f, [s2 - 4, s2 + 8], [1, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    return fadeIn * duck * tail;
  };

  const volM2 = (f: number) => {
    const endF = Math.max(10, dossierEnd - 5);
    const fadeIn = interpolate(f, [0, 6], [0, 1], {extrapolateRight: 'clamp'});
    const fadeOut = interpolate(f, [endF - 10, endF], [1, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    return fadeIn * fadeOut * 0.15;
  };

  const volM3 = (f: number) => {
    const acharyaRel = s3 - m3Start;
    const fadeIn = interpolate(f, [0, 14], [0, 1], {extrapolateRight: 'clamp'});
    // Rich warm swell on visual reveal -> ducks cleanly under TTS & Acharya dialogue
    const curve =
      mode === 'full'
        ? interpolate(
            f,
            [0, 16, 110, 150, acharyaRel - 12, acharyaRel + 10],
            [0.24, 0.135, 0.135, 0.22, 0.22, 0.095],
            {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
          )
        : interpolate(f, [0, Math.max(10, acharyaRel - 8), acharyaRel + 10], [0.25, 0.23, 0.095], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
          });
    const fadeOut = interpolate(f, [m3Dur - 14, m3Dur], [1, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    return fadeIn * curve * fadeOut;
  };

  const volM4 = (f: number) => {
    const fadeIn = interpolate(f, [0, 16], [0, 1], {extrapolateRight: 'clamp'});
    const fadeOut = interpolate(f, [m4Dur - 14, m4Dur], [1, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    return fadeIn * fadeOut * 0.115;
  };

  const volM5 = (f: number) => {
    const d5 = timelineData.acts16x9.act5;
    const fadeIn = interpolate(f, [0, 10], [0, 1], {extrapolateRight: 'clamp'});
    const fadeOut = interpolate(f, [d5 - 12, d5], [1, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    return fadeIn * fadeOut * 0.13;
  };

  const volM6 = (f: number) => {
    const hookEndRel = acts.act6Hook;
    const swellRel = hookEndRel + Math.round(5.4 * 30); // right on Ananya's climax
    const finaleRel = s7 - m6Start;
    const fadeIn = interpolate(f, [0, 12], [0, 1], {extrapolateRight: 'clamp'});
    const swell = interpolate(
      f,
      [0, hookEndRel, hookEndRel + 18, swellRel, swellRel + 45, finaleRel, m6Dur - 18, m6Dur],
      [0.14, 0.12, 0.10, 0.11, 0.21, 0.18, 0.27, 0.0],
      {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
    );
    return fadeIn * swell;
  };

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg}}>
      {/* 6 Distinct Evolving Score Movements (Zero Looping Beat!) */}
      <Sequence from={0} durationInFrames={s2 + 8}>
        <Audio src={staticFile('music/m1_urgent_dawn.mp3')} volume={volM1} />
      </Sequence>

      <Sequence from={s2 + 4} durationInFrames={Math.max(10, dossierEnd - 5)}>
        <Audio src={staticFile('music/m2_dossier_mystery.mp3')} volume={volM2} />
      </Sequence>

      <Sequence from={m3Start} durationInFrames={m3Dur}>
        <Audio src={staticFile('music/m3_sacred_sanctuary.mp3')} volume={volM3} />
      </Sequence>

      <Sequence from={m4Start} durationInFrames={m4Dur}>
        <Audio src={staticFile('music/m4_intimate_vow.mp3')} volume={volM4} />
      </Sequence>

      {mode === 'full' && (
        <Sequence from={s5} durationInFrames={timelineData.acts16x9.act5}>
          <Audio src={staticFile('music/m5_vault_precision.mp3')} volume={volM5} />
        </Sequence>
      )}

      <Sequence from={m6Start} durationInFrames={m6Dur}>
        <Audio src={staticFile('music/m6_reunion_catharsis.mp3')} volume={volM6} />
      </Sequence>

      {/* Main Unpredictable Multi-Transition Sequence */}
      <TransitionSeries>
        <TransitionSeries.Sequence durationInFrames={acts.act1}>
          <Act1DeckHook />
        </TransitionSeries.Sequence>

        {/* T1->2: Crisp Archival Paper Sheet Slides Up Physically */}
        <TransitionSeries.Transition
          presentation={paperSlideUp()}
          timing={linearTiming({
            durationInFrames: mode === 'full' ? timelineData.transitions16x9.t12 : timelineData.transitionsShort.t12,
          })}
        />

        <TransitionSeries.Sequence durationInFrames={acts.act2}>
          <Act2SplitCompare
            mode={mode}
            dossierEnd={dossierEnd}
            silenceEnd={silenceEnd}
          />
        </TransitionSeries.Sequence>

        {/* T2->3: Hard Beat Cut Directly into Live Acharya (0 overlap!) */}
        <TransitionSeries.Sequence durationInFrames={acts.act3}>
          <Act3AcharyaLive captions={s06Caps} />
        </TransitionSeries.Sequence>

        {/* T3->4: Organic Kodak Amber Film-Burn Transition */}
        <TransitionSeries.Transition
          presentation={opticalFilmBurn({leakImage: 'textures/light_leak_amber.png'})}
          timing={linearTiming({
            durationInFrames: mode === 'full' ? timelineData.transitions16x9.t34 : timelineData.transitionsShort.t34,
          })}
        />

        <TransitionSeries.Sequence durationInFrames={acts.act4}>
          <Act4ConsentSpotlight captions={s07Caps} turnWindows={s07Windows} />
        </TransitionSeries.Sequence>

        {mode === 'full' && (
          <>
            {/* T4->5: Dynamic Camera Zoom-Through into Macro Hardware Enclave */}
            <TransitionSeries.Transition
              presentation={zoomThroughCut()}
              timing={linearTiming({durationInFrames: timelineData.transitions16x9.t45})}
            />
            <TransitionSeries.Sequence durationInFrames={timelineData.acts16x9.act5}>
              <Act5OrbitalVault />
            </TransitionSeries.Sequence>
          </>
        )}

        {/* T5/4->6: Direct Hard Cut into 35mm Contact Sheet Time-Scrub */}
        <TransitionSeries.Sequence durationInFrames={acts.act6}>
          <Act6MemoryClimax captions={s09Caps} hookFrames={acts.act6Hook} mode={mode} />
        </TransitionSeries.Sequence>

        {/* T6->7: Golden Sandhya Optical Film Burn into Trailer Finale */}
        <TransitionSeries.Transition
          presentation={opticalFilmBurn({leakImage: 'textures/light_leak_gold.png'})}
          timing={linearTiming({
            durationInFrames: mode === 'full' ? timelineData.transitions16x9.t67 : timelineData.transitionsShort.t67,
          })}
        />

        <TransitionSeries.Sequence durationInFrames={acts.act7}>
          <Act7SandhyaFinale />
        </TransitionSeries.Sequence>
      </TransitionSeries>

      {/* Organic 35mm Grain + Edge Vignette + Reveal/Finale Anamorphic Letterbox Bars (Zero Corner HUD!) */}
      <CinemaPostOverlay letterboxProgress={letterboxProgress} />
    </AbsoluteFill>
  );
};
