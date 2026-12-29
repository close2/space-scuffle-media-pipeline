"""The second method: sounds built from CC0 recordings and physical-modelling synthesis (synth.py).

Each recipe gets a Clip (origins) and a seeded generator and returns the raw signal; make_trial.py finishes it.
"""
import numpy as np

import synth as S
from dsp import SR, band, decay, drive, fade, gate, lay, noise, norm, onset, peak_eq, pitch, shelf, t

GUNS = "Prepared_SFX_Library/Prepared SFX Library/"


def gauss_tracer(c, rng):
    """Three quick light rounds: only the reflection-free first 70 ms of a close shot, dulled, plus a coil zip."""
    shot = onset(c.pack(GUNS + "Savage 10 .300 Blackout/T_27P.wav", 0.93, 0.13))
    shot = shelf(band(shot, lo=220, hi=6500), 3000, -4)
    layers = []
    for k, at in enumerate((0.0, 0.066, 0.132)):
        n = pitch(shot, 1.12 + 0.05 * rng.uniform(-1, 1) + 0.02 * k)[:int(0.075 * SR)]
        n = n * np.exp(-np.arange(len(n)) / SR / 0.022)
        layers.append((fade(norm(n), 0.02), at, [-1.5, 0, -2.5][k]))
        zip_ = S.bubble(rng, 0.07, 3400, 900, 0.018, 0.012) * (1 + 0.6 * np.sign(np.sin(2 * np.pi * 240 * t(0.07))))
        layers.append((norm(band(zip_, lo=500, hi=6000)), at + 0.002, -14))
        layers.append((norm(S.boom(rng, 0.07, 260, 130, 0.014, 0.012)), at, -14))
    layers.append((S.crackle(rng, 0.09, 260, 2500, 9000, 0.03), 0.14, -23))
    return drive(lay(0.27, *layers), 1.2)


def railgun_siege(c, rng):
    """Relay click with a 90 ms charge, then a cannon recording lowered by eight semitones over a synthetic sub blast."""
    relay = onset(c.pack("100-CC0-wood-metal-SFX/metal_hit_01.ogg"))[:int(0.08 * SR)]
    relay = fade(norm(band(relay, lo=500)) * decay(0.08, 0.02, 0.0001)[:len(relay)], 0.02)
    whine = t(0.10)
    whine = np.sin(2 * np.pi * np.cumsum(300 + 1500 * (whine / 0.1) ** 2) / SR) * (whine / 0.1) ** 1.5
    whine = fade(whine * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 100 * t(0.10)))), 0.004)
    shot = norm(onset(c.pack(GUNS + "1917/B_24P.wav"), 20))[:int(0.09 * SR)]
    cannon = norm(onset(c.pack("25-CC0-bang-sfx/cannon_01.ogg"), 20))
    cannon = norm(band(pitch(cannon, 0.62), hi=3800))
    crunch = norm(shelf(onset(c.pack("sci-fi-sfx/explosion_02.ogg"), 16), 2500, -4))
    rumble = norm(band(noise(1.25, rng), lo=35, hi=210, order=2)) * decay(1.25, 0.36, 0.03)
    dirt = S.crackle(rng, 0.8, 60, 400, 3500, 0.3)
    return drive(lay(1.35, (relay, 0, -7), (norm(band(whine, hi=5000)), 0.004, -20), (fade(shot, 0.04), 0.105, -4),
                     (S.boom(rng, 1.2, 150, 46, 0.26, 0.07, 2.6), 0.105, -6), (cannon, 0.106, 0), (crunch, 0.106, -4),
                     (rumble, 0.12, -10), (dirt, 0.2, -31)), 1.6)


def plasma_bolt(c, rng):
    """Two gliding droplets with ring modulation, a wet pop in front and a short fizz behind."""
    body = S.bubble(rng, 0.40, 260, 610, 0.085, 0.045) + 0.55 * S.bubble(rng, 0.40, 410, 930, 0.06, 0.05)
    body *= 1 + 0.45 * np.sin(2 * np.pi * np.cumsum(92 - 40 * t(0.40) / 0.4) / SR)
    wet = c.pack("water-splash-slime-sfx/slime_07.ogg")
    wet = norm(pitch(onset(wet, 14), 0.8))[:int(0.13 * SR)]
    gulp = S.swept_noise(rng, 0.16, 500, 1700, 0.05, 7) * decay(0.16, 0.05, 0.001)
    fizz = S.crackle(rng, 0.3, 420, 1800, 7500, 0.09)
    low = S.boom(rng, 0.4, 170, 80, 0.045, 0.03)
    return drive(lay(0.42, (norm(body), 0, -2), (fade(wet, 0.05), 0, -7), (norm(gulp), 0, -11), (fizz, 0.02, -19),
                     (low, 0, -8)), 1.3)


def acid_spit(c, rng):
    """A recorded spit behind a hollow shell pop; two slime layers give the wet end."""
    spit = norm(onset(c.pack("80-CC0-creature-SFX_0/spit_03.ogg"), 18))
    spit = peak_eq(shelf(pitch(spit, 0.86), 6000, -5), 900, 5, 1.2)
    slime = norm(onset(c.pack("water-splash-slime-sfx/slime_02.ogg"), 14))[:int(0.32 * SR)]
    shell = S.modes(np.array([310, 540, 860, 1370]), [0.022, 0.016, 0.011, 0.007], [1, 0.8, 0.5, 0.3], 0.12, rng)
    press = S.swept_noise(rng, 0.2, 2600, 700, 0.06, 2.5) * decay(0.2, 0.05, 0.001)
    return drive(lay(0.40, (spit, 0, -1), (norm(shell), 0, -6), (fade(slime, 0.1), 0.03, -9), (norm(press), 0, -9)), 1.4)


def claw_rake(c, rng):
    """Horn over ribs: modelled dry ticks over a recorded beetle rattle and a dulled scrape."""
    ticks = S.chitin_ticks(rng, 0.21, 11, 1250, 0.85)
    bug = norm(onset(c.pack("80-CC0-creature-SFX_0/bug_02.ogg"), 18))[:int(0.12 * SR)]
    bug = shelf(band(pitch(bug, 0.8), lo=300, hi=6500), 3000, -6)
    scrape = c.freesound(413720, 0.10, 0.2)
    scrape = norm(shelf(band(scrape, lo=450, hi=6000), 2600, -7)) * np.sin(np.linspace(0.5, np.pi, int(0.2 * SR))) ** 1.3
    knock = S.modes(np.array([420, 780, 1190]), [0.012, 0.008, 0.005], [1, 0.6, 0.4], 0.06, rng)
    return lay(0.26, (ticks, 0, 0), (fade(norm(bug), 0.03), 0, -4), (scrape, 0.005, -7), (norm(knock), 0, -6))


def rocket_hit(c, rng):
    """A small recorded charge, shortened, over a round low thump; grit falls behind it."""
    bang = norm(onset(c.pack("sci-fi-sfx/explosion_02.ogg"), 16))
    body = norm(onset(c.pack("25-CC0-bang-sfx/bang_04.ogg"), 16))[:int(0.5 * SR)]
    body = norm(shelf(body, 3000, -5) * np.exp(-np.arange(len(body)) / SR / 0.13))
    grit = norm(onset(c.pack("sfx_breaking_and_falling/bfh1_rock_falling_02.ogg"), 16))[:int(0.45 * SR)]
    grit = norm(shelf(grit, 4000, -4)) * np.linspace(1, 0, len(grit)) ** 1.5
    return drive(lay(0.68, (bang, 0, -5), (body, 0, 0), (S.boom(rng, 0.5, 170, 62, 0.09, 0.04), 0, -9),
                     (grit, 0.11, -18)), 1.4)


def glass_shatter(c, rng):
    """The modelled bubble over the pop of a real halogen bulb and thin recorded splinters."""
    sphere = S.glass_sphere(rng, 0.68)
    bulb = norm(onset(c.freesound(167695, 0.70, 0.35), 20))
    bulb = norm(band(bulb, lo=500) * decay(0.35, 0.05, 0.0001)[:len(bulb)])
    splinters = norm(onset(c.pack("sfx_breaking_and_falling/bfh1_glass_breaking_03.ogg")))
    splinters = band(pitch(splinters, 1.08), lo=1800)
    return lay(0.72, (norm(sphere), 0, -2), (bulb, 0, -4), (splinters, 0.001, -6))


def alert_base_attack(c, rng):
    """Three firm strokes on glass bells, D6 D6 A6, with a low glass body so that they carry over a battle."""
    d, a = 1174.66, 1760.0
    layers = []
    for f, at, g, tau in ((d, 0.0, -1.5, 0.11), (d, 0.19, -1.5, 0.11), (a, 0.38, 0, 0.19)):
        layers.append((S.glass_bell(f, 0.7, tau, rng), at, g))
        layers.append((S.glass_bell(f / 2, 0.6, tau * 0.8, rng, 0.1), at, g - 9))
    return lay(1.05, *layers)


def ui_click(c, rng):
    """A fingertip on thin glass: four strongly damped partials, darker than a bell, and a trace of skin noise."""
    body = S.modes(np.array([2093, 3420, 5150, 7480]), [0.0085, 0.0055, 0.0035, 0.002], [1, 0.5, 0.28, 0.1], 0.06, rng)
    n = int(0.0005 * SR)
    body[:n] *= np.linspace(0, 1, n)
    skin = band(noise(0.06, rng), lo=700, hi=4500) * decay(0.06, 0.003, 0.0004)
    return lay(0.06, (norm(body), 0, 0), (norm(skin), 0, -13))


def select_pulse_bot(c, rng):
    """A recorded motor spinning up, stopped by a latch, answered by a recorded radio squelch."""
    motor = c.freesound(723999, 0.06, 0.34)
    motor = norm(shelf(band(pitch(motor, 0.92), lo=180, hi=9000), 3500, -7))
    env = np.minimum(1, np.arange(len(motor)) / SR / 0.012) * np.clip((0.33 - np.arange(len(motor)) / SR) / 0.03, 0, 1)
    latch = norm(onset(c.pack("100-CC0-wood-metal-SFX/metal_close_01.ogg"), 14))[:int(0.09 * SR)]
    squelch = norm(band(c.freesound(522164, 0, 0.08), lo=450, hi=3400))
    static = norm(band(c.freesound(524204, 0.5, 0.14), lo=450, hi=3400))
    return lay(0.66, (motor * env, 0, -3), (fade(shelf(latch, 4000, -5), 0.04), 0.31, -4),
               (fade(squelch, 0.01), 0.41, -6), (fade(static, 0.1), 0.485, -11))


def select_razor_mantis(c, rng):
    """A quick accelerating chitter of recorded beetle and modelled chitin, then two blades drawn past each other."""
    bug = norm(onset(c.pack("80-CC0-creature-SFX_0/bug_02.ogg"), 18))[:int(0.115 * SR)]
    ticks = S.chitin_ticks(rng, 0.30, 15, 2300, 0.8)
    voice = c.pack("80-CC0-creature-sfx-2/bug_10.ogg")
    voice = norm(pitch(onset(voice, 18), 1.1))[:int(0.26 * SR)]
    blade = c.freesound(351366, 0.42, 0.28)
    blade = norm(shelf(onset(blade, 18), 7000, -4))
    return lay(0.62, (fade(norm(bug), 0.02), 0, -3), (fade(norm(pitch(bug, 1.18)), 0.02), 0.12, -4), (ticks, 0, -3),
               (fade(voice, 0.08), 0.01, -8), (fade(blade, 0.15), 0.30, -5))


def select_crypt_stalker(c, rng):
    """A recorded dog snarl lowered and roughened, doubled by a monster snarl, with breath on top."""
    dog = norm(onset(c.pack("dog_0/dog/dog-snarl.flac"), 14))
    dog = norm(peak_eq(pitch(dog, 0.90), 1100, 6, 1.0))[:int(0.62 * SR)]
    beast = norm(onset(c.pack("monster-snarl-5.ogg", 0.30, 1.0), 14))[:int(0.60 * SR)]
    rough = 1 + 0.35 * np.sign(np.sin(2 * np.pi * np.cumsum(34 + 10 * t(0.62)) / SR))
    breath = S.swept_noise(rng, 0.6, 1500, 2600, 0.2, 1.8) * np.sin(np.linspace(0.4, np.pi, int(0.6 * SR)))
    x = lay(0.64, (dog * rough[:len(dog)], 0, -4), (beast, 0, -2), (norm(breath), 0, -15))
    env = np.interp(np.arange(len(x)) / SR, [0, 0.02, 0.18, 0.40, 0.64], [0.75, 1, 1, 0.6, 0])
    return drive(x * env, 1.6)
