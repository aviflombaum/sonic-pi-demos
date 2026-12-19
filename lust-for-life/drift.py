from warp import *


def envelope(x):
    return np.sqrt(np.mean(x[: len(x) // 480 * 480].reshape(-1, 960) ** 2, 1))


def check(key, n):
    x, r = sf.read("work/" + key + n + "-in.wav")
    y, r = sf.read("work/" + key + n + ".wav")
    p = maps[key]
    orig = np.interp(
        np.interp(
            np.arange(len(y) // 480) / (24000 / 124),
            np.arange(len(p)),
            np.array(p) - p[0],
        )
        * 100,
        np.arange(len(x) // 480),
        envelope(x),
    )
    a = envelope(y)
    for j in range(0, len(a) - 175, 188):
        z = orig[j : j + 180]
        t = np.pad(a, 80)[j : j + 340]
        c = np.array([np.corrcoef(z, t[i : i + 180])[0, 1] for i in range(161)])
        assert abs(c.argmax() - 80) <= 1, (key, n, j, c.argmax() - 80)
        print(c.argmax() - 80, end=" ")
    print()


for k, n in [
    ("band", "bed"),
    ("band", "other"),
    ("riff", "other"),
]:
    check(k, n)
