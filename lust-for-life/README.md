# Iggy Pop — Lust for Life (work in progress)

Astra63’s 124 BPM remix runs for 4:07.74. Python builds the arrangement and a local browser mixer lets you audition each of its eight tracks.

**This repository contains the source only.** Playback needs the generated `session.json` and `tracks/` files. The original recordings, separated stems and rendered audio stay local.

## Build the session

Run `bash rebuild.sh` from this directory. The scripts expect the following local setup.

- `~/Music/LustForLife/.venv/bin/python` with NumPy, SciPy and SoundFile
- `~/Music/LustForLife/analysis/original.wav` and `intro.wav`
- Demucs stems under `~/Music/LustForLife/separated/<model>/<track>/`
- Rubber Band and FFmpeg on your PATH

## Listen and mix

On macOS, double-click **Open Studio.command**. Alternatively, run `python3 serve.py` and open http://127.0.0.1:8128. Leave the server running while using the mixer.

The build writes `V3.mp3` and the 24-bit master `V3.wav` to `renders/`, along with three shorter previews of the groove, break and hook transition.

Select a section and toggle Loop. Click adds a monitor-only metronome. Solo Kick and Stomp to check attacks, then add Bass. Cut silences one lane in the selected section. Mute, Solo, fader and ±250 ms offsets apply across the song. Negative moves earlier. The waveform shows the original timing. Edits stay in this browser. Section WAV and Export WAV print the audible tracks at 16-bit / 48 kHz. Reset mix clears local edits.

## Production notes

The 124 BPM grid uses absolute rounded frame positions at 48 kHz. The first break starts at 1:01.94, the build at 1:17.42, and drop I at 1:32.90. The guitar bridge starts at 2:03.87. The band fades in under the bridge before the hook at 2:19.35 and carries over into the lift. Drop II lands at 2:50.32.

Only the instruments are warped. The vocal uses native-speed takes with an anchor inside each phrase. In arrange.py, sing takes a destination bar, source start, stressed syllable and source end in seconds, then level and echo amount. The source clock for these points is the Demucs vocal file. For band and guitar warp markers the clock is the FFmpeg decode, with the Demucs decoder offset corrected in warp.py.

Adjust source landmarks in warp.py, event placements and dynamics in arrange.py, sound design in synth.py. After editing, rebuild the session and reload the page.

drift.py compares each warped bar with the expected source amplitude envelope at 10 ms resolution. check.py reports the strongest nearby transient in milliseconds, which can include intentional syncopation. verify.py checks drop positions and compares the reconstructed mix to the WAV. These measurements cannot evaluate vocal intelligibility or groove by ear.

[Live’s warp marker approach](https://www.ableton.com/en/manual/audio-clips-tempo-and-warping/) informed the variable tempo map. [Rubber Band](https://www.breakfastquay.com/rubberband/) performs the stretch. [Westend's production walkthrough](https://www.youtube.com/watch?v=QBItQSpSdnU) is a reference for building from drums and bass to arrangement.
