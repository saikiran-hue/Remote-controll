import React from 'react';
import {Composition} from 'remotion';
import timelineData from './data/timeline.json';
import {HoloSpectraCreatorVideo} from './HoloSpectraCreatorVideo';

const a16 = timelineData.acts16x9;
const t16 = timelineData.transitions16x9;
const duration16x9 =
  a16.act1 +
  a16.act2 +
  a16.act3 +
  a16.act4 +
  a16.act5 +
  a16.act6 +
  a16.act7 -
  (t16.t12 + t16.t23 + t16.t34 + t16.t45 + t16.t56 + t16.t67);

const aShort = timelineData.actsShort;
const tShort = timelineData.transitionsShort;
const durationShort =
  aShort.act1 +
  aShort.act2 +
  aShort.act3 +
  aShort.act4 +
  aShort.act6 +
  aShort.act7 -
  (tShort.t12 + tShort.t23 + tShort.t34 + tShort.t46 + tShort.t67);

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="HoloSpectraCreator16x9"
        component={HoloSpectraCreatorVideo}
        durationInFrames={duration16x9}
        fps={timelineData.fps}
        width={1920}
        height={1080}
        defaultProps={{mode: 'full' as const}}
      />
      <Composition
        id="HoloSpectraShort9x16"
        component={HoloSpectraCreatorVideo}
        durationInFrames={durationShort}
        fps={timelineData.fps}
        width={1080}
        height={1920}
        defaultProps={{mode: 'short' as const}}
      />
    </>
  );
};
