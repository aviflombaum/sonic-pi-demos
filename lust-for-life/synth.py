from beats import src
import numpy as np, scipy.signal as s, scipy.io.wavfile as w
from functools import lru_cache

from clock_grid import R, B, N

rng = np.random.default_rng(372)
tau = 2 * np.pi


def filt(x, f, kind="high", order=2):
    return s.sosfilt(s.butter(order, f, kind, fs=R, output="sos"), x, axis=0)


def time(n):
    return np.arange(n) / R


def unit(x):
    return x / abs(x).max()


def noise(t):
    return rng.normal(size=len(t))


def fade(x, n=100, m=500):
    x[:n] *= np.linspace(0, 1, n).reshape((n,) + (1,) * (x.ndim - 1))
    x[-m:] *= np.linspace(1, 0, m).reshape((m,) + (1,) * (x.ndim - 1))
    return x


t = time(round(B))
# Swept kick with a short hard beater and a long sub tail.
p = tau * (49 * t + 2.1 * (1 - np.exp(-42 * t)) + 0.49 * (1 - np.exp(-600 * t)))
env = (1 - np.exp(-t * 3800)) * np.exp(-8.5 * t - (t / 0.183) ** 4)
kick = unit(
    np.tanh(
        (np.sin(p) + 0.19 * np.sin(2 * p + 0.16) * np.exp(-16 * t)) * 1.6 * env
        + 0.135 * filt(noise(t), 2700) * np.exp(-670 * t)
    )
)
claps = []
hats = []
ticks = []
for i in range(7):
    clap = np.zeros_like(t)
    for onset in [0, 0.009, 0.016, 0.024]:
        tt = np.maximum(0, t - onset)
        clap += (
            filt(noise(t), [870, 7400], "band")
            * (tt > 0)
            * np.exp(-tt * (28 if onset == 0.024 else 210))
        )
    clap += 0.22 * np.sin(tau * (188 * t + 0.6 * (1 - np.exp(-40 * t)))) * np.exp(
        -27 * t
    ) + 0.22 * filt(noise(t), [1200, 6300], "band") * np.exp(-12 * t)
    claps.append(unit(fade(np.tanh(1.65 * clap), 15)))
    ring = sum(np.sign(np.sin(tau * t * f)) for f in [417, 552, 633, 893, 1171, 1663])
    h = filt(noise(t) + 0.28 * ring, [6500, 15800], "band", 3)
    hats.append(unit(fade(np.tanh(1.15 * h) * np.exp(-t * (12 + i)), 18)))
    ticks.append(
        unit(
            fade(
                filt(noise(t), [8100, 15120], "band")
                * np.exp(-t * 78)
                * (1 - np.exp(-t * 500)),
                13,
            )
        )
    )
rim = unit(
    fade(
        (np.sin(tau * 860 * t) + 0.63 * np.sin(tau * 1280 * t) + noise(t) * 0.42)
        * np.exp(-89 * t),
        17,
    )
)
_, raw = w.read(str(src / "analysis/intro.wav"))
raw = filt(raw / 32768, 135)
raw = np.tanh(raw * 0.31 / raw.std())
cuts = []
for i, sec in enumerate([0.63, 0.94, 1.255, 1.555, 1.765, 2.07, 2.175, 2.485, 2.79]):
    start = int((sec - 0.006) * R)
    cuts.append(
        fade(
            raw[start : start + int(B * (0.2 if i in [3, 5] else 0.46))].copy(),
            155,
            1330,
        )
    )


# A compact mono bass with a driven, plucked upper register.
@lru_cache(None)
def bass(note, length, bright):
    f = 55 * 2 ** (note / 12)
    t = time(int(B * length / 4))
    p = tau * (t * f + 0.087 * (1 - np.exp(-90 * t)))
    body = np.sin(p) + (
        0.38 * np.sin(2 * p + 0.16) + 0.23 * np.sin(3 * p) + 0.13 * np.sin(5 * p)
    ) * np.exp(-t * 9)
    grit = np.tanh(3.7 * (body + 0.2 * s.sawtooth(p))) * np.exp(-t * 7)
    voice = np.tanh(1.22 * body) + bright * filt(filt(grit, 180), 1600, "low")
    return fade(voice * np.exp(-t * 2.7), 150, 1050)
