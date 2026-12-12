"""Procedural cinematic space music, transition whooshes, and impacts."""

import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100


def _lowpass(data: np.ndarray, cutoff: float, order: int = 4) -> np.ndarray:
    b, a = butter(order, cutoff / (0.5 * SR), btype="low")
    return lfilter(b, a, data)


def _add_whoosh(buf: np.ndarray, start_s: float, dur_s: float = 0.7, amp: float = 0.28) -> None:
    i0 = int(start_s * SR)
    n = int(dur_s * SR)
    if i0 < 0 or i0 + n >= len(buf):
        return
    t = np.linspace(0, 1, n)
    noise = np.random.randn(n)
    env = np.sin(np.pi * t) ** 1.6
    whoosh = _lowpass(noise, 1200) * env * amp
    buf[i0:i0 + n, 0] += whoosh
    buf[i0:i0 + n, 1] += whoosh * 0.92


def _add_impact(buf: np.ndarray, start_s: float, dur_s: float = 1.6, amp: float = 0.50) -> None:
    i0 = int(start_s * SR)
    n = int(dur_s * SR)
    if i0 < 0 or i0 + n >= len(buf):
        return
    t = np.linspace(0, dur_s, n)
    freq = 85 * np.exp(-3.2 * t) + 30
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sub = np.sin(phase) * np.exp(-2.4 * t) * amp
    buf[i0:i0 + n, 0] += sub
    buf[i0:i0 + n, 1] += sub


def generate_soundtrack(
    duration_s: float,
    transition_times: list,
    impact_times: list,
    out_wav: str,
) -> None:
    """Generate a rich, audible cinematic space music track with SFX."""
    os.makedirs(os.path.dirname(out_wav), exist_ok=True)
    n = int(duration_s * SR)
    t = np.linspace(0, duration_s, n)

    # 4-chord cinematic progression (Dm -> Bb -> F -> C), ~11s per bar
    chords = [
        (73.42, 146.83, 174.61, 220.00),  # Dm
        (58.27, 116.54, 146.83, 174.61),  # Bb
        (87.31, 174.61, 220.00, 261.63),  # F
        (65.41, 130.81, 164.81, 196.00),  # C
    ]
    bar_len = duration_s / 4.0
    pad_l = np.zeros(n)
    pad_r = np.zeros(n)

    for idx, freqs in enumerate(chords):
        t0 = idx * bar_len
        t1 = (idx + 1) * bar_len
        mask = (t >= t0) & (t < t1)
        if not np.any(mask):
            continue
        local_t = t[mask] - t0
        # Smooth crossfade envelope per chord
        env = np.sin(np.pi * np.clip(local_t / bar_len, 0, 1)) ** 0.6
        chord_l = np.zeros_like(local_t)
        chord_r = np.zeros_like(local_t)
        for f in freqs:
            chord_l += np.sin(2 * np.pi * f * local_t) + 0.35 * np.sin(2 * np.pi * (f * 1.003) * local_t)
            chord_r += np.sin(2 * np.pi * (f * 0.997) * local_t) + 0.35 * np.sin(2 * np.pi * f * local_t)
        pad_l[mask] += chord_l * env * 0.14
        pad_r[mask] += chord_r * env * 0.14

    # Subtle pulsing bass & high space shimmer
    pulse = 0.75 + 0.25 * np.sin(2 * np.pi * 0.5 * t)
    pad_l = _lowpass(pad_l, 900) * pulse
    pad_r = _lowpass(pad_r, 900) * pulse

    # Fade in/out
    fade_n = int(1.5 * SR)
    pad_l[:fade_n] *= np.linspace(0, 1, fade_n)
    pad_r[:fade_n] *= np.linspace(0, 1, fade_n)
    pad_l[-fade_n:] *= np.linspace(1, 0, fade_n)
    pad_r[-fade_n:] *= np.linspace(1, 0, fade_n)

    stereo = np.column_stack([pad_l, pad_r])

    for ts in transition_times:
        _add_whoosh(stereo, ts)
    for ts in impact_times:
        _add_impact(stereo, ts)

    stereo = np.clip(stereo, -0.95, 0.95)
    pcm = (stereo * 32767).astype(np.int16)
    wavfile.write(out_wav, SR, pcm)
