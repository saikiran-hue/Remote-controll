import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  interpolate,
  OffthreadVideo,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {BrushHighlight, InkCircle} from '../components/BrushHighlight';
import {COLORS, FONTS, SPRING_SNAPPY} from '../theme';

export const Act2SplitCompare: React.FC<{
  mode?: 'full' | 'short';
  dossierEnd?: number;
  silenceEnd?: number;
}> = ({mode = 'full', dossierEnd = 114, silenceEnd = 124}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames, width, height} = useVideoConfig();
  const isVertical = height > width;

  const isDossier = frame < dossierEnd;
  const isSilence = frame >= dossierEnd && frame < silenceEnd;
  const isReveal = frame >= silenceEnd;

  // Phase A (Dossier): Crisp tactile paper reveal
  const cardSpring = spring({
    frame: Math.max(0, frame - 4),
    fps,
    config: SPRING_SNAPPY,
  });
  const cardScale = interpolate(cardSpring, [0, 1], [0.92, 1]);
  const cardRot = isVertical ? -1.4 : -2.4;

  const revealF = Math.max(0, frame - silenceEnd);
  const ruleW = interpolate(revealF, [8, 28], [0, isVertical ? 90 : 120], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  const titleSlide = interpolate(revealF, [6, 22], [100, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  return (
    <AbsoluteFill style={{backgroundColor: '#040302', overflow: 'hidden'}}>
      {/* Phase A Audio: Paper Turn + Trust Gap TTS + Crimson Redaction + Tape Stop before silence */}
      <Sequence from={0}>
        <Audio src={staticFile('sfx/page-turn.wav')} volume={0.58} />
      </Sequence>
      <Sequence from={3}>
        <Audio src={staticFile('tts/tts_trust_gap.wav')} volume={1} />
      </Sequence>
      <Sequence from={32}>
        <Audio src={staticFile('sfx/shutter-modern.wav')} volume={0.5} />
      </Sequence>
      <Sequence from={Math.max(0, dossierEnd - 6)}>
        <Audio src={staticFile('sfx/tape_stop.wav')} volume={0.65} />
      </Sequence>

      {/* Phase B Audio: Deep Cinema Boom + Reveal Narration (full edit) */}
      <Sequence from={silenceEnd}>
        <Audio src={staticFile('sfx/cinema_boom.wav')} volume={0.68} />
      </Sequence>
      {mode === 'full' && (
        <Sequence from={silenceEnd + 2}>
          <Audio src={staticFile('tts/tts_reveal.wav')} volume={1} />
        </Sequence>
      )}

      {/* PHASE A (0 .. dossierEnd): Tactile Bright Archival Cream Paper Dossier */}
      {isDossier && (
        <AbsoluteFill style={{backgroundColor: '#F3EDE0'}}>
          <Img
            src={staticFile('textures/paper_archival.png')}
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              transform: `scale(${interpolate(frame, [0, dossierEnd], [1.0, 1.028])})`,
            }}
          />

          <div
            style={{
              position: 'absolute',
              inset: 0,
              padding: isVertical ? '160px 64px 120px' : '90px 110px',
              display: 'flex',
              flexDirection: isVertical ? 'column' : 'row',
              alignItems: 'center',
              justifyContent: 'center',
              gap: isVertical ? 54 : 74,
            }}
          >
            {/* Archival Halftone Newspaper Photo + Diagonal Crimson Redaction Brush */}
            <div
              style={{
                position: 'relative',
                width: isVertical ? 760 : 760,
                maxWidth: '94%',
                transform: `rotate(${cardRot}deg) scale(${cardScale})`,
                opacity: interpolate(cardSpring, [0, 0.35], [0, 1], {extrapolateRight: 'clamp'}),
              }}
            >
              <Img
                src={staticFile('textures/dossier_photo_cloud.png')}
                style={{width: '100%', height: 'auto', display: 'block'}}
              />

              {/* Redaction Brush Stroke Slashing Across Print */}
              <div
                style={{
                  position: 'absolute',
                  left: '14%',
                  right: '14%',
                  top: '44%',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  transform: 'rotate(-3deg)',
                }}
              >
                <BrushHighlight
                  enterFrame={32}
                  durationFrames={12}
                  variant="crimson"
                  style={{
                    width: '100%',
                    height: isVertical ? 68 : 74,
                    objectFit: 'fill',
                  }}
                />
                {frame >= 36 && (
                  <div
                    style={{
                      position: 'absolute',
                      fontFamily: FONTS.mono,
                      fontWeight: 800,
                      fontSize: isVertical ? 22 : 24,
                      letterSpacing: '0.18em',
                      color: '#FAF4EC',
                      textTransform: 'uppercase',
                      textShadow: '0 2px 6px rgba(0,0,0,0.45)',
                    }}
                  >
                    EXTERNAL CLOUD UPLOAD
                  </div>
                )}
              </div>
            </div>

            {/* Right / Bottom Dark Ink Documentary Editorial Copy */}
            <div
              style={{
                maxWidth: isVertical ? 820 : 720,
                display: 'flex',
                flexDirection: 'column',
                alignItems: isVertical ? 'center' : 'flex-start',
                textAlign: isVertical ? 'center' : 'left',
              }}
            >
              <div
                style={{
                  fontFamily: FONTS.mono,
                  fontSize: isVertical ? 16 : 15,
                  fontWeight: 700,
                  letterSpacing: '0.22em',
                  color: '#991B1B',
                  textTransform: 'uppercase',
                  marginBottom: 16,
                }}
              >
                EXHIBIT 01 // CLOUD ARCHITECTURE
              </div>

              <div
                style={{
                  fontFamily: FONTS.serif,
                  fontStyle: 'italic',
                  fontWeight: 700,
                  fontSize: isVertical ? 46 : 52,
                  lineHeight: 1.15,
                  color: '#292019',
                }}
              >
                Sacred words do not belong on a
              </div>

              <div style={{position: 'relative', display: 'inline-block', marginTop: 10}}>
                <span
                  style={{
                    position: 'relative',
                    zIndex: 1,
                    fontFamily: FONTS.display,
                    fontSize: isVertical ? 76 : 86,
                    lineHeight: 0.98,
                    letterSpacing: '0.02em',
                    color: '#140F0B',
                    textTransform: 'uppercase',
                  }}
                >
                  distant server.
                </span>
                <InkCircle
                  enterFrame={44}
                  durationFrames={18}
                  style={{
                    position: 'absolute',
                    left: '-14%',
                    top: '-32%',
                    width: '128%',
                    height: '164%',
                    objectFit: 'fill',
                    zIndex: 2,
                  }}
                />
              </div>
            </div>
          </div>
        </AbsoluteFill>
      )}

      {/* SILENCE DROP BLACKOUT (dossierEnd .. silenceEnd): Complete Visual & Sonic Reset */}
      {isSilence && <AbsoluteFill style={{backgroundColor: '#040302'}} />}

      {/* PHASE B (silenceEnd .. end): 100% Full-Bleed Anamorphic Sanctuary Reveal */}
      {isReveal && (
        <Sequence from={silenceEnd} durationInFrames={Math.max(1, durationInFrames - silenceEnd)}>
          <AbsoluteFill
            style={{
              transform: `scale(${interpolate(revealF, [0, Math.max(1, durationInFrames - silenceEnd)], [1.0, 1.07], {
                extrapolateRight: 'clamp',
              })})`,
              transformOrigin: '50% 45%',
            }}
          >
            <OffthreadVideo
              src={staticFile('clips/s05.mp4')}
              muted
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                objectPosition: isVertical ? '50% 35%' : '50% 42%',
              }}
            />
          </AbsoluteFill>

          {/* Subtle corner vignette fading upward into clean real footage */}
          <AbsoluteFill
            style={{
              background:
                'linear-gradient(to top, rgba(4,3,2,0.82) 0%, rgba(4,3,2,0.22) 40%, transparent 68%)',
              pointerEvents: 'none',
            }}
          />

          {/* Boxless Editorial Reveal Credit sitting safely above 2.39:1 letterbox bar */}
          <div
            style={{
              position: 'absolute',
              left: isVertical ? 56 : 112,
              right: isVertical ? 56 : 112,
              bottom: isVertical ? 195 : 158,
              pointerEvents: 'none',
            }}
          >
            <div
              style={{
                width: ruleW,
                height: 2,
                backgroundColor: COLORS.saffronBright,
                marginBottom: 14,
              }}
            />
            <div style={{overflow: 'hidden'}}>
              <div
                style={{
                  fontFamily: FONTS.serif,
                  fontStyle: 'italic',
                  fontWeight: 700,
                  fontSize: isVertical ? 54 : 66,
                  lineHeight: 1.05,
                  color: COLORS.cream,
                  transform: `translateY(${titleSlide}%)`,
                  textShadow: '0 4px 20px rgba(0,0,0,0.88)',
                }}
              >
                HoloSpectra Sanctuary
              </div>
            </div>
            <div style={{overflow: 'hidden', marginTop: 8}}>
              <div
                style={{
                  fontFamily: FONTS.mono,
                  fontSize: isVertical ? 16 : 16,
                  fontWeight: 700,
                  letterSpacing: '0.24em',
                  color: COLORS.saffronBright,
                  textTransform: 'uppercase',
                  transform: `translateY(${titleSlide}%)`,
                  textShadow: '0 2px 12px rgba(0,0,0,0.9)',
                }}
              >
                100% INSIDE TEMPLE WALLS
              </div>
            </div>
          </div>
        </Sequence>
      )}
    </AbsoluteFill>
  );
};
