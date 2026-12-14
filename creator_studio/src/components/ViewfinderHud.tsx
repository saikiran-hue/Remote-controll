import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {COLORS, FONTS} from '../theme';

export const ViewfinderHud: React.FC<{
  label?: string;
  accentColor?: string;
  showWatermark?: boolean;
}> = ({label = 'VARA-1 // ON-DEVICE VAULT', accentColor = COLORS.saffron, showWatermark = true}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isVertical = height > width;

  const padX = isVertical ? 44 : 46;
  const padTop = isVertical ? 116 : 36;
  const padBot = isVertical ? 108 : 34;

  const totalMs = Math.floor((frame / fps) * 1000);
  const mins = String(Math.floor(totalMs / 60000)).padStart(2, '0');
  const secs = String(Math.floor((totalMs % 60000) / 1000)).padStart(2, '0');
  const millis = String(totalMs % 1000).padStart(3, '0');

  const recBlink = Math.sin((frame / fps) * Math.PI * 2.5) > -0.35 ? 1 : 0.25;
  const bracketSize = isVertical ? 26 : 30;
  const bracketStroke = 'rgba(250, 244, 236, 0.34)';

  const cornerBase: React.CSSProperties = {
    position: 'absolute',
    width: bracketSize,
    height: bracketSize,
    pointerEvents: 'none',
  };

  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {/* 4 Viewfinder Corner Brackets */}
      <div
        style={{
          ...cornerBase,
          top: padTop,
          left: padX,
          borderTop: `2px solid ${bracketStroke}`,
          borderLeft: `2px solid ${bracketStroke}`,
        }}
      />
      <div
        style={{
          ...cornerBase,
          top: padTop,
          right: padX,
          borderTop: `2px solid ${bracketStroke}`,
          borderRight: `2px solid ${bracketStroke}`,
        }}
      />
      <div
        style={{
          ...cornerBase,
          bottom: padBot,
          left: padX,
          borderBottom: `2px solid ${bracketStroke}`,
          borderLeft: `2px solid ${bracketStroke}`,
        }}
      />
      <div
        style={{
          ...cornerBase,
          bottom: padBot,
          right: padX,
          borderBottom: `2px solid ${bracketStroke}`,
          borderRight: `2px solid ${bracketStroke}`,
        }}
      />

      {/* Top-left REC + sovereign indicator pill */}
      <div
        style={{
          position: 'absolute',
          top: padTop + 12,
          left: padX + 16,
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          padding: '6px 14px',
          borderRadius: 999,
          background: 'linear-gradient(145deg, rgba(20, 14, 10, 0.90), rgba(10, 7, 5, 0.94))',
          border: '1px solid rgba(255,255,255,0.14)',
          fontFamily: FONTS.mono,
          fontSize: isVertical ? 14 : 15,
          letterSpacing: '0.10em',
          color: COLORS.cream,
        }}
      >
        <span
          style={{
            width: 9,
            height: 9,
            borderRadius: '50%',
            backgroundColor: '#EF4444',
            boxShadow: '0 0 10px #EF4444',
            opacity: recBlink,
          }}
        />
        <span style={{fontWeight: 700, color: '#FCA5A5'}}>REC</span>
        <span style={{opacity: 0.4}}>|</span>
        <span style={{color: accentColor, fontWeight: 600}}>{label}</span>
      </div>

      {/* Top-right resolution & live frame telemetry */}
      <div
        style={{
          position: 'absolute',
          top: padTop + 12,
          right: padX + 16,
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          padding: '6px 14px',
          borderRadius: 999,
          background: 'linear-gradient(145deg, rgba(20, 14, 10, 0.90), rgba(10, 7, 5, 0.94))',
          border: '1px solid rgba(255,255,255,0.14)',
          fontFamily: FONTS.mono,
          fontSize: isVertical ? 13 : 14,
          color: COLORS.muted,
          fontVariantNumeric: 'tabular-nums',
        }}
      >
        <span style={{color: COLORS.cream, fontWeight: 700}}>4K UHD</span>
        <span style={{opacity: 0.4}}>·</span>
        <span>{`${mins}:${secs}:${millis}`}</span>
      </div>

      {showWatermark && (
        <div
          style={{
            position: 'absolute',
            bottom: padBot + 10,
            right: padX + 16,
            fontFamily: FONTS.mono,
            fontSize: 12,
            letterSpacing: '0.18em',
            color: 'rgba(250, 244, 236, 0.36)',
            textTransform: 'uppercase',
          }}
        >
          HOLOSPECTRA SANCTUARY · KASHI
        </div>
      )}
    </AbsoluteFill>
  );
};
