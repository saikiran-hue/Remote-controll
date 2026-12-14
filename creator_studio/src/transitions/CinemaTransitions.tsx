import React from 'react';
import type {
  TransitionPresentation,
  TransitionPresentationComponentProps,
} from '@remotion/transitions';
import {Easing, Img, interpolate, staticFile} from 'remotion';

const smoothOut = Easing.bezier(0.16, 1, 0.3, 1);
const snapIO = Easing.bezier(0.76, 0, 0.24, 1);

const PaperSlideUpComponent: React.FC<
  TransitionPresentationComponentProps<Record<string, never>>
> = ({children, presentationDirection, presentationProgress}) => {
  const t = smoothOut(presentationProgress);

  if (presentationDirection === 'exiting') {
    return (
      <div
        style={{
          position: 'absolute',
          inset: 0,
          transform: `scale(${1 - 0.04 * t})`,
          opacity: 1 - 0.35 * t,
        }}
      >
        {children}
      </div>
    );
  }

  const yPct = (1 - t) * 100;
  const tiltDeg = (1 - t) * -1.4;

  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        transform: `translateY(${yPct}%) rotate(${tiltDeg}deg)`,
        boxShadow: '0 -28px 70px rgba(0, 0, 0, 0.55)',
      }}
    >
      {children}
    </div>
  );
};

export const paperSlideUp = (): TransitionPresentation<Record<string, never>> => ({
  component: PaperSlideUpComponent,
  props: {},
});

type OpticalBurnProps = {
  leakImage?: string;
};

const OpticalFilmBurnComponent: React.FC<
  TransitionPresentationComponentProps<OpticalBurnProps>
> = ({children, presentationDirection, presentationProgress, passedProps}) => {
  const t = snapIO(presentationProgress);
  const leakImg = passedProps.leakImage ?? 'textures/light_leak_amber.png';
  const midPeak = Math.sin(Math.PI * t);

  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden'}}>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          opacity: presentationDirection === 'exiting' ? 1 - t : t,
          transform:
            presentationDirection === 'exiting'
              ? `scale(${1 + t * 0.03})`
              : `scale(${1.03 - t * 0.03})`,
        }}
      >
        {children}
      </div>

      {presentationDirection === 'entering' && (
        <Img
          src={staticFile(leakImg)}
          style={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            opacity: midPeak * 0.92,
            transform: `translateX(${interpolate(t, [0, 1], [18, -14])}%) scale(${1.08 + midPeak * 0.14})`,
            pointerEvents: 'none',
          }}
        />
      )}
    </div>
  );
};

export const opticalFilmBurn = (
  props: OpticalBurnProps = {leakImage: 'textures/light_leak_amber.png'},
): TransitionPresentation<OpticalBurnProps> => ({
  component: OpticalFilmBurnComponent,
  props,
});

const ZoomThroughCutComponent: React.FC<
  TransitionPresentationComponentProps<Record<string, never>>
> = ({children, presentationDirection, presentationProgress}) => {
  const t = snapIO(presentationProgress);

  if (presentationDirection === 'exiting') {
    return (
      <div
        style={{
          position: 'absolute',
          inset: 0,
          transform: `scale(${1 + t * 0.28})`,
          opacity: Math.max(0, 1 - t * 1.45),
        }}
      >
        {children}
      </div>
    );
  }

  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        transform: `scale(${0.88 + 0.12 * t})`,
        opacity: t,
      }}
    >
      {children}
    </div>
  );
};

export const zoomThroughCut = (): TransitionPresentation<Record<string, never>> => ({
  component: ZoomThroughCutComponent,
  props: {},
});
