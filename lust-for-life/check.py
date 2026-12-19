import numpy as np, soundfile as sf, scipy.signal as s


def measure(path):
    x, r = sf.read(path)
    f, t, a = s.stft(x.mean(1), r, nperseg=960, noverlap=912)
    y = np.maximum(0, np.diff(abs(a) ** 0.55, axis=1)).sum(0)
    for j in range(4, round(len(x) / (48000 * 60 / 124)) - 3, 4):
        v = []
        for k in range(j, j + 4):
            z = round(k * (60000 / 124))
            i = y[z - 100 : z + 100].argmax() - 100
            v.append(i)
        print(j // 4, v)


if __name__ == "__main__":
    measure("work/bandbed.wav")
