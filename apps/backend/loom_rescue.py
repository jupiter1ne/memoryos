"""Local riff history. Never infer a play date from a file timestamp."""
import sqlite3
from contextlib import closing
from datetime import date


def history(root, today=None):
    db = root / "data" / "loom_threads.db"
    if not db.is_file():
        return []
    today = today or date.today()
    with closing(sqlite3.connect(db.as_uri()+"?mode=ro", uri=True)) as con:
        con.row_factory = sqlite3.Row
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "loom_notes" not in tables:
            return []
        activity = {r["sha"]: dict(r) for r in con.execute("SELECT * FROM riff_activity")} if "riff_activity" in tables else {}
        links = {r["sha"]: dict(r) for r in con.execute(
            "SELECT a.sha,a.bpm,t.source_sha AS parent FROM loom_answers a JOIN threads t ON a.parent_thread=t.thread_id"
        )} if "loom_answers" in tables else {}
        items = []
        for row in con.execute("""SELECT n.*,chosen.thread_id,chosen.start_s FROM loom_notes n
                LEFT JOIN threads chosen ON chosen.thread_id=(SELECT thread_id FROM threads t WHERE t.source_sha=n.sha
                AND rms > .0001 ORDER BY confidence DESC,start_s LIMIT 1) ORDER BY n.rowid"""):
            item = dict(row)
            item.update(activity.get(row["sha"], {}))
            item.update(links.get(row["sha"], {}))
            stamp = item.get("played") or item.get("saved")
            days = max(0, (today-date.fromisoformat(stamp)).days) if stamp else None
            item["days"] = days
            item["bucket"] = "finished" if item.get("finished") else "unknown" if days is None else next(
                str(n) for n in (365,180,90,30,0) if days >= n)
            items.append(item)
        return items


def update(root, sha, action):
    if action not in ("played", "finish", "reopen") or not isinstance(sha, str):
        raise ValueError("Invalid riff action.")
    db = root / "data" / "loom_threads.db"
    with closing(sqlite3.connect(db.as_uri()+"?mode=rw", uri=True)) as con, con:
        if not con.execute("SELECT 1 FROM sqlite_master WHERE name='loom_notes'").fetchone() or not con.execute(
                "SELECT 1 FROM loom_notes WHERE sha=?", (sha,)).fetchone():
            raise ValueError("No saved riff found.")
        con.execute("""CREATE TABLE IF NOT EXISTS riff_activity (
            sha TEXT PRIMARY KEY, saved TEXT, played TEXT, finished INTEGER DEFAULT 0)""")
        con.execute("INSERT OR IGNORE INTO riff_activity(sha) VALUES (?)", (sha,))
        if action == "played":
            con.execute("UPDATE riff_activity SET played=date('now','localtime') WHERE sha=?", (sha,))
        else:
            con.execute("UPDATE riff_activity SET finished=? WHERE sha=?", (int(action=="finish"), sha))
