import React from 'react';
import {Easing, Img, interpolate, staticFile, useCurrentFrame} from 'remotion';

export const BrushHighlight: React.FC<{
  enterFrame?: number;
  durationFrames?: number;
  variant?: 'gold' | 'crimson';
  style?: React.CSSProperties;
}> = ({enterFrame = 0, durationFrames = 14, variant = 'gold', style}) => {
  const frame = useCurrentFrame();
  const p = interpolate(frame, [enterFrame, enterFrame + durationFrames], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  if (p <= 0.01) return null;

  const src = variant === 'crimson' ? 'textures/brush_crimson.png' : 'textures/brush_gold.png';

  return (
    <Img
      src={staticFile(src)}
      style={{
        pointerEvents: 'none',
        clipPath: `inset(0 ${((1 - p) * 100).toFixed(1)}% 0 0)`,
        ...style,
      }}
    />
  );
};

export const InkCircle: React.FC<{
  enterFrame?: number;
  durationFrames?: number;
  style?: React.CSSProperties;
}> = ({enterFrame = 0, durationFrames = 16, style}) => {
  const frame = useCurrentFrame();
  const p = interpolate(frame, [enterFrame, enterFrame + durationFrames], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });

  if (p <= 0.01) return null;

  return (
    <Img
      src={staticFile('textures/ink_circle_red.png')}
      style={{
        pointerEvents: 'none',
        clipPath: `inset(0 ${((1 - p) * 100).toFixed(1)}% 0 0)`,
        ...style,
      }}
    />
  );
};
