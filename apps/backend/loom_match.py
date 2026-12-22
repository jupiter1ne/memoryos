"""Local Loom matching. Only return verified fragments from the Sound vault."""
import base64
import hashlib
import io
import json
import sqlite3
import wave
from datetime import date
from contextlib import closing
from pathlib import Path

import numpy as np

from .loom_indexer import features, load


def seed_features(raw):
    try:
        with wave.open(io.BytesIO(raw)) as f:
            rate, channels, frames = f.getframerate(), f.getnchannels(), f.getnframes()
            if (channels not in (1, 2) or f.getsampwidth() != 2 or
                    not 8000 <= rate <= 96000 or not rate / 2 <= frames <= rate * 25):
                raise ValueError("Use 0.5–25 seconds of mono or stereo 16-bit WAV.")
            pcm = f.readframes(frames)
    except (EOFError, wave.Error) as exc:
        raise ValueError("Invalid WAV recording.") from exc
    if len(pcm) != frames * channels * 2:
        raise ValueError("Incomplete recording.")
    y = np.frombuffer(pcm, dtype="<i2").reshape(-1, channels).mean(axis=1) / 32768
    rms, centroid, count, chroma, _ = features(y, rate)
    if rms < .0001:
        raise ValueError("Too quiet. Check the input and play again.")
    return centroid, count * rate / frames, np.array(json.loads(chroma))


def similarities(seed, row):
    centroid, density, chroma = seed
    other = np.array(json.loads(row["chroma_mean"]))
    harmony = (chroma @ other) / max(1e-12, np.linalg.norm(chroma) * np.linalg.norm(other))
    tone = min(centroid, row["spectral_centroid"]) / max(1., centroid, row["spectral_centroid"])
    rhythm = 1 / (1 + abs(density - row["onset_count"] / row["duration_s"]))
    return float(harmony), tone, rhythm


def score(seed, row):
    harmony, tone, rhythm = similarities(seed, row)
    return .50 * harmony + .25 * tone + .20 * rhythm + .05 * row["confidence"]


def reason(seed, row):
    values = similarities(seed, row)
    labels = ("Similar mix of notes", "Similar brightness", "Similar attack rate")
    best = max(range(3), key=lambda i: values[i])
    return labels[best] if values[best] >= .65 else "Closest available sound"


def describe(path, vault, sha, notes):
    if sha in notes:
        return notes[sha]
    title = path.stem.replace("_", " ").replace("-", " ").strip()
    if title.islower():
        title = title.title().replace("80S ", "80s ").replace("Vhs ", "VHS ")
    info = dict(title=title, collection="Sound vault", year="", story="")
    relative = path.relative_to(vault)
    if len(relative.parts) < 2:
        return info
    folder = vault / relative.parts[0]
    info["collection"] = folder.name.replace("-", " ").replace("_", " ").title()
    project = (folder / "project.j1sound.json").resolve()
    if not project.is_relative_to(vault) or not project.is_file():
        return info
    try:
        meta = json.loads(project.read_text(encoding="utf-8-sig"))
        bpm = meta.get("bpm")
        if isinstance(bpm, (int, float)) and 40 <= bpm <= 240:
            info["project_bpm"] = bpm
        info["collection"] = str(meta.get("name") or info["collection"])
        info["story"] = str(meta.get("notes") or "")[:400]
        for track in meta.get("tracks", []):
            if track.get("stem") == path.name and track.get("name"):
                info["title"] = str(track["name"])
                break
        if info["title"].casefold() == info["collection"].casefold() + " mix":
            info["title"] = "Full mix"
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return info


def preview(path, row, padding=0):
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != row["source_sha"]:
            return None
    y, rate = load(path)
    start = max(0, row["start_s"] - padding)
    end = min(len(y) / rate, row["end_s"] + padding)
    clip = y[round(start * rate):round(end * rate)]
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", ""))
        f.writeframes((np.clip(clip, -1, 1) * 32767).astype("<i2").tobytes())
    return dict(wav_base64=base64.b64encode(out.getvalue()).decode("ascii"),
                context_start=start, context_end=end)


def vault_clips(root):
    vault = (root / "sound_vault").resolve()
    db = root / "data" / "loom_threads.db"
    clips = []
    with closing(sqlite3.connect(db.as_uri()+"?mode=ro", uri=True)) as con:
        notes = {}
        if con.execute("SELECT 1 FROM sqlite_master WHERE name='loom_notes'").fetchone():
            notes = {sha:dict(title=title) for sha,title in con.execute("SELECT sha,title FROM loom_notes")}
        for sha,filename,tid in con.execute("""SELECT source_sha,source_file,thread_id FROM threads
                WHERE start_s=0 ORDER BY source_file"""):
            path = Path(filename).resolve()
            if path.is_relative_to(vault) and path.is_file():
                clips.append(dict(sha=sha, thread_id=tid, personal=sha in notes,
                                  title=describe(path,vault,sha,notes)["title"]))
    return clips


def context(thread_id, root):
    db = root / "data" / "loom_threads.db"
    if not db.is_file():
        raise ValueError("No Loom index found.")
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as con:
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM threads WHERE thread_id=?", (thread_id,)).fetchone()
    if row:
        path = Path(row["source_file"]).resolve()
        if path.is_relative_to((root / "sound_vault").resolve()) and path.is_file():
            result = preview(path, row, padding=4)
            if result:
                return result
    raise ValueError("The recording moved or changed. Rebuild the index.")


def match(raw, root, personal=False, *, with_reprise=False):
    seed = seed_features(raw)
    db = root / "data" / "loom_threads.db"
    vault = (root / "sound_vault").resolve()
    if not db.is_file():
        raise ValueError("Index your Sound vault first with python -m backend.loom_indexer from apps.")
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as con:
        con.row_factory = sqlite3.Row
        notes = {}
        if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='loom_notes'").fetchone():
            for item in con.execute("SELECT * FROM loom_notes"):
                notes[item["sha"]] = dict(title=item["title"], year=item["year"],
                    story=item["story"], collection=item["original_name"])
        if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='loom_answers'").fetchone():
            for item in con.execute("SELECT * FROM loom_answers"):
                if item["sha"] in notes:
                    notes[item["sha"]].update(project_bpm=item["bpm"],
                        parent_thread=item["parent_thread"], parent_start=item["anchor"])
        rows = con.execute("SELECT * FROM threads WHERE rms > 0.0001 ORDER BY thread_id")
        best = {}
        for row in rows:
            sha = row["source_sha"]
            if personal and sha not in notes:
                continue
            rank = score(seed, row)
            if sha not in best or rank > best[sha][0]:
                best[sha] = (rank, row)
        ranked = sorted(best.values(), key=lambda pair: pair[0], reverse=True)
    def verified(rank, row):
        sha = row["source_sha"]
        path = Path(row["source_file"]).resolve()
        if not path.is_relative_to(vault):
            return None
        try:
            audio = preview(path, row)
        except (OSError, RuntimeError, ValueError, EOFError):
            return None
        if audio:
            return dict(thread_id=row["thread_id"], source_sha=sha,
                                source_file=path.relative_to(vault).as_posix(),
                                start_s=row["start_s"], end_s=row["end_s"],
                                score=round(rank, 5), reason=reason(seed, row),
                                **describe(path, vault, sha, notes), wav_base64=audio["wav_base64"])
    matches = []
    for rank, row in ranked:
        result = verified(rank, row)
        if result:
            matches.append(result)
        if len(matches) == 3:
            break
    if not with_reprise:
        return matches
    reprise = None
    if matches:
        reference = str(matches[0].get("year") or "")
        cutoff = min(date.today().year, int(reference) if reference.isdecimal() else date.today().year) - 2
        candidates = []
        for rank, row in ranked:
            meta = notes.get(row["source_sha"], {})
            year = str(meta.get("year") or "")
            if (len(year)==4 and year.isdecimal() and 1850 <= int(year) <= cutoff
                    and "parent_thread" not in meta and rank >= .65
                    and similarities(seed, row)[0] >= .55):
                candidates.append((int(year),rank,row))
        for _,rank,row in sorted(candidates, key=lambda x:(x[0],-x[1])):
            if row["source_sha"] == matches[0]["source_sha"]:
                continue
            reprise = verified(rank,row)
            if reprise:
                break
    return {"matches":matches,"reprise":reprise}
