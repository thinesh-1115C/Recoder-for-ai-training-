#!/usr/bin/env python3
"""Verify a VoiceSamples dataset (folder or VoiceSamples.zip) exported by the app.

Checks, using only the Python standard library:
  * folder structure  VoiceSamples/{Positive,Negative,Background,Silence}/
  * purely numeric, gap-tolerant names (1.wav, 2.wav, ...) and no stray files
  * every file is PCM, signed 16-bit, mono, with a consistent sample rate and a correct header

Usage:  python tools/verify_dataset.py VoiceSamples.zip [--rate 16000]
        python tools/verify_dataset.py /path/to/VoiceSamples [--rate 16000]
"""
import argparse, io, os, re, struct, sys, wave, zipfile

CATS = ["Positive", "Negative", "Background", "Silence"]
NAME = re.compile(r"^(\d+)\.wav$")


def check_wav(data, rate):
    """Returns (error|None, seconds)."""
    if len(data) < 44 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return "not a RIFF/WAVE file", 0
    riff_size, = struct.unpack("<I", data[4:8])
    fmt, ch, sr, byte_rate, align, bits = struct.unpack("<HHIIHH", data[20:36])
    data_len, = struct.unpack("<I", data[40:44])
    if data[36:40] != b"data":
        return "no data chunk at offset 36", 0
    if fmt != 1: return "not PCM", 0
    if ch != 1: return f"{ch} channels (expected mono)", 0
    if bits != 16: return f"{bits}-bit (expected 16)", 0
    if rate and sr != rate: return f"{sr} Hz (expected {rate})", 0
    if byte_rate != sr * align or align != 2: return "inconsistent byte rate / block align", 0
    if riff_size != 36 + data_len or len(data) != 44 + data_len: return "header lengths do not match file size", 0
    with wave.open(io.BytesIO(data)) as w:  # Python's own parser must accept it too
        frames = w.getnframes()
    if frames == 0: return "empty audio", 0
    return None, frames / sr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--rate", type=int, default=16000, help="expected sample rate (0 = any)")
    a = ap.parse_args()

    files = {}  # relative path -> bytes
    dirs = set()
    if os.path.isdir(a.path):
        base = os.path.abspath(a.path)
        top = os.path.basename(base)
        for root, ds, fs in os.walk(base):
            rel_root = os.path.relpath(root, os.path.dirname(base)).replace(os.sep, "/")
            dirs.add(rel_root + "/")
            for f in fs:
                files[rel_root + "/" + f] = open(os.path.join(root, f), "rb").read()
    else:
        with zipfile.ZipFile(a.path) as z:
            bad = z.testzip()
            if bad: sys.exit(f"corrupt ZIP member: {bad}")
            for i in z.infolist():
                if i.is_dir(): dirs.add(i.filename)
                else: files[i.filename] = z.read(i)

    problems, counts, total_s = [], {c: 0 for c in CATS}, 0.0
    for c in CATS:
        if f"VoiceSamples/{c}/" not in dirs:
            problems.append(f"missing folder VoiceSamples/{c}/")
    for path, data in sorted(files.items()):
        parts = path.split("/")
        if len(parts) != 3 or parts[0] != "VoiceSamples" or parts[1] not in CATS:
            problems.append(f"unexpected file: {path}"); continue
        if not NAME.match(parts[2]):
            problems.append(f"non-numeric name: {path}"); continue
        err, secs = check_wav(data, a.rate)
        if err: problems.append(f"{path}: {err}")
        else: counts[parts[1]] += 1; total_s += secs

    for c in CATS: print(f"{c:<11}{counts[c]:>5} files")
    print(f"{'Total':<11}{sum(counts.values()):>5} files, {total_s:.1f} s of audio")
    if problems:
        print("\nPROBLEMS:"); [print(" -", p) for p in problems]; sys.exit(1)
    print("\nOK - dataset structure and WAV format are valid.")


if __name__ == "__main__":
    main()
