"""Run Jupiter Loom locally without launching Studio."""
import argparse
import base64
import json
import os
import sys
import socket
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

if __package__:
    from .backend import loom_rescue, loom_coach
    from .backend.loom_archive import library, remember
    from .backend.loom_indexer import ROOT, build
    from .backend.loom_match import context, match, vault_clips
    from .jupiter_loom_ui import LOOM_PAGE
else:
    from backend import loom_rescue, loom_coach
    from backend.loom_archive import library, remember
    from backend.loom_indexer import ROOT, build
    from backend.loom_match import context, match, vault_clips
    from jupiter_loom_ui import LOOM_PAGE


__version__ = "0.1.0-beta.2"
if getattr(sys, "frozen", False):
    ROOT = Path(os.environ["LOCALAPPDATA"]) / "Jupiter Loom" / "Archive"


def prepare_archive(root, reindex=False):
    db = root / "data" / "loom_threads.db"
    vault = root / "sound_vault"
    vault.mkdir(parents=True, exist_ok=True)
    if not db.exists() and not any(vault.iterdir()):
        starter = Path(__file__).with_name("assets") / "loom-starter"
        target = vault / "starter"
        target.mkdir(exist_ok=True)
        for source in starter.iterdir():
            if source.suffix in (".wav", ".json"):
                with (target / source.name).open("xb") as out:
                    out.write(source.read_bytes())
    if reindex or not db.exists():
        build(vault, db)


class LoomHandler(BaseHTTPRequestHandler):
    def reply(self, data, mime="application/json", status=200):
        if isinstance(data, dict):
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                         "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def local(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if (self.headers.get("Host") != host or
                self.headers.get("Origin", "http://" + host) != "http://" + host or
                self.headers.get("Sec-Fetch-Site") == "cross-site"):
            self.reply({"error": "Local requests only"}, status=403)
            return False
        return True

    def do_GET(self):
        if not self.local():
            return
        route = self.path.split("?", 1)[0]
        if route in ("/", "/loom", "/loom/"):
            studio = f"http://127.0.0.1:{self.server.studio_port}"
            page = LOOM_PAGE.replace('href="/', 'href="' + studio + '/')
            page = page.replace("<body>", '<body data-standalone="true">')
            try:
                with socket.create_connection(("127.0.0.1", self.server.studio_port), timeout=.2):
                    pass
            except OSError:
                start, end = page.index("<nav "), page.index("</nav>")
                page = (page[:start] + '<nav style="text-align:center;padding-top:14px;font-size:13px">'
                        f'Jupiter Loom v{__version__} · Standalone · Local archive' + page[end:])
            self.reply(page.encode(), "text/html; charset=utf-8")
        elif route in ("/api/loom/health", "/api/health"):
            self.reply({"ok": True, "app": "jupiter-loom", "version": __version__})
        elif route == "/api/loom/vault":
            self.reply({"clips": vault_clips(ROOT)})
        elif route == "/api/loom/rescue":
            self.reply({"items": loom_rescue.history(ROOT)})
        elif route == "/api/loom/recordings":
            self.reply({"recordings": library(ROOT)})
        elif route == "/assets/jupiter_loom.png":
            asset = Path(__file__).with_name("assets").joinpath("jupiter_loom.png")
            if not asset.is_file():
                self.send_error(404)
                return
            self.reply(asset.read_bytes(), "image/png")
        else:
            self.send_error(404)

    def do_POST(self):
        if not self.local():
            return
        route = self.path.split("?", 1)[0]
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if route == "/api/loom/recordings":
                if (self.headers.get_content_type() != "audio/wav" or
                        not 0 < length <= 27_000_000 or not self.headers.get("X-Loom-Labels")):
                    raise ValueError("Choose an audio recording of ten minutes or less.")
                labels = json.loads(base64.b64decode(self.headers["X-Loom-Labels"], validate=True))
                if not isinstance(labels, dict):
                    raise ValueError("Recording labels must be a JSON object.")
                self.reply(remember(ROOT, self.rfile.read(length), labels))
                return
            if not 0 < length <= 16 * 1024 * 1024 or self.headers.get_content_type() != "application/json":
                raise ValueError("Expected a JSON recording up to 16 MB.")
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise ValueError("Expected a JSON object.")
            if route == "/api/loom/coach":
                raw = base64.b64decode(str(body.get("wav_base64", "")), validate=True)
                self.reply(loom_coach.coach(raw,body.get("online") is True,body.get("ai") is True))
            elif route == "/api/loom/rescue":
                loom_rescue.update(ROOT, body.get("sha"), body.get("action"))
                self.reply({"ok": True})
            elif route == "/api/sound/threads/match":
                raw = base64.b64decode(str(body.get("wav_base64", "")), validate=True)
                self.reply(match(raw, ROOT, personal=body.get("personal") is True, with_reprise=True))
            elif route == "/api/sound/threads/context":
                self.reply(context(str(body.get("thread_id", "")), ROOT))
            else:
                self.send_error(404)
        except (ValueError, UnicodeDecodeError) as exc:
            self.reply({"error": str(exc)}, status=400)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=7878)
    parser.add_argument("--studio-port", type=int, default=7860)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--reindex", action="store_true")
    args = parser.parse_args()
    prepare_archive(ROOT, args.reindex)
    if args.port and not args.no_browser:
        url = f"http://127.0.0.1:{args.port}/"
        try:
            with urllib.request.urlopen(url+"api/loom/health", timeout=4) as response:
                info = json.load(response)
                if info.get("app") != "jupiter-loom":
                    raise RuntimeError("Port occupied. Choose a different --port.")
                if info.get("version") != __version__:
                    raise RuntimeError("Close the older Loom window before starting Beta 2.")
        except urllib.error.URLError as exc:
            if not isinstance(exc.reason, ConnectionRefusedError):
                raise
        else:
            webbrowser.open(url)
            return
    with ThreadingHTTPServer(("127.0.0.1", args.port), LoomHandler) as server:
        server.studio_port = args.studio_port
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Jupiter Loom v{__version__}  {url}  |  Ctrl+C to stop", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
