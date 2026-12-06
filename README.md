# Voice Dataset Recorder (Android)

Offline Android app for collecting **keyword-spotting / wake-word / audio-classification datasets**.
Kotlin · AudioRecord · 16 kHz mono 16-bit PCM WAV · no internet permission, no accounts, no ads.

```
VoiceSamples/
├── Positive/    1.wav 2.wav 3.wav ...   (contains the keyword, e.g. "hey leo")
├── Negative/    1.wav 2.wav ...         (speech without the keyword)
├── Background/  1.wav 2.wav ...         (environmental noise)
└── Silence/     1.wav 2.wav ...         (silence / mic noise floor)
```

The Android project lives in [`android/`](android/). The GitHub Actions workflow is
[`.github/workflows/build.yml`](.github/workflows/build.yml). (The `src/`, `index.html`, `package.json` files
are only a small web overview page and are not needed for the APK – you may delete them.)

---

## 1. Get the APK without Android Studio (GitHub Actions)

1. Create a free account on <https://github.com> and click **New repository** (any name, public or private).
2. Upload **the whole project folder contents** (keep the `.github` and `android` folders at the top level of the repo):
   - Easiest: on the new repo page click **uploading an existing file**, drag all files/folders in, **Commit changes**.
     *(The `.github` folder is hidden on some systems – make sure it is included.)*
   - Or with git:
     ```bash
     git init
     git add .
     git commit -m "Voice Dataset Recorder"
     git branch -M main
     git remote add origin https://github.com/<you>/<repo>.git
     git push -u origin main
     ```
3. Open the **Actions** tab. The workflow **Build VoiceSamples APK** starts automatically on every push
   (or press **Run workflow** to start it manually). It takes about 4–6 minutes.
4. Click the finished run → scroll down to **Artifacts** → download **VoiceSamples-apk**.
   Unzip it: you get **`VoiceSamples.apk`**.

The workflow: checks out the repo → JDK 17 → Android SDK → Gradle 8.7 → runs unit tests →
`assembleDebug` → verifies the APK exists → renames it to `VoiceSamples.apk` → uploads it as an artifact.

## 2. Install on your phone

1. Copy `VoiceSamples.apk` to the phone (USB, Drive, e-mail, …) and open it in a file manager.
2. Android asks to allow installs from this source (Chrome / Files / …) → **Settings → Allow** → go back → **Install**.
   (Debug-signed APKs are normal for side-loading; Play Protect may show a "scan app" prompt – choose *Install anyway* / *Scan*.)
3. Open **Voice Samples**.

## 3. Using the app

1. **One-time storage setup.** On first start tap **Choose storage folder**. Pick e.g. *Documents* (Android 11+ does not allow
   selecting the storage root itself) and tap **Use this folder → Allow**. The app creates
   `VoiceSamples/Positive|Negative|Background|Silence` inside it. The permission is persistent: files survive app restarts and updates,
   and appear in any file manager (e.g. *Internal Storage/Documents/VoiceSamples/Positive/1.wav*).
   If you pick a folder that is already named `VoiceSamples`, that folder is used directly.
2. **Record.** Tap one of the four category buttons → grant microphone permission → **RECORD**.
   A fixed-length recording (default 1 s) is made, a red banner/pulsing dot shows it is active, a progress bar and timer run.
   After success the file is saved as the next number (`1.wav`, `2.wav`, …) and the "next recording" number updates.
   **STOP** cancels the take (nothing saved) – or keeps the shorter take if you enable that in *Settings*.
3. **Review.** *Play last* / *Delete last* (with confirmation) are on the record screen.
4. **Dataset screen.** Counts per category, total, storage used; browse each category, play or delete (with confirmation) individual files;
   **Export entire dataset** → `VoiceSamples.zip`, or **Export this category** → `VoiceSamples_<Category>.zip`
   (the ZIP always contains `VoiceSamples/<Category>/<n>.wav`). You choose where the ZIP is saved.
5. **Settings.** Sample rate (8000–48000 Hz, default 16000; unsupported rates are rejected), duration (0.2–60 s, default 1.0 s),
   STOP behaviour, change storage folder.
   Tip: keep the same rate/duration for a whole dataset.

## 4. Audio / reliability details

| Item | Implementation |
|---|---|
| Capture | `AudioRecord`, `VOICE_RECOGNITION` source (low processing), falls back to `MIC` |
| Format | PCM signed 16-bit little-endian, mono, default 16 000 Hz, canonical 44-byte WAV header |
| Header | Written after capture with the real data length, then **re-read and validated** (RIFF/fmt/data sizes, rate, channels, bits, file length) |
| Clipping | No gain is ever applied. Peak ≥ 32700 shows a warning in the status line |
| Bad input | Initialisation failures, busy microphone, read errors, mic returning only zeros → clear message, **nothing saved** |
| Concurrency | A process-wide guard allows only one recording session; AudioRecord is always released |
| Safe writes | Record to a temp file in the app cache → create `N.wav` in the dataset folder → copy → verify written size == source size; on any error the half-written file is deleted |
| Numbering | `max(existing numeric names in that category) + 1`, starting at 1, computed from the folder on every save (so restarts, deletions and external changes are handled); existing numbers are never reused → nothing is overwritten. Numeric names only, independent per category |
| Leaving the screen | Recording is cancelled and discarded |
| Permissions | Only `RECORD_AUDIO`. No `INTERNET`, no legacy storage permissions (uses the Storage Access Framework) |

## 5. Checking a dataset on your PC / in Python

```bash
python tools/verify_dataset.py VoiceSamples.zip            # or an unzipped VoiceSamples/ folder
python tools/verify_dataset.py VoiceSamples.zip --rate 16000
```
Verifies folder layout, numeric names and that every file is mono / 16-bit / PCM with a correct header.
Loading in Python:

```python
import zipfile, io, soundfile as sf   # pip install soundfile
with zipfile.ZipFile("VoiceSamples.zip") as z:
    for name in z.namelist():
        if name.endswith(".wav"):
            label = name.split("/")[1]               # Positive / Negative / Background / Silence
            audio, sr = sf.read(io.BytesIO(z.read(name)), dtype="int16")
```

## 6. Building locally (optional)

Android Studio: *Open* the `android/` folder, press Run. Command line (JDK 17 + Android SDK with platform 34 / build-tools 34):

```bash
cd android
./gradlew testDebugUnitTest assembleDebug
# APK: android/app/build/outputs/apk/debug/app-debug.apk
```

## 7. What was verified

Built with JDK 17 / Gradle 8.7 / AGP 8.5.2 / Android SDK 34 in a clean environment:

- `./gradlew testDebugUnitTest assembleDebug` → **BUILD SUCCESSFUL**, `app-debug.apk` produced; `aapt` confirms `minSdk 26`, `targetSdk 34`, only `RECORD_AUDIO`, launcher activity present.
- 12 JVM unit tests pass: WAV header fields (16 kHz / mono / 16-bit / data length), WAV file validation (truncated, empty, wrong rate rejected),
  numeric naming (starts at 1, increments, gap-safe, never reuses a number, categories independent, ignores non-numeric files),
  ZIP export (exact `VoiceSamples/{Positive,Negative,Background,Silence}/N.wav` structure, empty-category directory entries, byte-exact valid WAVs).
- The generated test ZIP was checked externally with `tools/verify_dataset.py` (OK), and the checker was confirmed to reject a bad dataset.
- The workflow runs the same Gradle commands that were run above.

**Not verifiable without a physical phone** (no emulator/microphone in the build environment): the live microphone capture,
the Android folder-picker UI and SAF provider behaviour, and persistence across a real app restart. These are implemented defensively
(see table above) — numbering and persistence logic derive everything from the actual folder contents on each save, never from in-memory counters —
but please do a quick smoke test on your phone: record 3 takes in each category, restart the app, record again, then export and run `verify_dataset.py`.

## Project layout

```
android/
├── settings.gradle.kts, build.gradle.kts, gradle.properties, gradlew(.bat), gradle/wrapper/*
└── app/
    ├── build.gradle.kts
    └── src/
        ├── main/AndroidManifest.xml
        ├── main/res/…                       layouts, colors, theme, adaptive icon
        ├── main/java/com/voicesamples/recorder/
        │   ├── MainActivity.kt              four category buttons + one-time folder setup
        │   ├── RecordActivity.kt            record / stop / progress / play / delete last
        │   ├── DatasetActivity.kt           stats, browse, play, delete, export
        │   ├── SettingsActivity.kt          sample rate, duration, folder
        │   ├── WavRecorder.kt               AudioRecord capture → validated temp WAV
        │   ├── WavFormat.kt                 header writer / parser / validator
        │   ├── Numbering.kt                 1.wav, 2.wav … next-number logic
        │   ├── DatasetStorage.kt            Storage Access Framework folder + safe save
        │   ├── ZipExporter.kt               VoiceSamples.zip writer
        │   └── AudioPlayer.kt, RecordingAdapter.kt, AppSettings.kt, Category.kt, Util.kt
        └── test/…                           JVM unit tests
tools/verify_dataset.py                       dataset / ZIP checker
.github/workflows/build.yml                   CI: tests + debug APK + artifact
```
