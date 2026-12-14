import React from 'react';
import {Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {COLORS, FONTS, SPRING_SNAPPY} from '../theme';

export const SelectionCalloutPill: React.FC<{
  text: string;
  sublabel?: string;
  enterFrame?: number;
  accentColor?: string;
  showCursor?: boolean;
  isVertical?: boolean;
}> = ({
  text,
  sublabel,
  enterFrame = 0,
  accentColor = COLORS.saffron,
  showCursor = true,
  isVertical = false,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const localF = Math.max(0, frame - enterFrame);

  const pop = spring({
    frame: localF,
    fps,
    config: SPRING_SNAPPY,
  });

  // Subtle click micro-dip right after pill lands (~12 frames after enter)
  const clickDip = interpolate(localF, [10, 14, 19], [1, 0.93, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const opacity = interpolate(frame, [enterFrame, enterFrame + 6], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const cursorX = interpolate(localF, [0, 11], [58, -6], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  const cursorY = interpolate(localF, [0, 11], [44, 4], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  const cursorOp = interpolate(localF, [0, 4, 24, 34], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const handleSize = 8;
  const handleStyle: React.CSSProperties = {
    position: 'absolute',
    width: handleSize,
    height: handleSize,
    backgroundColor: '#FFFFFF',
    border: `1.5px solid ${accentColor}`,
    boxShadow: `0 0 8px ${accentColor}`,
  };

  return (
    <div
      style={{
        position: 'relative',
        display: 'inline-flex',
        flexDirection: 'column',
        alignItems: 'flex-start',
        padding: isVertical ? '12px 22px' : '13px 26px',
        background: `linear-gradient(135deg, rgba(245, 158, 11, 0.30) 0%, rgba(18, 12, 9, 0.95) 62%)`,
        border: '1.5px solid rgba(255, 255, 255, 0.72)',
        boxShadow: `0 14px 36px rgba(0, 0, 0, 0.55), 0 0 24px rgba(245, 158, 11, 0.26)`,
        opacity,
        scale: String((0.72 + 0.28 * pop) * clickDip),
        translate: `0px ${interpolate(pop, [0, 1], [18, 0])}px`,
      }}
    >
      {/* 4 After Effects / Figma corner selection handles */}
      <span style={{...handleStyle, top: -handleSize / 2, left: -handleSize / 2}} />
      <span style={{...handleStyle, top: -handleSize / 2, right: -handleSize / 2}} />
      <span style={{...handleStyle, bottom: -handleSize / 2, left: -handleSize / 2}} />
      <span style={{...handleStyle, bottom: -handleSize / 2, right: -handleSize / 2}} />

      <div
        style={{
          fontFamily: FONTS.sans,
          fontWeight: 800,
          fontSize: isVertical ? 22 : 24,
          letterSpacing: '0.06em',
          textTransform: 'uppercase',
          color: COLORS.cream,
          textShadow: `0 0 18px ${accentColor}`,
          whiteSpace: 'nowrap',
        }}
      >
        {text}
      </div>
      {sublabel && (
        <div
          style={{
            marginTop: 2,
            fontFamily: FONTS.mono,
            fontSize: isVertical ? 13 : 14,
            letterSpacing: '0.08em',
            color: accentColor,
            textTransform: 'uppercase',
            whiteSpace: 'nowrap',
          }}
        >
          {sublabel}
        </div>
      )}

      {/* Animated pointer cursor clicking the selection box */}
      {showCursor && (
        <svg
          width={28}
          height={28}
          viewBox="0 0 24 24"
          style={{
            position: 'absolute',
            right: -12,
            bottom: -14,
            opacity: cursorOp,
            translate: `${cursorX}px ${cursorY}px`,
          }}
        >
          <path
            d="M4 2L20 11.5L12.2 13.8L9.5 21.5L4 2Z"
            fill="#FFFFFF"
            stroke="#080504"
            strokeWidth="1.6"
            strokeLinejoin="round"
          />
        </svg>
      )}
    </div>
  );
};
