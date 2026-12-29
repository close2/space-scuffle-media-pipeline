"""Signal helpers shared by the sound scripts: loading, filters, envelopes, layering, trimming, finishing, writing.

All signals are mono float64 arrays at 48 kHz.
"""
import subprocess

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000


def load(path, start=0.0, length=None):
    """Any audio or video file as mono 48 kHz; `start` and `length` in seconds."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)
    a = int(start * SR)
    return x[a:a + int(length * SR)] if length else x[a:]


def t(seconds):
    return np.arange(int(seconds * SR)) / SR


def noise(seconds, rng):
    return rng.standard_normal(int(seconds * SR))


def band(x, lo=None, hi=None, order=2):
    """Zero-delay-free Butterworth high pass at `lo` and low pass at `hi` (Hz)."""
    if lo:
        x = signal.sosfilt(signal.butter(order, lo, "hp", fs=SR, output="sos"), x)
    if hi:
        x = signal.sosfilt(signal.butter(order, hi, "lp", fs=SR, output="sos"), x)
    return x


def peak_eq(x, freq, gain_db, q=1.0):
    a, w = 10 ** (gain_db / 40), 2 * np.pi * freq / SR
    alpha = np.sin(w) / (2 * q)
    b = np.array([1 + alpha * a, -2 * np.cos(w), 1 - alpha * a])
    d = np.array([1 + alpha / a, -2 * np.cos(w), 1 - alpha / a])
    return signal.lfilter(b / d[0], d / d[0], x)


def shelf(x, freq, gain_db):
    """High shelf: adds `gain_db` above `freq`."""
    low = signal.sosfilt(signal.butter(1, freq, "lp", fs=SR, output="sos"), x)
    return low + (x - low) * 10 ** (gain_db / 20)


def moving_band(x, freqs, q=4.0):
    """State-variable band pass whose centre follows `freqs` (Hz, one per sample)."""
    out = np.empty_like(x)
    ic1 = ic2 = 0.0
    g = np.tan(np.pi * np.clip(freqs, 20, SR * 0.45) / SR)
    k = 1 / q
    for i, v0 in enumerate(x):
        a1 = 1 / (1 + g[i] * (g[i] + k))
        v3 = v0 - ic2
        v1 = a1 * ic1 + g[i] * a1 * v3
        v2 = ic2 + g[i] * v1
        ic1, ic2 = 2 * v1 - ic1, 2 * v2 - ic2
        out[i] = v1 * k
    return out


def decay(seconds, tau, attack=0.0005):
    """Exponential decay with a very short raised-cosine attack (seconds)."""
    x = np.exp(-t(seconds) / tau)
    n = max(2, int(attack * SR))
    x[:n] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / n)
    return x


def pitch(x, ratio):
    """Resample: `ratio` 1.2 plays 1.2 times faster and higher."""
    n = int(len(x) / ratio)
    if ratio > 1:
        x = signal.sosfiltfilt(signal.butter(8, min(0.45 * SR / ratio, 23000), "lp", fs=SR, output="sos"), x)
    return np.interp(np.arange(n) * ratio, np.arange(len(x)), x)


def norm(x, peak_db=0.0):
    return x * 10 ** (peak_db / 20) / max(np.abs(x).max(), 1e-12)


def drive(x, amount):
    """Soft saturation; `amount` is the gain into tanh."""
    return np.tanh(x * amount) / np.tanh(amount)


def lay(seconds, *layers):
    """Sum of (signal, start seconds, gain dB) layers in a buffer of `seconds`; every layer gets a 6 ms end ramp."""
    out = np.zeros(int(seconds * SR))
    ramp = np.linspace(1, 0, int(0.006 * SR))
    for x, at, gain in layers:
        x = x.copy()
        x[-len(ramp):] *= ramp[-len(x):]
        a = int(at * SR)
        b = min(len(out), a + len(x))
        if b > a:
            out[a:b] += x[:b - a] * 10 ** (gain / 20)
    return out


def onset(x, below=30.0, lead=0.001):
    """Cuts everything before the first sample louder than peak - `below` dB, keeping `lead` seconds."""
    first = int(np.argmax(np.abs(x) > np.abs(x).max() * 10 ** (-below / 20)))
    return x[max(0, first - int(lead * SR)):]


def gate(x, floor_db=-50.0, release=0.03):
    """Downward expander for background noise: 2:1 under `floor_db` relative to the peak."""
    n = int(release * SR)
    env = np.sqrt(signal.fftconvolve(x ** 2, np.hanning(n) / np.hanning(n).sum(), "same").clip(1e-14))
    rel = 20 * np.log10(env / env.max())
    return x * 10 ** (np.minimum(0, rel - floor_db) / 20)


def fade(x, out=0.05, curve=2.0):
    """Fade-out over the last `out` seconds, ending at exactly zero; a 0.3 ms ramp keeps the start from clicking."""
    x = x.copy()
    n = min(len(x), int(out * SR))
    x[-n:] *= np.linspace(1, 0, n) ** curve
    m = int(0.0003 * SR)
    x[:m] *= np.linspace(0, 1, m)
    return x


def loudness(x):
    """Loudest 100 ms in LUFS: K-weighting of ITU-R BS.1770 at 48 kHz, without gating. Short clips are padded."""
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285],
                       [1, -1.69065929318241, 0.73248077421585], x)
    y = signal.lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], y)
    n = int(0.1 * SR)
    power = np.convolve(np.pad(y, (0, n)) ** 2, np.ones(n) / n)
    return -0.691 + 10 * np.log10(power.max() + 1e-12)


def finish(x, lufs, seconds, fade_out, ceiling_db=-3.5):
    """The last step of every clip: length, DC removal, fade, level. Two takes of one sound get the same loudness;
    the peak never passes `ceiling_db`."""
    x = band(np.pad(x, (0, max(0, int(seconds * SR) - len(x))))[:int(seconds * SR)], lo=25, order=1)
    x = fade(x, fade_out)
    x = x * 10 ** ((lufs - loudness(x)) / 20)
    return norm(x, ceiling_db) if np.abs(x).max() > 10 ** (ceiling_db / 20) else x


def write(path, x):
    """24-bit mono WAV with triangular dither (fixed seed); the last sample stays zero."""
    r = np.random.default_rng(1)
    d = (r.random(len(x)) - r.random(len(x))) / 2 ** 23
    d[-48:] = 0
    sf.write(path, np.clip(x + d, -1, 1), SR, subtype="PCM_24")


def lift_tail(x, start, end, gain_db):
    """Raises what follows an attack: gain goes from 0 dB at `start` to `gain_db` at `end` (seconds) and stays."""
    return x * 10 ** (np.interp(np.arange(len(x)) / SR, [start, end], [0, gain_db]) / 20)
