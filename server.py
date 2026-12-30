"""Soldiva local server: serves the app and stores projects as plain files.

Listens on 127.0.0.1 only. Standard library only, nothing to install.
  python server.py [--port 7325] [--data FOLDER] [--open]
"""
import argparse, json, os, re, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote
from mcp_client import Servers

ROOT = Path(__file__).resolve().parent / "web"
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml",
        ".png": "image/png", ".ico": "image/x-icon"}
SAFE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.\-]{0,79}$")
MAX_BODY = 64 * 1024 * 1024
KEEP_VERSIONS = 100  # every save; older ones thin out to one an hour, then one a day


def safe(name):
    if not name or not SAFE.match(name) or ".." in name or name.endswith((".", " ")):
        raise ValueError("Names can use letters, numbers, spaces, dots, dashes, and underscores.")
    return name


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp%d" % time.time_ns())
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def thin(folder):
    """Keep the newest saves, then the last one of each hour for a week, then the last one of each day."""
    files = sorted(folder.glob("*.json"))
    week_ago = time.strftime("%Y%m%d", time.localtime(time.time() - 7 * 86400))
    last = {}
    for f in files[:-KEEP_VERSIONS]:
        last[f.name[:11] if f.name[:8] >= week_ago else f.name[:8]] = f
    for f in files[:-KEEP_VERSIONS]:
        if f not in last.values():
            f.unlink()


class Relay:
    """Hands tool calls from mcp_server.py to the open Soldiva window, and the answers back."""

    def __init__(self):
        self.cv = threading.Condition()
        self.tabs = {}      # window id -> (when it was last in front, when it last asked)
        self.queue, self.done, self.n = [], {}, 0

    def best(self):
        now = time.time()
        live = {k: v for k, v in self.tabs.items() if now - v[1] < 40}
        self.tabs = live
        return max(live, key=lambda k: live[k][0]) if live else None

    def next(self, tab, seen, wait=25):
        end = time.time() + wait
        with self.cv:
            while True:
                self.tabs[tab] = (seen, time.time())
                if self.queue and self.best() == tab:
                    return self.queue.pop(0)
                left = end - time.time()
                if left <= 0:
                    return {}
                self.cv.wait(min(left, 5))

    def answer(self, cid, body):
        with self.cv:
            if cid in self.done:
                self.done[cid] = body
                self.cv.notify_all()

    def call(self, tool, args, wait):
        with self.cv:
            if not self.best():
                return {"error": "no-window"}
            self.n += 1
            cid, end = self.n, time.time() + wait
            job = {"id": cid, "tool": tool, "args": args}
            self.done[cid] = None
            self.queue.append(job)
            self.cv.notify_all()
            while self.done[cid] is None and time.time() < end:
                self.cv.wait(min(5, max(0.01, end - time.time())))
            r = self.done.pop(cid)
            if r is None:
                if job in self.queue:
                    self.queue.remove(job)
                    return {"error": "The Soldiva window did not respond. Click on it once and try again."}
                return {"error": "Soldiva is still working on that after %d seconds. Look at its window for progress." % wait}
            return r


RELAY = Relay()


class Handler(BaseHTTPRequestHandler):
    server_version = "Soldiva"
    protocol_version = "HTTP/1.1"
    data = None
    servers = None

    def log_message(self, *a):
        pass

    def reply(self, code, body=b"", ctype="application/json"):
        if not isinstance(body, (bytes, bytearray)):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def local_only(self):
        """Refuse requests another website tries to make through the browser."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        if host not in ("localhost", "127.0.0.1"):
            return False
        origin = self.headers.get("Origin")
        return not origin or urlparse(origin).netloc == self.headers.get("Host")

    def do_GET(self):
        if not self.local_only():
            return self.reply(403, {"error": "Local requests only."})
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path.startswith("/api/"):
                return self.api_get(url.path[5:], q)
            rel = unquote(url.path).lstrip("/") or "index.html"
            path = (ROOT / rel).resolve()
            if ROOT not in path.parents or not path.is_file():
                return self.reply(404, {"error": "Not found."})
            self.reply(200, path.read_bytes(), MIME.get(path.suffix.lower(), "application/octet-stream"))
        except ValueError as e:
            self.reply(400, {"error": str(e)})
        except (ConnectionAbortedError, BrokenPipeError):
            pass
        except OSError as e:
            self.reply(500, {"error": str(e)})

    def api_get(self, what, q):
        pdir = self.data / "projects"
        if what == "ping":
            return self.reply(200, {"app": "fiducial", "data": str(self.data)})
        if what == "projects":
            out = []
            for f in sorted(pdir.glob("*.json")) if pdir.exists() else []:
                out.append({"name": f.stem, "modified": f.stat().st_mtime, "size": f.stat().st_size})
            return self.reply(200, out)
        if what == "project":
            f = pdir / (safe(q.get("name")) + ".json")
            if q.get("version"):
                f = self.data / "history" / safe(q.get("name")) / (safe(q["version"]) + ".json")
            if not f.is_file():
                return self.reply(404, {"error": "No project with that name."})
            return self.reply(200, f.read_bytes())
        if what == "versions":
            d = self.data / "history" / safe(q.get("name"))
            out = [{"id": f.stem, "modified": f.stat().st_mtime, "size": f.stat().st_size}
                   for f in sorted(d.glob("*.json"), reverse=True)] if d.exists() else []
            return self.reply(200, out)
        if what == "agent":
            with RELAY.cv:
                return self.reply(200, {"windows": len(RELAY.tabs) if RELAY.best() else 0})
        if what == "about":
            return self.reply(200, {"python": sys.executable, "mcp": str(ROOT.parent / "mcp_server.py"), "servers": self.servers.names()})
        if what == "mcp":
            return self.reply(200, self.servers.names())
        if what == "links":
            return self.reply(200, self.servers.status())
        if what == "optics":
            f = self.data / "optics" / safe(q.get("file"))
            if not f.is_file():
                return self.reply(404, {"error": "No optics file with that name."})
            return self.reply(200, f.read_bytes())
        self.reply(404, {"error": "Unknown request."})

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not self.local_only() or n > MAX_BODY:
            self.close_connection = True
            return self.reply(403 if n <= MAX_BODY else 413, {"error": "Refused."})
        body = self.rfile.read(n)
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/api/project":
                name = safe(q.get("name"))
                json.loads(body)  # never store something that cannot be opened again
                f = self.data / "projects" / (name + ".json")
                if f.is_file():
                    old = f.read_bytes()
                    if old != body:
                        h = self.data / "history" / name
                        write_atomic(h / (time.strftime("%Y%m%d-%H%M%S") + "-%03d.json" % (time.time_ns() // 10**6 % 1000)), old)
                        thin(h)
                write_atomic(f, body)
                return self.reply(200, {"ok": True})
            if url.path == "/api/move":
                # Rename a project with its history, or put it away. Files are only ever moved, never deleted.
                name = safe(q.get("name"))
                src = self.data / "projects" / (name + ".json")
                if not src.is_file():
                    return self.reply(404, {"error": "No project with that name."})
                if q.get("to"):
                    to = safe(q["to"])
                    dst, hist = self.data / "projects" / (to + ".json"), self.data / "history" / to
                else:
                    away = self.data / "removed" / (name + time.strftime(" %Y%m%d-%H%M%S") + "-%03d" % (time.time_ns() // 10**6 % 1000))
                    away.mkdir(parents=True, exist_ok=False)
                    dst, hist = away / (name + ".json"), away / "history"
                same = dst.exists() and dst.samefile(src)  # only the capitals change
                if dst.exists() and not same:
                    return self.reply(409, {"error": "There is already a project with that name."})
                old = self.data / "history" / name
                os.rename(src, dst)
                if old.is_dir():
                    if same or not hist.exists():
                        os.rename(old, hist)
                    else:  # versions from an earlier project of that name: keep both
                        for f in old.glob("*.json"):
                            if not (hist / f.name).exists():
                                os.rename(f, hist / f.name)
                return self.reply(200, {"ok": True, "path": str(dst)})
            if url.path == "/api/export":
                f = self.data / "exports" / safe(q.get("name")) / safe(q.get("file"))
                write_atomic(f, body)
                return self.reply(200, {"ok": True, "path": str(f)})
            if url.path.startswith("/api/agent/") or url.path in ("/api/mcp", "/api/link"):
                if self.headers.get("X-Fiducial") != "1":  # a header other websites cannot add without permission
                    return self.reply(403, {"error": "Refused."})
                m = json.loads(body)
                if url.path == "/api/agent/next":
                    return self.reply(200, RELAY.next(str(m["tab"]), float(m["seen"])))
                if url.path == "/api/agent/done":
                    RELAY.answer(m["id"], m["body"])
                    return self.reply(200, {"ok": True})
                if url.path == "/api/agent/call":
                    return self.reply(200, RELAY.call(str(m["tool"]), m.get("args") or {}, min(600, float(m.get("wait", 120)))))
                if url.path == "/api/link":
                    return self.reply(200, self.servers.link(m.get("folder")))
                if url.path == "/api/mcp":
                    return self.reply(200, self.servers.call(str(m["server"]), str(m["tool"]), m.get("args") or {}))
            self.reply(404, {"error": "Unknown request."})
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass
        except KeyError as e:
            self.reply(400, {"error": "Missing %s." % e})
        except ValueError as e:
            self.reply(400, {"error": str(e)})
        except OSError as e:
            self.reply(500, {"error": str(e)})


class Server(ThreadingHTTPServer):
    # On Windows, address reuse would let two copies share one port and split requests. Elsewhere it only
    # allows a restart straight after closing.
    allow_reuse_address = os.name != "nt"


def home_data():
    """Where projects are kept. Copies from before the name changed keep the folder they have."""
    for old in ("FiducialData", "SolderbirdData"):
        if (Path.home() / old).is_dir():
            return Path.home() / old
    return Path.home() / "SoldivaData"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7325)
    ap.add_argument("--data", default=str(home_data()))
    ap.add_argument("--open", action="store_true")
    a = ap.parse_args()
    Handler.data = Path(a.data).resolve()
    Handler.data.mkdir(parents=True, exist_ok=True)
    Handler.servers = Servers(Path(__file__).resolve().parent / "mcp-servers.json", Handler.data)
    url = "http://localhost:%d/" % a.port
    try:
        srv = Server(("127.0.0.1", a.port), Handler)
    except OSError:
        print("Port %d is busy. If Soldiva is already running, open %s" % (a.port, url))
        if a.open:
            webbrowser.open(url)
        sys.exit(1)
    srv.daemon_threads = True
    print("Soldiva is running at %s\nProjects are kept in %s\nClose this window to stop it." % (url, Handler.data), flush=True)
    if a.open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        Handler.servers.close()


if __name__ == "__main__":
    main()
