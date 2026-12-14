import React from 'react';
import {AbsoluteFill, Img, staticFile, useVideoConfig} from 'remotion';

export const CinemaPostOverlay: React.FC<{
  /** 0 = no letterbox bars, 1 = full anamorphic 2.39:1 bars (16:9 only) */
  letterboxProgress?: number;
}> = ({letterboxProgress = 0}) => {
  const {width, height} = useVideoConfig();
  const isVertical = height > width;
  const barH = isVertical ? 0 : Math.round(height * 0.112 * Math.max(0, Math.min(1, letterboxProgress)));

  return (
    <AbsoluteFill style={{pointerEvents: 'none', zIndex: 90}}>
      {/* Subtle 35mm organic monochrome film grain & edge optical vignette */}
      <Img
        src={staticFile('textures/film_grain_overlay.png')}
        style={{
          position: 'absolute',
          inset: 0,
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          opacity: 0.52,
        }}
      />

      {/* Dynamic Anamorphic 2.39:1 Letterbox Bars (reveal & finale beats only) */}
      {barH > 0 && (
        <>
          <div
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              right: 0,
              height: barH,
              backgroundColor: '#030202',
            }}
          />
          <div
            style={{
              position: 'absolute',
              bottom: 0,
              left: 0,
              right: 0,
              height: barH,
              backgroundColor: '#030202',
            }}
          />
        </>
      )}
    </AbsoluteFill>
  );
};
