import React from 'react';
import {Easing, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {COLORS, FONTS} from '../theme';

export type WordCaption = {
  text: string;
  display: string;
  highlight?: boolean;
  speaker?: string;
  turnIndex: number;
  phraseIndex?: number;
  phraseLocalIndex?: number;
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

export const EditorialCaptions: React.FC<{
  captions: WordCaption[];
  bottomOffsetPx?: number;
}> = ({captions, bottomOffsetPx}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isVertical = height > width;
  const currentMs = (frame / fps) * 1000;

  // Group by compact 2-5 word phraseIndex (fall back to turnIndex if legacy)
  const keys = Array.from(new Set(captions.map((c) => c.phraseIndex ?? c.turnIndex)));
  let activeKey = -1;
  for (const k of keys) {
    const words = captions.filter((c) => (c.phraseIndex ?? c.turnIndex) === k);
    if (!words.length) continue;
    const pStart = words[0].startMs - 70;
    const pEnd = words[words.length - 1].endMs + 220;
    if (currentMs >= pStart && currentMs <= pEnd) {
      activeKey = k;
      break;
    }
  }

  if (activeKey < 0) return null;

  const activeWords = captions.filter((c) => (c.phraseIndex ?? c.turnIndex) === activeKey);
  const speaker = activeWords[0]?.speaker ?? '';
  const phraseStartMs = activeWords[0].startMs - 50;
  const phraseStartFrame = Math.max(0, Math.round((phraseStartMs / 1000) * fps));

  const enterP = interpolate(frame, [phraseStartFrame, phraseStartFrame + 7], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const bottomPx = bottomOffsetPx ?? (isVertical ? 235 : 58);

  return (
    <>
      {/* Soft bottom cinema scrim (zero visible box/border) */}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: 0,
          height: isVertical ? '30%' : '26%',
          background:
            'linear-gradient(to top, rgba(4, 3, 2, 0.84) 0%, rgba(4, 3, 2, 0.36) 54%, transparent 100%)',
          pointerEvents: 'none',
          zIndex: 28,
        }}
      />

      <div
        style={{
          position: 'absolute',
          left: isVertical ? 48 : 140,
          right: isVertical ? 48 : 140,
          bottom: bottomPx,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          pointerEvents: 'none',
          zIndex: 32,
          opacity: enterP,
          translate: `0px ${interpolate(enterP, [0, 1], [12, 0])}px`,
        }}
      >
        {speaker && (
          <div
            style={{
              fontFamily: FONTS.mono,
              fontSize: isVertical ? 13 : 12,
              fontWeight: 700,
              letterSpacing: '0.24em',
              color: 'rgba(250, 244, 236, 0.68)',
              textTransform: 'uppercase',
              marginBottom: 8,
              textShadow: '0 2px 8px rgba(0, 0, 0, 0.92)',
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
            alignItems: 'baseline',
            gap: isVertical ? '6px 12px' : '6px 14px',
            textAlign: 'center',
          }}
        >
          {activeWords.map((w, i) => {
            const isSpeaking = currentMs >= w.startMs && currentMs <= w.endMs;
            const isSpoken = currentMs >= w.startMs;
            const isHeroWord = Boolean(w.highlight);

            const wordScale = isSpeaking ? 1.07 : isSpoken && isHeroWord ? 1.04 : 1.0;
            const shiftY = isSpeaking ? -3 : 0;

            const color = isHeroWord
              ? isSpoken
                ? COLORS.saffronBright
                : 'rgba(251, 191, 36, 0.68)'
              : isSpeaking
                ? '#FFFFFF'
                : isSpoken
                  ? COLORS.cream
                  : 'rgba(250, 244, 236, 0.66)';

            return (
              <span
                key={`${activeKey}-${i}`}
                style={{
                  position: 'relative',
                  display: 'inline-block',
                  fontFamily: isHeroWord ? FONTS.serif : FONTS.sans,
                  fontStyle: isHeroWord ? 'italic' : 'normal',
                  fontWeight: isHeroWord ? 700 : 800,
                  fontSize: isHeroWord ? (isVertical ? 48 : 44) : isVertical ? 44 : 40,
                  lineHeight: 1.16,
                  letterSpacing: isHeroWord ? '0.01em' : '-0.01em',
                  color,
                  scale: String(wordScale),
                  translate: `0px ${shiftY}px`,
                  textShadow:
                    '0 2px 8px rgba(0, 0, 0, 0.94), 0 8px 24px rgba(0, 0, 0, 0.72)',
                }}
              >
                {isHeroWord && isSpoken && (
                  <Img
                    src={staticFile('textures/brush_gold.png')}
                    style={{
                      position: 'absolute',
                      left: '-6%',
                      right: '-6%',
                      bottom: -4,
                      width: '112%',
                      height: 12,
                      objectFit: 'fill',
                      opacity: 0.78,
                      pointerEvents: 'none',
                    }}
                  />
                )}
                <span style={{position: 'relative', zIndex: 1}}>{w.display}</span>
              </span>
            );
          })}
        </div>
      </div>
    </>
  );
};
