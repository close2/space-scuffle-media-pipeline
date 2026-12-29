"""The first method: single events cut out of the audio track of Flow clips.

Each recipe gets a Clip (origins) and a seeded generator and returns the raw signal; make_trial.py finishes it. The start
times were read from the spectrograms of look.py; `onset` then finds the exact first sample.
"""
import numpy as np

from dsp import SR, band, drive, fade, gate, lay, lift_tail, norm, onset, peak_eq, pitch, shelf


def gauss_tracer(c, rng):
    """One shot of a small rifle, its long decay shortened (time constant 60 ms), upper edge softened."""
    x = norm(onset(c.flow("gauss_a", 1.05, 0.4), 11))
    x = shelf(band(x, lo=110), 4500, -4)
    return x * np.exp(-np.arange(len(x)) / SR / 0.06)


def railgun_siege(c, rng):
    """The relay clack, 0.12 s of the charge, then the blast: two cuts of one clip joined, the wait between them taken
    out; the blast's upper mids lifted so that small loudspeakers carry it."""
    clack = onset(c.flow("railgun_b", 0.28, 0.24), 10)[:int(0.13 * SR)]
    blast = onset(c.flow("railgun_b", 1.17, 1.3), 10)
    full = np.abs(blast).max()
    blast = shelf(blast, 350, 5) * np.exp(-np.arange(len(blast)) / SR / 0.55)
    return lay(1.35, (fade(clack, 0.03) / full, 0, 6), (blast / full, 0.12, 0))


def plasma_bolt(c, rng):
    """The pop and rising wet bloop of an electric drop."""
    x = onset(c.flow("plasma_b", 0.50, 0.5), 6)
    return norm(band(x, lo=90)) * np.interp(np.arange(len(x)) / SR, [0, 0.18, 0.28], [1, 1, 0.2])


def acid_spit(c, rng):
    """A hollow pressed pop out of the shell, a squelch on it and the small wet bubbles of a spit behind: three clips."""
    pop = norm(onset(c.flow("acid_b", 0.60, 0.3), 10)) 
    pop = pop * np.exp(-np.arange(len(pop)) / SR / 0.05)
    squelch = norm(onset(gate(c.flow("acid_d", 2.19, 0.22), -35), 12))
    spit = norm(onset(gate(c.flow("acid_c", 0.15, 0.40), -35), 12))
    return lay(0.40, (pop, 0, -6), (squelch, 0.002, -1), (shelf(spit, 6000, -4), 0.012, -2))


def claw_rake(c, rng):
    """The rakes of three strikes of one clip set close together, like three blades of one claw; lowered by a third of
    an octave and dulled, because thirty may sound at once."""
    clip = shelf(band(c.flow("claw_a"), lo=250), 4500, -9)
    cuts = [norm(onset(clip[int(a * SR):int((a + 0.10) * SR)], 14)) for a in (0.51, 1.28, 2.24)]
    layers = [(fade(norm(pitch(x, 0.8)), 0.05), at, g) for x, at, g in zip(cuts, (0.0, 0.04, 0.078), (-2, -3, 0))]
    return lay(0.26, *layers)


def rocket_hit(c, rng):
    """The blast of a small charge, faded early."""
    x = norm(onset(c.flow("rocket_a", 1.15, 0.9), 16))
    return shelf(x, 350, 5) * np.exp(-np.arange(len(x)) / SR / 0.22)


def glass_shatter(c, rng):
    """One thin sphere bursting: the pop lowered by 5 dB, the splinters after it raised by up to 17 dB and freed of low
    rumble, so that they are heard in a fight."""
    x = norm(onset(c.flow("glass_a", 0.19, 0.8), 14))
    tail = lift_tail(band(x, lo=1800), 0.02, 0.14, 17)
    cross = np.interp(np.arange(len(x)) / SR, [0.012, 0.035], [0, 1])
    return x * (1 - cross) * 10 ** (-5 / 20) + tail * cross


def alert_base_attack(c, rng):
    """One struck crystal glass of the clip, lowered by a fourth and set three times; the third stroke a fifth higher, its hum an octave lower
    mixed under each for body."""
    bell = norm(onset(c.flow("alert_c", 1.24, 1.4), 14))
    bell = pitch(bell, 0.75)
    n = np.arange(len(bell)) / SR
    low = pitch(bell, 0.5)[:len(bell)]
    short = norm(bell + 0.35 * low) * np.exp(-n / 0.16)
    high = pitch(bell + 0.35 * low, 1.5)
    high = norm(high) * np.exp(-np.arange(len(high)) / SR / 0.35)
    return lay(1.05, (short, 0, -1), (short, 0.19, -1), (high, 0.38, 0))


def ui_click(c, rng):
    """One glass bead touching a plate, damped after 20 ms and softened."""
    x = norm(onset(c.flow("click_b", 0.80, 0.09), 25))
    return shelf(x, 6000, -5) * np.exp(-np.arange(len(x)) / SR / 0.016)


def select_pulse_bot(c, rng):
    """A servo of one clip, its start and its run-down joined, stopped by a knock, answered by keyed radio static."""
    servo = c.flow("pulse_d", 0.38, 0.17)
    down = c.flow("pulse_d", 0.72, 0.16)
    knock = norm(onset(c.flow("claw_b", 1.28, 0.12), 12))
    key = norm(onset(c.flow("pulse_c", 1.72, 0.06), 12))
    static = norm(c.flow("pulse_c", 1.95, 0.13))
    level = np.abs(servo).max()
    ramp = np.linspace(0, 1, int(0.03 * SR))
    down[:len(ramp)] *= ramp
    servo = fade(servo, 0.03, 1)
    return lay(0.66, (servo / level, 0, -2), (down / level, 0.14, -2), (knock, 0.285, -4),
               (key, 0.40, -8), (static, 0.42, -7), (fade(static[:int(0.05 * SR)], 0.01), 0.575, -9))


def select_razor_mantis(c, rng):
    """A rattle of mandibles, lowered a little and evened by soft saturation, and one blade drawn past another: two clips."""
    chitter = norm(onset(gate(band(c.flow("mantis_c", 1.09, 0.32), lo=500), -40), 14))
    chitter = norm(shelf(drive(norm(pitch(chitter, 0.85)), 5), 6000, -7))
    blade = norm(onset(c.flow("mantis_a", 2.40, 0.5), 12))
    return lay(0.62, (fade(chitter, 0.04), 0, 0), (shelf(blade, 6000, -7), 0.32, -5))


def select_crypt_stalker(c, rng):
    """The second, short snarl with its breath; its slow swell cut off."""
    return norm(onset(c.flow("snarl_b", 1.68, 0.64), 12))
