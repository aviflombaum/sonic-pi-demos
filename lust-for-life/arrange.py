"""Times in musical bars (1-based). All channels share one sample clock."""

from synth import *
import soundfile as sf, json
from pathlib import Path

L = 4 * B
sections = {
    1: "Intro",
    17: "Groove",
    33: "Break",
    41: "Build",
    49: "Drop I",
    65: "Bridge",
    73: "Hook",
    85: "Lift",
    89: "Drop II",
    105: "Drive",
    113: "Outro",
}
names = ["Kick", "Tops", "Stomp", "Bass", "Guitar", "Iggy", "Band", "FX"]
tracks = {n: np.zeros((N, 2), "f") for n in names}


def put(n, bar, x, g=1, pan=0):
    i = round((bar - 1) * L)
    if x.ndim == 1:
        x = x[:, None]
    if i < 0:
        x = x[-i:]
        i = 0
    count = min(N - i, len(x))
    if count > 0:
        tracks[n][i : i + count] += x[:count] * g * np.sqrt([1 - pan, 1 + pan])


def clip(f, first, end, db, hp=100):
    x = sf.read("work/" + f + ".wav")[0][round(first * L) : round(end * L)]
    x = filt(x, hp)
    return fade(x * 10 ** (db / 20) / x.std(), 260, 1300)


def send(bar, x, amt=0.28):
    for i in range(4):
        x = filt(x, [410, 4900], "band")
        put("FX", bar + (i + 1) * 0.1875, x, amt * 0.54**i, 0.57 * (-1) ** i)


def voice(bar, x, level=1, echo=0.18):
    put("Iggy", bar, x, level)
    if echo:
        send(bar, x, echo)


# Leave the downbeat to the kick. A two-bar reply and a fourth-bar turnaround.
patterns = [
    [
        (2, 0, 1.72),
        (5, 0, 0.9),
        (7, 0, 1.55),
        (10, 7, 1.38),
        (12, 0, 1.36),
        (14, 0, 1.6),
    ],
    [(2, 0, 1.8), (5, 0, 1.4), (8, 0, 2), (11, -5, 1.4), (14, 0, 1.7)],
    [(2, 0, 1.8), (5, 0, 1.4), (7, 12, 1), (10, 7, 1.7), (13, 2, 0.9), (14, 0, 1.6)],
    [(2, 0, 1.8), (6, 0, 1.6), (9, 7, 1.3), (11, 0, 1.75)],
]
for bar in range(1, 129):
    drop = 49 <= bar < 65 or 89 <= bar < 113
    groove = 17 <= bar <= 32 or drop or 65 <= bar <= 68 or 113 <= bar <= 120
    run = bar <= 32 or 49 <= bar <= 72 or bar >= 89
    fill = bar % 8 == 0
    last = bar in (32, 64, 72, 112, 128)
    if run or 39 <= bar <= 46 or 85 <= bar <= 86:
        for k in range(4):
            if bar <= 2 or (last and k >= 3):
                continue
            p = bar + k / 4
            put(
                "Kick",
                p,
                kick,
                (0.62 if bar < 69 or bar > 72 else 0.62 - 0.103 * (bar - 68))
                if run
                else (0.12 + 0.04 * (bar - 39) if bar < 49 else 0.24),
            )
            if k % 2 and 5 <= bar <= 124:
                put("Tops", p - 0.002, claps[bar % 7], 0.24 if run else 0.14)
            if 9 <= bar <= 120:
                put(
                    "Tops",
                    p + 0.125,
                    hats[(bar + k) % 7],
                    0.17 if drop else (0.122 if run else 0.07),
                    0.19,
                )
                if drop or 25 <= bar <= 32:
                    for off, vol in [(0.069, 0.068), (0.195, 0.105)]:
                        put("Tops", p + off, ticks[(bar + k) % 7], vol, -0.32)
                if (bar % 4 == 0 or 105 <= bar <= 112) and k in (1, 2):
                    put("Tops", p + 0.19, rim, 0.105, 0.46)
    if run or 37 <= bar <= 48 or 85 <= bar <= 88:
        for i, step in enumerate([0, 2, 4, 6, 7, 9, 10, 12, 14]):
            if last and step >= 12 or (bar % 4 != 0 and i in [4, 5] and bar > 8):
                continue
            gain = (
                0.19 if 65 <= bar <= 68 else (0.11 if bar <= 8 or bar >= 121 else 0.125)
            )
            put("Stomp", bar + step / 16 - 0.0025, cuts[i], gain, (-1) ** i * 0.14)
    if groove:
        pat = (bar - 1) % 4
        if bar < 25 and pat == 2:
            pat = 0
        for step, n, length in patterns[pat]:
            if fill and step >= 10:
                continue
            if bar >= 89 and bar <= 112 and step == 5:
                n = 12
            x = bass(n, length, 0.55 if drop else 0.27)
            phase = (np.arange(len(x)) / B + step / 4) % 1
            pump = 0.055 + 0.945 * np.clip((phase - 0.06) / 0.32, 0, 1) * np.clip(
                (1 - phase) * 30, 0, 1
            )
            put("Bass", bar + step / 16, x * pump, 0.285)
    if fill and run and not last:
        for i in range(3):
            put("Stomp", bar + 0.75 + i / 16, cuts[2 * i], 0.19, i * 0.29 - 0.29)
# Let the room ring between hits. Keep the original double hits in the exposed bars.
roomrng = np.random.default_rng(880)
for channel in range(2):
    t = time(round(0.54 * R))
    ir = (
        filt(roomrng.normal(size=len(t)), [270, 7700], "band")
        * np.exp(-t * 10)
        * (t > 0.012)
    )
    tracks["Stomp"][:, channel] += (
        0.29 * s.oaconvolve(tracks["Stomp"][:, channel], ir / np.linalg.norm(ir))[:N]
    )
for bar in [1, 2, 3, 4, 5, 6, 7, 8, 125, 126, 127, 128]:
    i = round((bar - 1) * L)
    x = sf.read("work/open.wav")[0]
    x = filt(x, 76 if bar <= 2 else 150)
    x = fade(x, 50, 400)
    tracks["Stomp"][i : i + len(x)] *= 0.2
    put("Stomp", bar, x, (0.128 if bar <= 2 else 0.068) / x.std())
# Groove riff and dry punctuation cut from the same warped guitar take.
riff = clip("riffother", 1, 3, -24, 290)
stab = clip("riffother", 2, 2.12, -23, 320)
for bar in (13, 25, 53, 61, 65, 93, 101, 109, 113):
    put("Guitar", bar, riff, 0.85)
for bar in (16, 20, 24, 28, 32, 52, 56, 60, 68, 92, 96, 100, 104, 108, 116, 120):
    for offset in (0.125, 0.375, 0.625):
        put(
            "Guitar",
            bar + offset,
            stab,
            0.85 if offset == 0.375 else 0.59,
            offset - 0.4,
        )
    send(bar + 0.625, stab)
# The singer is never time-stretched. Anchor one stressed syllable per take
# and let the breaths and releases land in the gaps between lines.
import glob

v, vr = sf.read(glob.glob(str(src / "separated/*/*/vocals.wav"))[0], dtype="float32")
v = filt(s.resample_poly(v, R, vr, axis=0), 92)
original, _ = sf.read(src / "analysis/original.wav", dtype="float32")


def sing(bar, a, anchor, z, db=-19, echo=0.12):
    x = v[round(a * R) : round(z * R)].copy()
    # Restore a little of the original high end and room around the release.
    start = round(a * R) - 1105
    x += 0.12 * filt(original[start : start + len(x)], 2600)
    x *= 10 ** (db / 20) / x.std()
    fade(x, round(0.06 * R), round(0.135 * R))
    voice(bar - (anchor - a) * R / L, x, 1, echo)


def call(bar, db=-18.4):
    sing(bar, 158.83, 160.08, 161.39, db, 0.19)


def reply(bar, db=-19):
    sing(bar, 165.78, 166.99, 167.925, db, 0.15)


def sweep(bar, x, gains):
    env = np.interp(np.arange(len(x)) / L, *zip(*gains))
    put("Band", bar, x * env[:, None])


def air(start, end):
    # One continuous instrument and hat pulse across the break and build.
    for j in range(start, end, 2):
        pct = (j - start) / (end - start)
        put("Guitar", j, filt(riff, 750 + 3500 * pct**2, "low"), 0.65 + 0.25 * pct)
        for k in range(8):
            put("Tops", j + k / 4 + 0.125, ticks[k % 7], 0.086 + 0.035 * pct, 0.22)
            if k % 2 and j < 37:
                put("Stomp", j + k / 4, cuts[1], 0.105)


# A single foreshadowing vocal, then space.
sing(24, 62.00, 64.44, 66.1, -19, 0.16)
air(33, 49)
sing(33, 43.28, 43.82, 47.42, -19, 0.13)
sing(37, 48.02, 50.8, 54.75, -18.8, 0.16)
# Introduce the band under the break. Keep it rolling into the first build.
other = clip("bandother", 1, 13, -23, 240)
sweep(33, other, [(0, 0.12), (4, 0.46), (7, 0.66), (10, 0.76), (12, 0)])
sing(41, 56.7, 58.21, 59.18, -19, 0.22)
reply(45, -18.9)
call(49, -18)
sing(57, 108.28, 109.54, 110.58, -19, 0.27)
sing(63, 62, 64.44, 66.15, -19, 0.1)
# Transition by revealing the instruments behind the vocal before the full hook.
lead = clip("bandother", 1, 5, -23, 220)
for j in (65, 69):
    sweep(
        j,
        lead,
        [
            (0, 0.28 if j == 65 else 0.62),
            (3, 0.72 if j == 65 else 0.94),
            (4, 0.58 if j == 65 else 0.08),
        ],
    )
# Let the guitar lead the singer into the bridge.
for j in (69, 71):
    put("Guitar", j, filt(riff, 1250 if j == 69 else 2400, "low"), 0.54)
sing(67, 68.65, 69.91, 70.99, -20, 0.23)
band = clip("bandbed", 0, 13.6, -17.3, 48)
sweep(
    72,
    band,
    [
        (0, 0),
        (0.5, 0.48),
        (1, 0.77),
        (3, 0.9),
        (5, 1),
        (9, 1.03),
        (11, 1.27),
        (13, 1.46),
        (13.6, 0),
    ],
)
sing(73, 145.73, 146.19, 149.68, -19.4, 0.12)
sing(77, 150.38, 155.59, 156.89, -18.55, 0.1)
call(79)
sing(81, 163.32, 164.61, 165.71, -18.3, 0.1)
reply(82)
sing(83, 167.96, 169.17, 172.19, -18.3, 0.14)
# Carry the same band figure through the last four bars and under the drop.
for j in (85, 89):
    x = clip("bandother", 5, 9, -23, 270)
    sweep(
        j, x, [(0, 0.32 if j == 85 else 0.56), (3, 0.61 if j == 85 else 0.34), (4, 0)]
    )
# Keep the live rhythm section audible through the lift.
sweep(
    85, clip("bandbed", 5, 9, -21, 210), [(0, 0.2), (0.6, 0.81), (2, 0.53), (3.65, 0)]
)
call(89, -17.9)

sing(101, 150.38, 155.59, 156.87, -18.6, 0.15)
sing(105, 108.29, 109.54, 110.56, -19, 0.24)

# Short room reflections behind the dry center, leaving consonants intact.
for c in range(2):
    t = time(R)
    ir = filt(noise(t), [380, 6100], "band") * np.exp(-t * 6.4) * (t > 0.032)
    tracks["FX"][:, c] += (
        0.14 * s.oaconvolve(tracks["Iggy"][:, c], ir / np.linalg.norm(ir))[:N]
    )
for start, end in [(41, 49), (85, 89)]:
    for bar in range(start, end):
        left = end - bar
        step = 4 if left > 4 else 2 if left > 2 else 1
        for j in range(0, 16, step):
            put(
                "Tops",
                bar + j / 16,
                claps[j % 7],
                (0.036 + 0.09 / (left)) * (0.73 if j % 2 else 1),
            )
    t = time(round((end - start) * L - B))
    put("FX", start, filt(noise(t), [950, 8600], "band") * (t / t[-1]) ** 2, 0.055)
for bar in [17, 33, 49, 65, 89, 105, 113]:
    t = time(round(B * 5))
    put("FX", bar, filt(noise(t), [1900, 12200], "band") * np.exp(-t * 2.3), 0.069)
for bar in (49, 89, 129):
    stop = round((bar - 1) * L)
    for n, x in tracks.items():
        if n in ("FX", "Iggy", "Band") and bar != 129:
            continue
        i = stop - round(B)
        x[i - 1600 : i] *= np.linspace(1, 0, 1600)[:, None]
        x[i:stop] = 0
session = dict(sections=[dict(bar=b, name=n) for b, n in sections.items()], tracks=[])
mix = np.zeros_like(tracks["Kick"])
for (n, x), color in zip(
    tracks.items(),
    [
        "#fd765b",
        "#f4bf68",
        "#ed9271",
        "#a49aff",
        "#51c3b1",
        "#f58fbe",
        "#90caff",
        "#b0cc74",
    ],
):
    file = f"tracks/{n}.flac"
    print(n, round(float(abs(x).max()), 3))
    assert abs(x).max() < 1
    sf.write(file, x, R, subtype="PCM_16")
    mix += x
    y = np.maximum.reduceat(
        abs(x).max(1), np.linspace(0, N, 4096, endpoint=False, dtype=int)
    )
    session["tracks"].append(
        dict(
            name=n,
            file=file,
            color=color,
            peaks=(y / y.max()).round(3).astype(float).round(3).tolist(),
        )
    )
Path("session.json").write_text(json.dumps(session))
sf.write("renders/V3.wav", 0.87 * np.tanh(mix * 1.22 / 0.87), R, subtype="PCM_24")
