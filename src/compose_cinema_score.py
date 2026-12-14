"""Compose and synthesize 6 distinct acoustic orchestral/editorial score movements + cinema foley SFX."""

from __future__ import annotations

import math
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Iterable

import numpy as np

SAMPLE_RATE = 48_000
TPQN = 480

SOUNDFONT_CANDIDATES = [
    Path("/usr/share/sounds/sf2/FluidR3_GM.sf2"),
    Path("/usr/share/soundfonts/FluidR3_GM.sf2"),
    Path("/usr/share/sounds/sf2/default-GM.sf2"),
]

# MIDI Note helpers
NOTE_BASE = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def n(name: str) -> int:
    """Convert pitch name like 'D4' or 'F#3' to MIDI note number."""
    if len(name) >= 3 and name[1] in ("#", "b"):
        pc, octave = name[:2], int(name[2:])
    else:
        pc, octave = name[:1], int(name[1:])
    return (octave + 1) * 12 + NOTE_BASE[pc]


def _vlq(val: int) -> bytes:
    out = [val & 0x7F]
    val >>= 7
    while val:
        out.append((val & 0x7F) | 0x80)
        val >>= 7
    return bytes(reversed(out))


def _write_midi(path: Path, bpm: float, tracks: list[dict]) -> None:
    """Write a Format-1 Standard MIDI File with tempo track + instrument tracks."""
    us_per_beat = int(round(60_000_000.0 / bpm))
    all_chunks: list[bytes] = []

    # Track 0: Tempo Map
    tempo_bytes = bytearray()
    tempo_bytes.extend(b"\x00\xFF\x51\x03" + us_per_beat.to_bytes(3, "big"))
    tempo_bytes.extend(b"\x00\xFF\x2F\x00")
    all_chunks.append(b"MTrk" + struct.pack(">I", len(tempo_bytes)) + bytes(tempo_bytes))

    for tr in tracks:
        ch = int(tr["channel"]) & 0x0F
        prog = int(tr["program"]) & 0x7F
        pan = int(tr.get("pan", 64)) & 0x7F
        expr = int(tr.get("volume", 110)) & 0x7F
        notes: list[tuple[float, float, int, int]] = tr["notes"]

        events: list[tuple[int, int, bytes]] = []
        # Initial Setup at tick 0
        events.append((0, 0, bytes([0xC0 | ch, prog])))
        events.append((0, 0, bytes([0xB0 | ch, 10, pan])))
        events.append((0, 0, bytes([0xB0 | ch, 7, expr])))
        events.append((0, 0, bytes([0xB0 | ch, 91, int(tr.get("reverb", 55)) & 0x7F])))

        for start_beat, dur_beats, pitch, vel in notes:
            st = max(0, int(round(start_beat * TPQN)))
            en = max(st + 24, int(round((start_beat + dur_beats) * TPQN)))
            p_clamped = max(0, min(127, int(pitch)))
            v_clamped = max(1, min(127, int(vel)))
            events.append((st, 2, bytes([0x90 | ch, p_clamped, v_clamped])))
            events.append((en, 1, bytes([0x80 | ch, p_clamped, 0])))

        events.sort(key=lambda item: (item[0], item[1]))
        tr_data = bytearray()
        prev_tick = 0
        for tick, _, msg in events:
            delta = max(0, tick - prev_tick)
            tr_data.extend(_vlq(delta))
            tr_data.extend(msg)
            prev_tick = tick
        # Hold sustain tail 4 beats cleanly
        tr_data.extend(_vlq(TPQN * 4))
        tr_data.extend(b"\xFF\x2F\x00")
        all_chunks.append(b"MTrk" + struct.pack(">I", len(tr_data)) + bytes(tr_data))

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(all_chunks), TPQN)
    path.write_bytes(header + b"".join(all_chunks))


def _find_soundfont() -> Path | None:
    for sf in SOUNDFONT_CANDIDATES:
        if sf.is_file():
            return sf
    return None


def _synth_numpy_fallback(tracks: list[dict], bpm: float, total_sec: float, out_wav: Path) -> None:
    """Expressive multi-harmonic stereo synth fallback when FluidSynth isn't installed on a fresh machine."""
    n_samples = int(round(total_sec * SAMPLE_RATE))
    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)
    beat_sec = 60.0 / bpm

    for tr in tracks:
        pan = (tr.get("pan", 64) - 64.0) / 64.0
        gain_l = math.sqrt(max(0.05, 0.5 * (1.0 - pan)))
        gain_r = math.sqrt(max(0.05, 0.5 * (1.0 + pan)))
        prog = tr["program"]
        is_plucked = prog in (11, 12, 14, 45, 46, 104, 115, 116)
        is_pad = prog in (48, 49, 88)

        for start_beat, dur_beats, pitch, vel in tr["notes"]:
            t0 = int(round(start_beat * beat_sec * SAMPLE_RATE))
            dur_s = dur_beats * beat_sec + (0.65 if is_plucked else 0.45)
            ln = min(n_samples - t0, int(round(dur_s * SAMPLE_RATE)))
            if t0 < 0 or ln <= 64:
                continue
            tt = np.arange(ln, dtype=np.float64) / SAMPLE_RATE
            freq = 440.0 * (2.0 ** ((pitch - 69) / 12.0))
            amp = (vel / 127.0) * 0.14
            if is_plucked:
                env = np.minimum(1.0, tt / 0.008) * np.exp(-tt * (4.5 if prog in (12, 45, 115) else 2.2))
                sig = (
                    0.70 * np.sin(2 * np.pi * freq * tt)
                    + 0.22 * np.sin(2 * np.pi * freq * 2.0 * tt)
                    + 0.08 * np.sin(2 * np.pi * freq * 3.0 * tt)
                ) * env * amp
            elif is_pad:
                atk = min(0.35, dur_s * 0.35)
                rel = min(0.45, dur_s * 0.35)
                env = np.minimum(1.0, tt / max(0.02, atk)) * np.minimum(1.0, np.maximum(0.0, (dur_s - tt) / max(0.02, rel)))
                sig = (
                    0.58 * np.sin(2 * np.pi * freq * tt)
                    + 0.26 * np.sin(2 * np.pi * (freq * 1.003) * tt)
                    + 0.16 * np.sin(2 * np.pi * freq * 2.0 * tt)
                ) * env * amp * 0.85
            else:
                env = np.minimum(1.0, tt / 0.014) * np.exp(-tt * 1.35)
                sig = (0.75 * np.sin(2 * np.pi * freq * tt) + 0.25 * np.sin(2 * np.pi * freq * 2.0 * tt)) * env * amp
            left[t0 : t0 + ln] += sig * gain_l
            right[t0 : t0 + ln] += sig * gain_r

    stereo = np.stack([np.tanh(left), np.tanh(right)], axis=1)
    pcm = (np.clip(stereo, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def _render_cue_mp3(
    out_mp3: Path,
    bpm: float,
    total_sec: float,
    tracks: list[dict],
    extra_af: str = "",
) -> None:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        mid_path = tmp_dir / "score.mid"
        raw_wav = tmp_dir / "raw.wav"
        _write_midi(mid_path, bpm=bpm, tracks=tracks)

        sf = _find_soundfont()
        fs_bin = shutil.which("fluidsynth")
        if fs_bin and sf:
            subprocess.run(
                [
                    fs_bin,
                    "-ni",
                    "-q",
                    "-g",
                    "1.1",
                    "-R",
                    "1",
                    "-C",
                    "1",
                    "-r",
                    str(SAMPLE_RATE),
                    "-F",
                    str(raw_wav),
                    str(sf),
                    str(mid_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            print(f"[music] FluidSynth/SF2 unavailable; using multi-harmonic fallback for {out_mp3.name}")
            _synth_numpy_fallback(tracks, bpm=bpm, total_sec=total_sec, out_wav=raw_wav)

        fade_start = max(0.2, total_sec - 0.85)
        filters = [
            f"atrim=0:{total_sec:.3f}",
            "aecho=0.8:0.85:38|64:0.22|0.14",
        ]
        if extra_af:
            filters.append(extra_af)
        filters.extend(
            [
                "loudnorm=I=-16:TP=-1.5:LRA=9",
                f"afade=t=in:st=0:d=0.06",
                f"afade=t=out:st={fade_start:.3f}:d=0.82",
                f"aresample={SAMPLE_RATE}",
            ]
        )

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(raw_wav),
                "-af",
                ",".join(filters),
                "-c:a",
                "libmp3lame",
                "-b:a",
                "192k",
                str(out_mp3),
            ],
            check=True,
        )
    print(f"[music] Mastered {out_mp3.name} ({bpm:.0f} BPM, {total_sec:.1f}s)")


def _build_m1_urgent_dawn() -> tuple[float, float, list[dict]]:
    """Movement 1 (124 BPM, 8.0s): Clockwork woodblock pulse, deep Taiko, rising pizzicato strings."""
    bpm = 124.0
    beats = 17
    wood = []
    for i in range(beats * 2):  # crisp 8th-note clockwork
        b = i * 0.5
        pitch = n("E5") if i % 2 == 0 else n("C5")
        vel = 82 if i % 4 == 0 else 58 if i % 2 == 0 else 42
        wood.append((b, 0.25, pitch, vel))

    taiko = [(b * 2.0, 0.8, n("D2"), 112 if b % 2 == 0 else 86) for b in range(9)]

    low_strings = [
        (0.0, 8.0, n("D2"), 78),
        (0.0, 8.0, n("A2"), 72),
        (8.0, 9.0, n("Bb1"), 82),
        (8.0, 9.0, n("F2"), 76),
    ]

    arp = [n("D3"), n("F3"), n("A3"), n("C4"), n("D4"), n("A3"), n("F4"), n("E4")]
    pizz = [(i * 0.5, 0.4, arp[i % len(arp)], 68 + min(34, i * 2)) for i in range(beats * 2)]

    return bpm, 8.0, [
        {"channel": 0, "program": 115, "pan": 78, "volume": 92, "reverb": 35, "notes": wood},
        {"channel": 1, "program": 116, "pan": 64, "volume": 114, "reverb": 68, "notes": taiko},
        {"channel": 2, "program": 48, "pan": 52, "volume": 88, "reverb": 70, "notes": low_strings},
        {"channel": 3, "program": 45, "pan": 46, "volume": 100, "reverb": 55, "notes": pizz},
    ]


def _build_m2_dossier_mystery() -> tuple[float, float, list[dict]]:
    """Movement 2 (98 BPM, 6.0s): Archival Vox-style pizzicato curiosity + vibraphone + low piano."""
    bpm = 98.0
    pizz_seq = [n("D3"), n("A3"), n("F3"), n("G3"), n("A3"), n("C4"), n("B3"), n("A3")]
    pizz = [(i * 0.5, 0.38, pizz_seq[i % len(pizz_seq)], 76 if i % 2 == 0 else 58) for i in range(20)]

    piano = [
        (0.0, 3.8, n("D2"), 74),
        (0.0, 3.8, n("D3"), 66),
        (4.0, 3.8, n("G2"), 72),
        (4.0, 3.8, n("F3"), 64),
        (8.0, 2.0, n("A2"), 76),
    ]

    vibe = [
        (0.5, 1.4, n("A4"), 70),
        (2.5, 1.4, n("E5"), 68),
        (4.5, 1.4, n("D5"), 74),
        (6.5, 1.6, n("C5"), 66),
        (8.5, 1.4, n("A4"), 70),
    ]

    return bpm, 6.0, [
        {"channel": 0, "program": 45, "pan": 74, "volume": 108, "reverb": 50, "notes": pizz},
        {"channel": 1, "program": 0, "pan": 56, "volume": 90, "reverb": 58, "notes": piano},
        {"channel": 2, "program": 11, "pan": 48, "volume": 86, "reverb": 72, "notes": vibe},
    ]


def _build_m3_sacred_sanctuary() -> tuple[float, float, list[dict]]:
    """Movement 3 (72 BPM, 22.0s): Tubular temple bell, Indian sitar, harp arpeggios, slow strings."""
    bpm = 72.0
    chords = [
        (0.0, 4.0, [n("D3"), n("A3"), n("F#4"), n("C#5")]),   # Dmaj7
        (4.0, 4.0, [n("C#3"), n("A3"), n("E4"), n("D5")]),     # Asus4/C#
        (8.0, 4.0, [n("B2"), n("F#3"), n("D4"), n("A4")]),     # Bm7
        (12.0, 4.0, [n("G2"), n("D3"), n("B3"), n("F#4")]),    # Gmaj7
        (16.0, 4.0, [n("A2"), n("E3"), n("D4"), n("A4")]),     # Asus4
        (20.0, 8.0, [n("D3"), n("A3"), n("F#4"), n("D5")]),    # D resolve
    ]

    strings = []
    for st, dur, notes_list in chords:
        for idx, p in enumerate(notes_list):
            strings.append((st, dur + 0.3, p, 72 if idx == 0 else 64))

    bells = [
        (0.0, 4.5, n("D4"), 88),
        (0.0, 4.5, n("A4"), 76),
        (16.0, 4.5, n("D4"), 82),
        (20.0, 6.0, n("A4"), 84),
    ]

    sitar = [
        (1.0, 1.4, n("F#4"), 68),
        (2.0, 1.0, n("A4"), 74),
        (3.0, 1.5, n("E4"), 64),
        (5.0, 1.4, n("D4"), 72),
        (6.5, 1.5, n("A3"), 62),
        (9.0, 1.5, n("F#4"), 74),
        (10.5, 1.2, n("E4"), 66),
        (13.0, 2.0, n("D4"), 74),
        (17.5, 1.2, n("E4"), 70),
        (18.5, 1.4, n("F#4"), 74),
        (20.5, 3.0, n("A4"), 76),
        (24.0, 3.0, n("D5"), 72),
    ]

    harp = []
    arp_pat = [n("D4"), n("F#4"), n("A4"), n("D5"), n("A4"), n("F#4")]
    for bar in range(7):
        base = bar * 4.0
        for step, p in enumerate(arp_pat):
            harp.append((base + step * 0.5, 1.2, p, 58 if step % 2 == 0 else 48))

    return bpm, 22.0, [
        {"channel": 0, "program": 49, "pan": 64, "volume": 92, "reverb": 82, "notes": strings},
        {"channel": 1, "program": 14, "pan": 42, "volume": 94, "reverb": 90, "notes": bells},
        {"channel": 2, "program": 104, "pan": 84, "volume": 88, "reverb": 75, "notes": sitar},
        {"channel": 3, "program": 46, "pan": 48, "volume": 78, "reverb": 78, "notes": harp},
    ]


def _build_m4_intimate_vow() -> tuple[float, float, list[dict]]:
    """Movement 4 (64 BPM, 10.0s): Solo tender felt piano + delicate celesta."""
    bpm = 64.0
    piano = [
        (0.0, 3.5, n("G2"), 56),
        (0.2, 3.3, n("D3"), 50),
        (0.4, 3.1, n("B3"), 54),
        (1.5, 2.0, n("F#4"), 52),
        (4.0, 3.5, n("F#2"), 54),
        (4.2, 3.3, n("D3"), 50),
        (4.5, 3.0, n("A3"), 54),
        (6.0, 2.0, n("E4"), 50),
        (8.0, 3.5, n("D3"), 58),
        (8.3, 3.2, n("A3"), 52),
        (8.6, 3.0, n("F#4"), 54),
    ]
    celesta = [
        (2.0, 2.2, n("A4"), 50),
        (5.5, 2.2, n("D5"), 52),
        (9.5, 2.5, n("F#5"), 48),
    ]
    return bpm, 10.0, [
        {"channel": 0, "program": 0, "pan": 64, "volume": 96, "reverb": 86, "notes": piano},
        {"channel": 1, "program": 8, "pan": 76, "volume": 64, "reverb": 88, "notes": celesta},
    ]


def _build_m5_vault_precision() -> tuple[float, float, list[dict]]:
    """Movement 5 (108 BPM, 9.0s): Crisp Apple/MKBHD marimba precision pulse + warm finger bass."""
    bpm = 108.0
    pat_a = [n("D4"), n("A4"), n("E5"), n("A4"), n("F#4"), n("A4"), n("E5"), n("D4")]
    pat_b = [n("B3"), n("F#4"), n("D5"), n("F#4"), n("A3"), n("E4"), n("C#5"), n("E4")]
    marimba = []
    for bar in range(4):
        pat = pat_a if bar % 2 == 0 else pat_b
        for i, p in enumerate(pat):
            marimba.append((bar * 4.0 + i * 0.5, 0.42, p, 82 if i % 4 == 0 else 64))

    bass = [
        (0.0, 1.8, n("D2"), 90),
        (2.0, 1.8, n("D2"), 82),
        (4.0, 1.8, n("B1"), 88),
        (6.0, 1.8, n("A1"), 84),
        (8.0, 1.8, n("G1"), 90),
        (10.0, 1.8, n("G1"), 82),
        (12.0, 3.8, n("A1"), 88),
    ]
    pad = [
        (0.0, 8.0, n("A3"), 48),
        (0.0, 8.0, n("F#4"), 46),
        (8.0, 8.0, n("B3"), 48),
        (8.0, 8.0, n("E4"), 46),
    ]
    return bpm, 9.0, [
        {"channel": 0, "program": 12, "pan": 74, "volume": 106, "reverb": 48, "notes": marimba},
        {"channel": 1, "program": 33, "pan": 60, "volume": 98, "reverb": 25, "notes": bass},
        {"channel": 2, "program": 88, "pan": 50, "volume": 64, "reverb": 78, "notes": pad},
    ]


def _build_m6_reunion_catharsis() -> tuple[float, float, list[dict]]:
    """Movement 6 (84 BPM, 30.0s): Intimate cello/piano opening -> soaring orchestral climax."""
    bpm = 84.0
    # 42 beats = 30.0s @ 84 BPM (1 beat = 0.714s). Bar 4 starts at beat 12 (~8.57s right on Ananya's climax!)
    piano = []
    prog_bars = [
        (0.0, [n("B2"), n("F#3"), n("D4"), n("F#4")]),    # Bm
        (4.0, [n("G2"), n("D3"), n("B3"), n("F#4")]),     # Gmaj7
        (8.0, [n("D3"), n("A3"), n("F#4"), n("A4")]),     # D
        (12.0, [n("G2"), n("D3"), n("B3"), n("G4")]),     # G (Climax entry!)
        (16.0, [n("A2"), n("E3"), n("C#4"), n("A4")]),    # A
        (20.0, [n("B2"), n("F#3"), n("D4"), n("B4")]),    # Bm
        (24.0, [n("G2"), n("D3"), n("B3"), n("G4")]),     # G
        (28.0, [n("A2"), n("E3"), n("D4"), n("A4")]),     # Asus4
        (32.0, [n("D3"), n("A3"), n("F#4"), n("D5")]),    # D
        (36.0, [n("D2"), n("D3"), n("A3"), n("E4"), n("F#4")]),  # Dadd9 Finale sustain
    ]
    for st, vo in prog_bars:
        vel = 62 if st < 12.0 else 86
        for i, p in enumerate(vo):
            piano.append((st + i * 0.5, 3.6 - i * 0.3, p, vel))
        if st >= 12.0:
            piano.append((st + 2.0, 2.0, vo[-1], vel - 8))

    # Strings enter gently on bar 2, soar on bar 4 (beat 12 -> Finale)
    strings = [
        (4.0, 4.0, n("B3"), 56),
        (4.0, 4.0, n("D4"), 52),
        (8.0, 4.0, n("A3"), 60),
        (8.0, 4.0, n("F#4"), 58),
    ]
    for st, vo in prog_bars[3:]:
        dur = 4.2 if st < 36.0 else 6.5
        for p in vo[1:]:
            strings.append((st, dur, p, 94))
            strings.append((st, dur, p + 12, 86))  # rich upper octave

    cello = [
        (0.0, 3.8, n("B2"), 68),
        (4.0, 3.8, n("G2"), 68),
        (8.0, 3.8, n("D3"), 72),
        (12.0, 4.0, n("B3"), 92),
        (16.0, 4.0, n("C#4"), 94),
        (20.0, 4.0, n("D4"), 98),
        (24.0, 4.0, n("B3"), 94),
        (28.0, 4.0, n("E4"), 96),
        (32.0, 8.0, n("F#4"), 92),
    ]

    horn = [
        (12.0, 4.0, n("D3"), 84),
        (16.0, 4.0, n("E3"), 86),
        (20.0, 4.0, n("F#3"), 92),
        (24.0, 4.0, n("G3"), 88),
        (28.0, 4.0, n("A3"), 92),
        (32.0, 8.0, n("D4"), 88),
    ]

    bells = [
        (12.0, 4.0, n("D4"), 78),
        (32.0, 6.0, n("D4"), 88),
        (36.0, 6.0, n("A4"), 84),
    ]

    return bpm, 30.0, [
        {"channel": 0, "program": 0, "pan": 60, "volume": 96, "reverb": 78, "notes": piano},
        {"channel": 1, "program": 48, "pan": 64, "volume": 98, "reverb": 88, "notes": strings},
        {"channel": 2, "program": 42, "pan": 46, "volume": 96, "reverb": 80, "notes": cello},
        {"channel": 3, "program": 60, "pan": 80, "volume": 78, "reverb": 85, "notes": horn},
        {"channel": 4, "program": 14, "pan": 54, "volume": 82, "reverb": 90, "notes": bells},
    ]


def _write_stereo_wav(path: Path, samples: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def _synth_tape_stop(out_wav: Path, duration_sec: float = 0.45) -> None:
    """Warm analog pitch-drop stopping cleanly into documentary silence."""
    n_s = int(round(duration_sec * SAMPLE_RATE))
    t = np.arange(n_s, dtype=np.float64) / SAMPLE_RATE
    p = t / duration_sec
    inst_freq = 280.0 * ((1.0 - p) ** 2.3) + 28.0
    phase = 2.0 * np.pi * np.cumsum(inst_freq) / SAMPLE_RATE
    env = (1.0 - p ** 1.6) * np.minimum(1.0, t / 0.012)
    # Soft fifth harmonic + gentle vinyl deck click right at end
    sig = env * (0.72 * np.sin(phase) + 0.28 * np.sin(1.5 * phase)) * 0.78
    click_idx = int(0.92 * n_s)
    if click_idx + 120 < n_s:
        ct = np.arange(120, dtype=np.float64) / SAMPLE_RATE
        sig[click_idx : click_idx + 120] += 0.25 * np.exp(-ct * 140.0) * np.sin(2 * np.pi * 620.0 * ct)
    _write_stereo_wav(out_wav, np.stack([sig, sig], axis=1))


def _synth_cinema_boom(out_wav: Path, duration_sec: float = 2.2) -> None:
    """Deep theatrical sub-38Hz bloom with gentle air transient."""
    n_s = int(round(duration_sec * SAMPLE_RATE))
    t = np.arange(n_s, dtype=np.float64) / SAMPLE_RATE
    rng = np.random.default_rng(17)
    freq = 34.0 + 48.0 * np.exp(-t * 10.5)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    body = np.sin(phase) * np.exp(-t * 1.45)
    harmonic = 0.32 * np.sin(phase * 2.0) * np.exp(-t * 2.4)
    # Smooth low-frequency air puff (moving average smoothed noise)
    raw_noise = rng.normal(0.0, 0.25, size=n_s)
    win = 48
    low_noise = np.convolve(raw_noise, np.ones(win) / win, mode="same") * np.exp(-t * 12.0)
    mono = np.tanh((body + harmonic + low_noise) * 1.15) * 0.85
    fade = int(0.18 * SAMPLE_RATE)
    mono[-fade:] *= np.linspace(1.0, 0.0, fade)
    _write_stereo_wav(out_wav, np.stack([mono, mono], axis=1))


def prepare_music_and_foley(public_dir: Path, force: bool = False) -> None:
    music_dir = public_dir / "music"
    sfx_dir = public_dir / "sfx"
    music_dir.mkdir(parents=True, exist_ok=True)
    sfx_dir.mkdir(parents=True, exist_ok=True)

    cues: list[tuple[str, tuple[float, float, list[dict]], str]] = [
        ("m1_urgent_dawn.mp3", _build_m1_urgent_dawn(), ""),
        ("m2_dossier_mystery.mp3", _build_m2_dossier_mystery(), ""),
        ("m3_sacred_sanctuary.mp3", _build_m3_sacred_sanctuary(), "lowpass=f=6500"),
        ("m4_intimate_vow.mp3", _build_m4_intimate_vow(), "lowpass=f=3000"),
        ("m5_vault_precision.mp3", _build_m5_vault_precision(), ""),
        ("m6_reunion_catharsis.mp3", _build_m6_reunion_catharsis(), ""),
    ]

    for fname, (bpm, dur, tracks), extra_af in cues:
        dst = music_dir / fname
        if force or not (dst.is_file() and dst.stat().st_size > 10_000):
            _render_cue_mp3(dst, bpm=bpm, total_sec=dur, tracks=tracks, extra_af=extra_af)
        else:
            print(f"[music] Reused {fname}")

    _synth_tape_stop(sfx_dir / "tape_stop.wav")
    _synth_cinema_boom(sfx_dir / "cinema_boom.wav")
    print("[sfx] Synthesized tape_stop.wav and cinema_boom.wav")
