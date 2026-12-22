"""From apps run python -m backend.loom_indexer (requires NumPy).

Phase 0 uses fixed two-second cuts. Later cut on onsets or phrase boundaries.
The index stores offsets, never copies or edits the original audio.
"""
import argparse
import hashlib
import json
import sqlite3
import wave
from contextlib import closing
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EXTENSIONS = {".wav", ".flac", ".ogg", ".mp3", ".m4a"}


def load(path):
    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path)) as audio:
                if audio.getsampwidth() == 2:
                    raw = audio.readframes(audio.getnframes())
                    samples = np.frombuffer(raw, dtype="<i2").reshape(-1, audio.getnchannels())
                    return samples.mean(axis=1) / 32768, audio.getframerate()
        except wave.Error:
            pass
    try:
        import soundfile
    except ImportError:
        raise ValueError("needs optional soundfile or conversion to 16-bit WAV") from None
    samples, rate = soundfile.read(path, always_2d=True)
    return samples.mean(axis=1), rate


def features(y, rate):
    rms = float(np.sqrt(np.mean(y ** 2)))
    size = min(len(y), max(32, round(rate * 0.1)))
    frames = np.lib.stride_tricks.sliding_window_view(y, size)[::max(1, size // 4)]
    spectrum = np.abs(np.fft.rfft(frames * np.hanning(size)))
    freq = np.fft.rfftfreq(size, 1 / rate)
    mean = spectrum.mean(axis=0)
    centroid = float(mean @ freq / max(mean.sum(), 1e-12))
    musical = (freq >= 40) & (freq <= 5000)
    pitch = np.rint(69 + 12 * np.log2(freq[musical] / 440)).astype(int) % 12
    chroma = np.bincount(pitch, weights=mean[musical] ** 2, minlength=12)
    chroma /= max(chroma.sum(), 1e-12)
    # Count local peaks in positive spectral change, an onset estimate.
    flux = np.maximum(np.diff(spectrum, axis=0), 0).sum(axis=1)
    peaks = (flux[1:-1] > flux[:-2]) & (flux[1:-1] >= flux[2:])
    count = int(np.count_nonzero(peaks & (flux[1:-1] > flux.mean() + flux.std())))
    return rms, centroid, count, json.dumps(chroma.round(6).tolist()), min(1., rms * 4 + count * .05)


def build(vault, db, *, only=None, note=None, link=None):
    vault = vault.resolve(strict=True)
    if not vault.is_dir():
        raise NotADirectoryError(vault)
    paths = [only] if only else sorted(p for p in vault.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS)
    print(f"found {len(paths)} audio files")
    db.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db)) as con, con:
        con.execute("""CREATE TABLE IF NOT EXISTS threads (
            thread_id TEXT PRIMARY KEY, source_file TEXT, source_sha TEXT,
            start_s REAL, end_s REAL, duration_s REAL, bpm REAL, rms REAL,
            spectral_centroid REAL, onset_count INTEGER, chroma_mean TEXT, confidence REAL)""")
        con.execute("CREATE INDEX IF NOT EXISTS idx_threads_source ON threads(source_sha)")
        added = 0
        for path in paths:
            try:
                y, rate = load(path)
                with path.open("rb") as f:
                    sha = hashlib.file_digest(f, "sha256").hexdigest()
            except (ValueError, RuntimeError, EOFError, OSError) as exc:
                if only:
                    raise
                print(f"skip {path.name}: {exc}")
                continue
            n = 0
            for start in range(0, len(y), 2 * rate):
                clip = y[start:start + 2 * rate]
                if len(clip) * 2 < rate:
                    break
                row = (f"thr_{sha}_{start}", str(path), sha, start / rate,
                       (start + len(clip)) / rate, len(clip) / rate, None, *features(clip, rate))
                insert = con.execute("""INSERT INTO threads VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(thread_id) DO NOTHING""", row)
                added += insert.rowcount
                if not insert.rowcount:
                    con.execute("UPDATE threads SET source_file=? WHERE thread_id=? AND source_file<>?",
                                (str(path), row[0], str(path)))
                n += 1
            print(f"{path.name}: {n} threads")
            if note:
                con.execute("""CREATE TABLE IF NOT EXISTS loom_notes (
                    sha TEXT PRIMARY KEY, title TEXT, year TEXT, story TEXT, original_name TEXT)""")
                saved = con.execute("INSERT OR IGNORE INTO loom_notes VALUES (?,?,?,?,?)", (sha, *note))
                con.execute("""CREATE TABLE IF NOT EXISTS riff_activity (
                    sha TEXT PRIMARY KEY, saved TEXT, played TEXT, finished INTEGER DEFAULT 0)""")
                if saved.rowcount:
                    con.execute("INSERT INTO riff_activity(sha,saved) VALUES (?,date('now','localtime'))", (sha,))
                if link and saved.rowcount:
                    con.execute("""CREATE TABLE IF NOT EXISTS loom_answers (
                        sha TEXT PRIMARY KEY, parent_thread TEXT, bpm REAL, anchor REAL)""")
                    con.execute("INSERT INTO loom_answers VALUES (?,?,?,?)", (sha, *link))
        total = con.execute("SELECT count(*) FROM threads").fetchone()[0]
    print(f"DONE — {added} threads added, {total} total in {db}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, default=ROOT / "sound_vault")
    parser.add_argument("--db", type=Path, default=ROOT / "data" / "loom_threads.db")
    args = parser.parse_args()
    build(args.vault, args.db)
