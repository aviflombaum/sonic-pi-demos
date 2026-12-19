from beats import *
import subprocess

from clock_grid import R, B

# Each point starts a 4/4 bar. Pre-roll keeps the singer's pickup.
maps = {
    "band": [
        143.86,
        146.18,
        148.49,
        150.775,
        153.04,
        155.33,
        157.635,
        159.94,
        162.26,
        164.50,
        166.73,
        168.96,
        171.25,
        173.53,
        175.79,
    ],
    "verse": [41.38, 43.75, 46.12, 48.46, 50.815, 53.14, 55.48, 57.83, 60.20, 62.55],
    "riff": [3.47, 5.895, 8.265, 10.63, 13.005, 15.37],
}


def warp(key, n):
    points = maps[key]
    x = 0
    for part in ["bass", "drums", "other"] if n == "bed" else [n]:
        a, r = sf.read(
            glob.glob(str(src / f"separated/*/*/{part}.wav"))[0], dtype="float32"
        )
        x = x + a
    # Demucs decode includes the MP3 priming samples, unlike the FFmpeg master.
    x = x[round(1105 * r / R) :]
    x = s.resample_poly(x[round(points[0] * r) : round(points[-1] * r)], R, r, axis=0)
    stem = "work/" + key + n
    sf.write(stem + "-in.wav", x, R, subtype="FLOAT")
    Path(stem + ".map").write_text(
        "".join(
            f"{round((p - points[0]) * R)} {round(i * 4 * B)}\n"
            for i, p in enumerate(points)
            if 0 < i < len(points) - 1
        )
    )
    subprocess.run(
        [
            "rubberband",
            "-q",
            "-3",
            "--centre-focus",
            "-M",
            stem + ".map",
            "-D",
            str((len(points) - 1) * 4 * B / R),
            stem + "-in.wav",
            stem + ".wav",
        ],
        check=True,
    )


if __name__ == "__main__":
    x, _ = sf.read(src / "analysis/intro.wav")
    sf.write("work/intro.wav", x[round(0.624 * R) : round(3.114 * R)], R)
    subprocess.run(
        [
            "rubberband",
            "-q",
            "-3",
            "-D",
            str(4 * B / R),
            "work/intro.wav",
            "work/open.wav",
        ],
        check=True,
    )
    for k, n in [
        ("band", "bed"),
        ("band", "other"),
        ("riff", "other"),
    ]:
        warp(k, n)
