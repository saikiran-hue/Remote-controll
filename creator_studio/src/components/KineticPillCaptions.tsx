import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {COLORS, FONTS, SPRING_SNAPPY} from '../theme';

export type WordCaption = {
  text: string;
  display: string;
  highlight?: boolean;
  speaker?: string;
  turnIndex: number;
  startMs: number;
  endMs: number;
  timestampMs?: number | null;
  confidence?: number | null;
  pageBreakAfter?: boolean;
  toast?: {
    icon?: string;
    title: string;
    subtitle?: string;
  } | null;
};

export const KineticPillCaptions: React.FC<{
  captions: WordCaption[];
  bottomOffsetPx?: number;
  maxWidthPct?: number;
  accentColor?: string;
}> = ({
  captions,
  bottomOffsetPx,
  maxWidthPct,
  accentColor = COLORS.saffron,
}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isVertical = height > width;
  const currentMs = (frame / fps) * 1000;

  // Find active turn words based on timeline position (with small 260ms linger after turn ends)
  const turnIndices = Array.from(new Set(captions.map((c) => c.turnIndex)));
  let activeTurnIdx = -1;
  for (const tidx of turnIndices) {
    const words = captions.filter((c) => c.turnIndex === tidx);
    if (!words.length) continue;
    const tStart = words[0].startMs - 80;
    const tEnd = words[words.length - 1].endMs + 280;
    if (currentMs >= tStart && currentMs <= tEnd) {
      activeTurnIdx = tidx;
      break;
    }
  }

  if (activeTurnIdx < 0) return null;

  const activeWords = captions.filter((c) => c.turnIndex === activeTurnIdx);
  const speaker = activeWords[0]?.speaker ?? '';
  const turnStartFrame = Math.max(0, Math.round(((activeWords[0].startMs - 60) / 1000) * fps));
  const boxSpring = spring({
    frame: Math.max(0, frame - turnStartFrame),
    fps,
    config: SPRING_SNAPPY,
  });

  const bottomPx = bottomOffsetPx ?? (isVertical ? 270 : 72);
  const boxMaxW = Math.round(width * ((maxWidthPct ?? (isVertical ? 88 : 68)) / 100));

  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        bottom: bottomPx,
        display: 'flex',
        justifyContent: 'center',
        pointerEvents: 'none',
        zIndex: 30,
      }}
    >
      <div
        style={{
          maxWidth: boxMaxW,
          padding: isVertical ? '18px 26px 22px' : '16px 34px 20px',
          borderRadius: 24,
          background:
            'linear-gradient(160deg, rgba(24, 17, 12, 0.94) 0%, rgba(11, 8, 6, 0.97) 100%)',
          border: '1px solid rgba(245, 158, 11, 0.42)',
          boxShadow: '0 20px 48px rgba(0, 0, 0, 0.65), inset 0 1px 0 rgba(255,255,255,0.12)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          opacity: interpolate(boxSpring, [0, 0.5], [0, 1], {extrapolateRight: 'clamp'}),
          scale: String(0.92 + 0.08 * boxSpring),
          translate: `0px ${interpolate(boxSpring, [0, 1], [16, 0])}px`,
        }}
      >
        {speaker && (
          <div
            style={{
              fontFamily: FONTS.mono,
              fontSize: isVertical ? 14 : 15,
              fontWeight: 700,
              letterSpacing: '0.18em',
              color: accentColor,
              textTransform: 'uppercase',
              marginBottom: 8,
            }}
          >
            {speaker}
          </div>
        )}
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            justifyContent: 'center',
            gap: isVertical ? '6px 10px' : '6px 11px',
            fontFamily: FONTS.sans,
            fontWeight: 800,
            fontSize: isVertical ? 32 : 34,
            lineHeight: 1.24,
            textAlign: 'center',
          }}
        >
          {activeWords.map((w, i) => {
            const isSpeaking = currentMs >= w.startMs && currentMs <= w.endMs;
            const isSpoken = currentMs >= w.startMs;
            const wordPop = isSpeaking
              ? 1.13
              : isSpoken && w.highlight
                ? 1.03
                : 1.0;

            const color = isSpeaking
              ? COLORS.saffronBright
              : w.highlight && isSpoken
                ? accentColor
                : isSpoken
                  ? COLORS.cream
                  : 'rgba(250, 244, 236, 0.62)';

            return (
              <span
                key={`${activeTurnIdx}-${i}`}
                style={{
                  display: 'inline-block',
                  color,
                  scale: String(wordPop),
                  textShadow: isSpeaking
                    ? `0 0 22px ${COLORS.saffronBright}, 0 2px 10px rgba(0,0,0,0.85)`
                    : w.highlight && isSpoken
                      ? `0 0 14px rgba(245, 158, 11, 0.55)`
                      : '0 2px 8px rgba(0,0,0,0.8)',
                }}
              >
                {w.display}
              </span>
            );
          })}
        </div>
      </div>
    </div>
  );
};
