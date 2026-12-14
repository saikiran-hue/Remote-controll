import React from 'react';
import type {
  TransitionPresentation,
  TransitionPresentationComponentProps,
} from '@remotion/transitions';
import {Easing} from 'remotion';

type WhipProps = {
  direction: 'from-right' | 'from-left';
  flareColor?: string;
};

const whipEase = Easing.bezier(0.76, 0, 0.24, 1);

const WhipBlurComponent: React.FC<TransitionPresentationComponentProps<WhipProps>> = ({
  children,
  presentationDirection,
  presentationProgress,
  passedProps,
}) => {
  const dir = passedProps.direction === 'from-left' ? -1 : 1;
  const flareColor = passedProps.flareColor ?? '#F59E0B';
  const t = whipEase(presentationProgress);

  // Horizontal velocity stretch peaking cleanly at mid-whip without software Gaussian blur
  const midPeak = Math.sin(Math.PI * t);
  const stretchX = 1 + midPeak * 0.26;

  const shiftPct =
    presentationDirection === 'exiting' ? -dir * t * 100 : dir * (1 - t) * 100;

  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden'}}>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          transform: `translateX(${shiftPct}%) scaleX(${stretchX})`,
        }}
      >
        {children}
      </div>

      {/* Golden shutter-angle light streak sweeping across cut boundary */}
      {presentationDirection === 'entering' && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            pointerEvents: 'none',
            background: `linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.18) 38%, ${flareColor} 50%, rgba(255,255,255,0.18) 62%, transparent 100%)`,
            opacity: midPeak * 0.52,
            transform: `translateX(${(0.5 - t) * 140 * dir}%)`,
          }}
        />
      )}
    </div>
  );
};

export const whipBlur = (props: WhipProps = {direction: 'from-right'}): TransitionPresentation<WhipProps> => {
  return {
    component: WhipBlurComponent,
    props,
  };
};
