"""Lets Solderbird use other programs that speak MCP, such as PolarTrace.

PolarTrace is linked by its folder. Solderbird looks, in this order, at:
  1. mcp-servers.json next to this file, for people who want to set the whole command themselves
  2. the folder linked in the app or by an AI app, kept in links.json in the data folder
  3. a folder called polartrace next to the Solderbird folder
  4. the polartrace-studio package installed in this Python
Without any of them everything else works. A linked folder must hold PolarTrace: the browser can never
give a command. A program starts the first time it is needed and stops with Solderbird.
"""
import importlib.util, json, os, queue, shutil, subprocess, sys, threading
from pathlib import Path

WAIT = 600  # seconds for one answer; optimisations can be slow


class Session:
    def __init__(self, spec, folder):
        fill = lambda s: str(s).replace("{optics}", str(folder))
        env = dict(os.environ, PYTHONIOENCODING="utf-8", **{k: fill(v) for k, v in spec.get("env", {}).items()})
        cmd = [sys.executable if spec["command"] == "python" else fill(spec["command"])] + [fill(a) for a in spec.get("args", [])]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env,
                                  cwd=str(folder), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.q, self.n = queue.Queue(), 0
        threading.Thread(target=self.read, daemon=True).start()
        self.ask("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "solderbird", "version": "1"}}, 30)
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def read(self):
        for line in self.p.stdout:
            try:
                self.q.put(json.loads(line))
            except ValueError:
                pass
        self.q.put(None)

    def send(self, m):
        self.p.stdin.write(json.dumps(m).encode() + b"\n")
        self.p.stdin.flush()

    def ask(self, method, params, wait=WAIT):
        self.n += 1
        self.send({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params})
        while True:
            m = self.q.get(timeout=wait)
            if m is None:
                raise OSError("stopped")
            if "method" in m and "id" in m:  # it asks something of us: ping is the only thing we answer
                self.send({"jsonrpc": "2.0", "id": m["id"], **({"result": {}} if m["method"] == "ping" else {"error": {"code": -32601, "message": "Not supported"}})})
            elif m.get("id") == self.n:
                if "error" in m:
                    raise ValueError(m["error"].get("message", "It refused the request."))
                return m["result"]


REPO = "https://github.com/lolamartini/polartrace"
EXE = "pt.exe" if os.name == "nt" else "pt"


def package_in(folder):
    """The folder to put on Python's path, when this is PolarTrace or its python folder. None otherwise."""
    for f in (folder / "python", folder):
        if (f / "polartrace" / "agent" / "mcp_server.py").is_file():
            return f
    return None


def engine_ready(pkg):
    """PolarTrace itself is written in Rust: it runs once its engine has been built or installed."""
    if any((pkg / "polartrace").glob("_native*.so")) or any((pkg / "polartrace").glob("_native*.pyd")):
        return True
    own = os.environ.get("POLARTRACE_PT")
    return bool(own and Path(own).is_file() or (pkg / "polartrace" / "bin" / EXE).is_file()
                or (pkg.parent / "target" / "release" / EXE).is_file() or shutil.which("pt"))


class Servers:
    def __init__(self, file, data, beside=None):
        self.file, self.folder = Path(file), Path(data) / "optics"
        self.links, self.beside = Path(data) / "links.json", Path(beside or self.file.parent.parent)
        self.live, self.locks, self.guard = {}, {}, threading.Lock()

    def listed(self):
        if not self.file.is_file():
            return {}
        try:
            return json.loads(self.file.read_text(encoding="utf-8")).get("mcpServers", {})
        except ValueError:
            raise ValueError("mcp-servers.json is damaged: it is not valid JSON.")

    def linked(self):
        """The folder that was linked, "" when it was unlinked on purpose, None when never set."""
        try:
            v = json.loads(self.links.read_text(encoding="utf-8")).get("polartrace")
            return v if isinstance(v, str) else None
        except (OSError, ValueError, AttributeError):
            return None

    def find(self):
        """Where PolarTrace is and how it was found: (how, folder, package folder or None)."""
        own = self.linked()
        if own is not None:
            return ("linked", own, package_in(Path(own))) if own else ("off", "", None)
        for f in sorted(self.beside.glob("[pP]olar[tT]race")):
            if package_in(f):
                return "beside", str(f), package_in(f)
        try:
            s = importlib.util.find_spec("polartrace")
        except (ImportError, ValueError):
            s = None
        if s and s.origin and package_in(Path(s.origin).parent.parent):
            f = Path(s.origin).parent.parent
            return "installed", str(f), f
        return "none", "", None

    def status(self):
        """What the app and AI apps show. state: ready, build (engine not built), missing or none."""
        if "polartrace" in self.listed():
            return {"state": "ready", "how": "file", "folder": "", "message": "PolarTrace is set up in mcp-servers.json."}
        how, folder, pkg = self.find()
        out = {"how": how, "folder": folder, "repository": REPO}
        if pkg and engine_ready(pkg):
            return dict(out, state="ready", message="PolarTrace is ready.")
        if pkg:
            return dict(out, state="build", command="cargo build --release",
                        message="PolarTrace is here, but its engine has not been built yet. Run this once in its folder. It needs Rust, from rustup.rs.")
        if how == "linked":
            return dict(out, state="missing", message="PolarTrace is no longer in the linked folder.")
        return dict(out, state="none", message="PolarTrace is not linked. Everything else works without it.")

    def link(self, folder):
        """Link PolarTrace by its folder, unlink it with "", or go back to looking for it with None."""
        if folder:
            folder = str(folder).strip().strip('"')
            f = Path(folder).expanduser()
            if folder.startswith(("\\\\", "//")) or not f.is_absolute():
                raise ValueError("Give the full path of a folder on this computer.")
            if not f.is_dir():
                raise ValueError("There is no such folder.")
            f = f.resolve()
            if not package_in(f):
                raise ValueError("That folder is not PolarTrace. Choose the folder made by git clone, the one that holds python and crates.")
            folder = str(f)
        self.links.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.links.with_name("links.json.tmp")
        tmp.write_text(json.dumps({} if folder is None else {"polartrace": folder}, indent=1), encoding="utf-8")
        os.replace(tmp, self.links)
        self.stop("polartrace")
        return self.status()

    def spec(self):
        out = self.listed()
        if "polartrace" not in out:
            how, folder, pkg = self.find()
            if pkg and engine_ready(pkg):
                path = os.pathsep.join(p for p in (str(pkg), os.environ.get("PYTHONPATH")) if p)
                out = dict(out, polartrace={"command": "python", "args": ["-m", "polartrace.mcp", "--root", "{optics}"], "env": {"PYTHONPATH": path}})
        return out

    def names(self):
        return list(self.spec())

    def call(self, name, tool, args):
        spec = self.spec().get(name)
        if not spec:
            raise ValueError(self.status()["message"] if name == "polartrace" else "%s is not listed in mcp-servers.json." % name)
        with self.guard:
            lock = self.locks.setdefault(name, threading.Lock())
        with lock:
            s = self.live.get(name)
            try:
                if not s or s.p.poll() is not None:
                    self.folder.mkdir(parents=True, exist_ok=True)
                    s = self.live[name] = Session(spec, self.folder)
                r = s.ask("tools/call", {"name": tool, "arguments": args})
            except (OSError, queue.Empty):
                self.stop(name)
                raise ValueError("%s could not be started or stopped answering." % ("PolarTrace" if name == "polartrace" else name))
        text = "\n".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")
        out = r.get("structuredContent")
        if out is None:
            try:
                out = json.loads(text)
            except ValueError:
                out = None
        return {"ok": not r.get("isError"), "text": text, "data": out}

    def stop(self, name):
        s = self.live.pop(name, None)
        if s:
            try:
                s.p.stdin.close()
                s.p.wait(3)
            except Exception:
                s.p.kill()

    def close(self):
        for n in list(self.live):
            self.stop(n)
