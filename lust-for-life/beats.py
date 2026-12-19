import numpy as np, scipy.signal as s, soundfile as sf, glob, os
from pathlib import Path

src = Path.home() / "Music/LustForLife"


def stem(n):
    x, r = sf.read(
        glob.glob(str(src / "separated/*/*" / f"{n}.wav"))[0], dtype="float32"
    )
    return x.mean(axis=1), r


if __name__ == "__main__":
    d, r = stem("drums")
    b, r = stem("bass")
    for start, end in [(5, 11), (42, 60), (144, 174)]:
        x = d[start * r : end * r]
        f, t, a = s.stft(x, r, nperseg=1300, noverlap=1212)
        p = np.maximum(0, np.diff(abs(a) ** 0.6, axis=1)).sum(0)
        for i in s.find_peaks(p, distance=210, prominence=0.25)[0]:
            z = int((t[i] + start) * r)
            note = (
                np.argmax(
                    abs(np.fft.rfft(b[z : z + 14000] * np.hanning(14000), r))[35:140]
                )
                + 35
            )
            print(
                "%6.3f %3d %3d %3d %3d"
                % (
                    t[i] + start,
                    1000 * abs(a[:5, i : i + 40]).max(),
                    1000 * abs(a[5:10, i : i + 40]).max(),
                    1000 * abs(a[80:, i : i + 40]).max(),
                    note,
                )
            )
