"""Physical-modelling style building blocks: struck glass, shards, low booms, bubbles, electric crackle, dry ticks.

Every function takes a seeded numpy Generator, so a clip is rebuilt bit for bit.
"""
import numpy as np

from dsp import SR, band, decay, drive, fade, moving_band, noise, norm, t


def modes(freqs, taus, gains, seconds, rng):
    """Sum of decaying partials with random phase: a struck stiff body."""
    x, time = np.zeros(int(seconds * SR)), t(seconds)
    for f, tau, g in zip(freqs, taus, gains):
        if f < SR * 0.45:
            x += g * np.sin(2 * np.pi * f * time + rng.uniform(0, 6.28)) * np.exp(-time / tau)
    return x


def shard(freq, seconds, rng, bright=1.0):
    """One small splinter: a few inharmonic partials of a free plate, higher ones shorter, and a contact tick."""
    ratios = np.array([1, 1.58, 2.24, 2.92, 3.46, 4.15]) * rng.uniform(0.97, 1.03, 6)
    taus = seconds * 0.22 / ratios ** 0.8
    gains = rng.uniform(0.3, 1, 6) * ratios ** (-1 / max(bright, 0.1))
    x = modes(freq * ratios, taus, gains, seconds, rng)
    tick = band(noise(seconds, rng), lo=5000) * decay(seconds, 0.0012, 0.0001)
    return fade(x + 0.5 * tick, seconds * 0.3)


def glass_sphere(rng, seconds=0.7, size=1.0, shards=26):
    """A thin glass bubble bursting: air pop, fracture (dense clicks and shell modes), then ever rarer light shards."""
    out = np.zeros(int(seconds * SR))

    def add(x, at, g):
        a = int(at * SR)
        n = min(len(x), len(out) - a)
        out[a:a + n] += g * x[:n]

    time = t(0.05)
    pop = np.sin(2 * np.pi * np.cumsum(size * (420 + 900 * np.exp(-time / 0.004))) / SR) * decay(0.05, 0.007, 0.0002)
    add(pop, 0, 0.55)
    burst = band(noise(0.09, rng), lo=2500, hi=15000) * decay(0.09, 0.009, 0.0001)
    add(norm(burst), 0, 0.8)
    shell = np.sort(rng.uniform(2300, 13000, 46)) / size ** 0.5
    add(norm(modes(shell, 0.05 * (2300 / shell) ** 0.6 * rng.uniform(0.5, 1.6, 46), rng.uniform(0.2, 1, 46), 0.3, rng)),
        0, 0.7)
    for _ in range(40):  # the crack running round the shell
        at = rng.exponential(0.010)
        add(norm(shard(rng.uniform(4000, 11000), 0.03, rng)), at, rng.uniform(0.05, 0.3))
    for _ in range(shards):  # splinters landing: denser first, quieter later
        at = 0.035 + rng.beta(1.1, 2.4) * (seconds - 0.16)
        level = rng.uniform(0.04, 0.24) * (1 - at / seconds) ** 0.8
        add(norm(shard(rng.uniform(3300, 9500), rng.uniform(0.05, 0.16), rng, 0.8)), at, level)
    return out


def glass_bell(freq, seconds, tau, rng, strike=0.25):
    """A small thick glass bell: beating partial pairs on a wine-glass series (n squared), soft mallet noise."""
    ratios = np.array([1, 2.32, 4.25, 6.63, 9.38])
    x = np.zeros(int(seconds * SR))
    time = t(seconds)
    for k, r in enumerate(ratios):
        phase = rng.uniform(0, 6.28)  # shared by the pair: with its own phase each, the pair could start cancelled
        for split in (0.9998, 1.0002):
            x += [0.5, 0.26, 0.13, 0.06, 0.03][k] * np.sin(2 * np.pi * freq * r * split * time + phase) \
                * np.exp(-time * (1 + 1.1 * k) / tau)
    mallet = band(noise(seconds, rng), lo=1500, hi=9000) * decay(seconds, 0.003, 0.0003)
    n = int(0.0008 * SR)
    x[:n] *= np.linspace(0, 1, n)
    return x + strike * norm(mallet) * 0.4


def boom(rng, seconds, f0, f1, tau, sweep=0.05, amount=2.0):
    """Low blast: a falling sine through saturation with noise-modulated pitch, so that it rolls rather than hums."""
    wobble = band(noise(seconds, rng), hi=14, order=1)
    wobble = 1 + 0.10 * wobble / np.abs(wobble).max()
    f = (f1 + (f0 - f1) * np.exp(-t(seconds) / sweep)) * wobble
    return drive(np.sin(2 * np.pi * np.cumsum(f) / SR) * decay(seconds, tau, 0.0008), amount)


def bubble(rng, seconds, f_from, f_to, tau, rise=0.05):
    """A droplet closing: a sine whose pitch glides while it decays."""
    f = f_to + (f_from - f_to) * np.exp(-t(seconds) / rise)
    return np.sin(2 * np.pi * np.cumsum(f) / SR + rng.uniform(0, 0.2)) * decay(seconds, tau, 0.0006)


def crackle(rng, seconds, rate, lo=1500, hi=12000, tau=None):
    """Electric crackle: random sparks of heavy-tailed size, `rate` per second, optionally dying out with `tau`."""
    n = int(seconds * SR)
    p = np.full(n, rate / SR)
    if tau:
        p *= np.exp(-np.arange(n) / SR / tau)
    hits = (rng.random(n) < p) * rng.pareto(2.2, n).clip(0, 8) * rng.choice([-1, 1], n)
    return norm(band(np.convolve(hits, decay(0.004, 0.0006, 0.00005))[:n], lo, hi))


def swept_noise(rng, seconds, f_from, f_to, tau_f, q=3.0):
    """Noise through a resonance that glides: air, spit, a wet mouth."""
    f = f_to + (f_from - f_to) * np.exp(-t(seconds) / tau_f)
    return moving_band(noise(seconds, rng), f, q)


def chitin_ticks(rng, seconds, count, freq=1500, accel=1.0):
    """Hard dry ticks of a horn edge over ribs: short, damped, woody resonances with uneven spacing."""
    out = np.zeros(int(seconds * SR))
    at = np.sort((np.arange(count) + rng.uniform(-0.25, 0.25, count)).clip(0) / count) ** accel * seconds * 0.85
    for a in at:
        f = freq * rng.uniform(0.8, 1.35)
        body = modes(f * np.array([1, 1.83, 2.71, 4.1]), [0.0045, 0.0032, 0.002, 0.0012], [1, 0.7, 0.45, 0.2], 0.03, rng)
        body += 0.5 * band(noise(0.03, rng), lo=1200, hi=6500) * decay(0.03, 0.0016, 0.0001)
        i = int(a * SR)
        n = min(len(body), len(out) - i)
        out[i:i + n] += body[:n] * rng.uniform(0.45, 1)
    return norm(out)
