"""Accept a labelled listening copy. Never use a supplied filename as a path."""
import hashlib
import io
import sqlite3
import wave
from contextlib import closing
from datetime import date

import numpy as np

from .loom_indexer import build


def library(root):
    db = root / "data" / "loom_threads.db"
    if not db.is_file():
        return []
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as con:
        if not con.execute("SELECT 1 FROM sqlite_master WHERE name='loom_notes'").fetchone():
            return []
        return [dict(title=t, year=y) for t, y in con.execute(
            "SELECT title,year FROM loom_notes ORDER BY rowid DESC")]


def remember(root, raw, labels):
    if not isinstance(labels, dict):
        raise ValueError("Missing recording details.")
    db = root / "data" / "loom_threads.db"
    parent = labels.get("parent")
    if parent is not None:
        bpm = labels.get("bpm")
        anchor = labels.get("anchor")
        if (not isinstance(parent, str) or not isinstance(bpm, (float, int)) or
                not 40 <= bpm <= 240 or not isinstance(anchor, (float, int)) or
                not 0 <= anchor <= 1e8 or not db.exists()):
            raise ValueError("Invalid source or tempo.")
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as con:
            if not con.execute("SELECT 1 FROM threads WHERE thread_id=?", (parent,)).fetchone():
                raise ValueError("The original memory is missing.")
    title, year, story, original = (str(labels.get(k, "")).strip() for k in
                                    ("title", "year", "story", "name"))
    if not title or len(title) > 100 or len(story) > 400 or len(original) > 255:
        raise ValueError("Give this recording a short title and a note up to 400 characters.")
    if year and not (year.isdecimal() and len(year) == 4 and 1850 <= int(year) <= date.today().year):
        raise ValueError("Enter a recording year or leave it blank.")
    try:
        with wave.open(io.BytesIO(raw)) as f:
            n = f.getnframes()
            if (f.getsampwidth(), f.getframerate(), f.getnchannels()) != (2, 22050, 1) or not 11025 <= n <= 22050*600:
                raise ValueError("Choose between half a second and ten minutes of audio.")
            pcm = f.readframes(n)
    except (wave.Error, EOFError) as exc:
        raise ValueError("Unreadable audio.") from exc
    if len(pcm) != n*2 or np.max(np.abs(np.frombuffer(pcm, '<i2').astype(float))) < 5:
        raise ValueError("Incomplete or silent audio.")
    # Canonical PCM avoids embedding arbitrary chunks or private file tags.
    clean = io.BytesIO()
    with wave.open(clean, "wb") as out:
        out.setparams((1, 2, 22050, 0, "NONE", ""))
        out.writeframes(pcm)
    data = clean.getvalue()
    digest = hashlib.sha256(data).hexdigest()
    vault = (root / "sound_vault").resolve()
    folder = (vault / "loom-memories").resolve()
    if not folder.is_relative_to(vault):
        raise ValueError("Archive folder is outside the Sound vault.")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (digest + ".wav")
    try:
        with path.open("xb") as f:
            f.write(data)
    except FileExistsError:
        if path.is_symlink() or path.read_bytes() != data:
            raise ValueError("Archive copy has changed.")
    link = (parent, bpm, anchor) if parent is not None else None
    build(vault, db, only=path, note=(title, year, story, original), link=link)
    with closing(sqlite3.connect(db)) as con:
        saved = con.execute("SELECT title FROM loom_notes WHERE sha=?", (digest,)).fetchone()[0]
    return dict(title=saved, sha=digest)
