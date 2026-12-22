"""Run from apps with python -B -m unittest backend.test_loom."""
import base64
import io
import sqlite3
import tempfile
import unittest
import wave
from contextlib import closing, redirect_stdout
from pathlib import Path

import numpy as np

from .loom_indexer import build
from .loom_match import context, match
from .loom_archive import remember, library
from .loom_rescue import history, update
from .loom_coach import coach
from datetime import date, timedelta
from unittest.mock import patch


def tone(frequency, seconds=6):
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setparams((1, 2, 8000, 0, "NONE", ""))
        samples = np.sin(np.arange(int(8000 * seconds)) * frequency * np.pi / 4000)
        f.writeframes((samples * 8000).astype("<i2").tobytes())
    return out.getvalue()


class TestLoom(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.vault = self.root / "sound_vault"
        self.vault.mkdir()
        self.db = self.root / "data" / "loom_threads.db"
        for freq in (220, 310, 370, 420):
            (self.vault / f"{freq}.wav").write_bytes(tone(freq))
        self.index()

    def index(self):
        with redirect_stdout(io.StringIO()):
            build(self.vault, self.db)

    def test_index_twice_and_move(self):
        (self.vault / "220.wav").rename(self.vault / "moved.wav")
        self.index()
        with closing(sqlite3.connect(self.db)) as con:
            self.assertEqual(con.execute("select count(*) from threads").fetchone()[0], 12)
        self.assertEqual(match(tone(220), self.root)[0]["source_file"], "moved.wav")

    def test_ranking_and_context(self):
        for freq in (220, 310, 370):
            rows = match(tone(freq), self.root)
            self.assertEqual(len({r["source_sha"] for r in rows}), 3)
            self.assertEqual(rows[0]["source_file"], f"{freq}.wav")
            result = context(rows[0]["thread_id"], self.root)
            with wave.open(io.BytesIO(base64.b64decode(result["wav_base64"]))) as f:
                self.assertEqual(f.getnframes(), 48000)

    def test_changed_file(self):
        first = match(tone(220), self.root)[0]
        (self.vault / first["source_file"]).write_bytes(tone(500))
        with self.assertRaises(ValueError):
            context(first["thread_id"], self.root)
        self.assertNotIn(first["source_sha"], {m["source_sha"] for m in match(tone(220), self.root)})

    def test_reject_outside_vault(self):
        copy = self.root / "outside.wav"
        copy.write_bytes(tone(220))
        with closing(sqlite3.connect(self.db)) as con:
            con.execute("UPDATE threads SET source_file=?", (str(copy),))
            con.commit()
        self.assertEqual(match(tone(220), self.root), [])

    def test_invalid_seeds(self):
        for data in (b"bad", tone(0), tone(440, .1), tone(440)[:-4]):
            with self.assertRaises(ValueError):
                match(data, self.root)

    def test_archive_round_trip(self):
        audio = io.BytesIO()
        with wave.open(audio, "wb") as f:
            f.setparams((1, 2, 22050, 0, "NONE", ""))
            f.writeframes((10000*np.sin(np.arange(44100)*.08)).astype("<i2").tobytes())
        labels = dict(title="Rehearsal", year="1998", story="First run", name="../source.wav")
        with redirect_stdout(io.StringIO()):
            remember(self.root, audio.getvalue(), labels)
            remember(self.root, audio.getvalue(), labels)
        self.assertEqual(library(self.root), [{"title":"Rehearsal","year":"1998"}])
        rows = match(tone(220), self.root, personal=True)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["story"], "First run")
        self.assertTrue(rows[0]["source_file"].startswith("loom-memories/"))
        self.assertFalse((self.root / "source.wav").exists())

    def test_no_guessed_year(self):
        result = match(tone(220), self.root)[0]
        self.assertEqual(result["year"], "")
        self.assertIn("Similar", result["reason"])

    def test_rescue_dates(self):
        self.test_archive_round_trip()
        item = history(self.root)[0]
        saved = date.fromisoformat(item["saved"])
        for days, bucket in [(0,0),(29,0),(30,30),(89,30),(90,90),(180,180),(364,180),(365,365)]:
            self.assertEqual(history(self.root, saved+timedelta(days=days))[0]["bucket"],str(bucket))
        update(self.root,item["sha"],"finish")
        self.assertEqual(history(self.root)[0]["bucket"],"finished")
        update(self.root,item["sha"],"reopen")
        with closing(sqlite3.connect(self.db)) as con:
            con.execute("UPDATE riff_activity SET saved=NULL")
            con.commit()
        self.assertEqual(history(self.root)[0]["bucket"],"unknown")
        update(self.root,item["sha"],"played")
        self.assertEqual(history(self.root)[0]["days"],0)

    def test_coach_offline(self):
        with patch("urllib.request.build_opener") as net:
            result = coach(tone(220))
            net.assert_not_called()
            self.assertFalse(result["live"] or result["ai"])
            self.assertTrue(result["exercise"])

    def test_reprise_needs_verified_older_evidence(self):
        raw = tone(220)
        self.assertIsNone(match(raw,self.root,with_reprise=True)["reprise"])
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("CREATE TABLE loom_notes(sha PRIMARY KEY,title,year,story,original_name)")
            for i,year in enumerate(("2024","2023","2010","1998","1990","")):
                data = io.BytesIO()
                with wave.open(data,"wb") as f:
                    f.setparams((1,2,22050,0,"NONE",""))
                    f.writeframes((8000*np.sin(np.arange(44100)*(220+i*.4)*np.pi/11025)).astype("<i2").tobytes())
                with redirect_stdout(io.StringIO()):
                    saved=remember(self.root,data.getvalue(),dict(title="Test "+year,year=year))
                if year=="1990":
                    (self.vault/"loom-memories"/(saved["sha"]+".wav")).unlink()
        result=match(raw,self.root,with_reprise=True)
        self.assertEqual(len(result["matches"]),3)
        self.assertEqual(result["reprise"]["year"],"1998")

    def test_standalone_server_endpoints(self):
        import json
        import threading
        import urllib.error
        import urllib.request
        from http.server import ThreadingHTTPServer
        from jupiter_loom import LoomHandler, __version__

        server = ThreadingHTTPServer(("127.0.0.1", 0), LoomHandler)
        server.studio_port = 1
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with urllib.request.urlopen(f"{base}/api/loom/health?check=1", timeout=5) as resp:
                data = json.loads(resp.read())
                self.assertEqual(resp.status, 200)
                self.assertEqual(data["version"], __version__)
                self.assertTrue(data["ok"])

            bad_req = urllib.request.Request(
                f"{base}/api/loom/recordings",
                data=b"not-a-wav",
                headers={"Content-Type": "audio/wav", "X-Loom-Labels": "!!!bad-base64!!!"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(bad_req, timeout=5)
            self.assertEqual(ctx.exception.code, 400)
            ctx.exception.close()

            bad_json = urllib.request.Request(
                f"{base}/api/loom/rescue",
                data=b"{bad json",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(bad_json, timeout=5)
            self.assertEqual(ctx.exception.code, 400)
            ctx.exception.close()
        finally:
            server.shutdown()
            server.server_close()
