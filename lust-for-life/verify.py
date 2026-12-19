import numpy as np, soundfile as sf, json
from pathlib import Path

session = json.loads(Path("session.json").read_text())
x, r = sf.read("renders/V3.wav", dtype="float32")
assert r == 48000 and x.shape == (round(512 * 60 * r / 124), 2)
y = np.zeros_like(x)
for t in session["tracks"]:
    z, sr = sf.read(t["file"], dtype="float32")
    assert z.shape == x.shape and sr == r and np.isfinite(z).all()
    if t["name"] == "Kick":
        for bar in (49, 89):
            i = round((bar - 1) * 240 * r / 124)
            assert abs(z[i : i + 32]).max() > 0.05 and not np.any(
                z[i - round(60 * r / 124) : i]
            )
            print("Kick at bar", bar, "sample", i)
    y += z
error = abs(0.87 * np.tanh(y * 1.22 / 0.87) - x)
print("Peak reconstruction error", error.max())
assert error.max() < 0.0004
