"""Solderbird as an MCP server, so an AI app can design in it.

  python mcp_server.py [--port 7325] [--data FOLDER]

Speaks JSON-RPC over stdin and stdout, one message per line. The work happens in the open Solderbird
window, where every change shows at once and can be undone. If Solderbird is not running, the first
call starts it. The tools are described in web/agent-tools.json and carried out by web/js/agent.js.
"""
import argparse, json, subprocess, sys, time, urllib.error, urllib.request, webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSIONS = ["2025-06-18", "2025-03-26", "2024-11-05"]
SLOW = {"place_and_route": 580, "run_bench": 400, "optics_polartrace": 590, "export_package": 300, "fly_mission": 300, "simulate": 300, "check_physics": 300}
HELP = ("Solderbird is an electronics workbench: schematic, board, simulation, a drone, VR and AR headsets, and factory files. "
        "Start with overview. Units are millimetres, volts, amps and watts unless a name says otherwise. A connection is a net name on a pin. "
        "After changing a circuit, call place_and_route and then check_design. Every change shows in the user's window and undo reverts it. "
        "Projects are saved automatically, so use copy_project before large experiments on the user's own work.")


class Link:
    def __init__(self, port, data):
        self.url, self.port, self.data = "http://127.0.0.1:%d" % port, port, data

    def ask(self, path, body=None, wait=10):
        r = urllib.request.Request(self.url + path, None if body is None else json.dumps(body).encode(),
                                   {"X-Fiducial": "1", "Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=wait) as f:
            return json.loads(f.read())

    def ready(self):
        """Makes sure the server runs and a window is open."""
        try:
            ping = self.ask("/api/ping")
        except (OSError, ValueError):
            cmd = [sys.executable, str(HERE / "server.py"), "--port", str(self.port), "--open"] + (["--data", self.data] if self.data else [])
            subprocess.Popen(cmd, cwd=str(HERE), stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
            ping = None
        opened = ping is None
        end = time.time() + 40
        while time.time() < end:
            try:
                if self.ask("/api/ping").get("app") != "fiducial":
                    raise RuntimeError("Another program is using port %d." % self.port)
                if self.ask("/api/agent")["windows"]:
                    return
                if not opened:
                    webbrowser.open(self.url.replace("127.0.0.1", "localhost") + "/")
                    opened = True
            except urllib.error.HTTPError:
                raise RuntimeError("The running Solderbird is an older version. Close its black window and start it again.")
            except OSError:
                pass
            time.sleep(0.5)
        raise RuntimeError("Solderbird did not open a window. Start it with Start Solderbird.bat and try again.")

    def call(self, tool, args):
        wait = SLOW.get(tool, 120)
        try:
            if not self.ask("/api/agent")["windows"]:
                self.ready()
        except OSError:
            self.ready()
        r = self.ask("/api/agent/call", {"tool": tool, "args": args, "wait": wait}, wait + 15)
        if r.get("error") == "no-window":
            self.ready()
            r = self.ask("/api/agent/call", {"tool": tool, "args": args, "wait": wait}, wait + 15)
        return r


def tools():
    return json.loads((HERE / "web" / "agent-tools.json").read_text(encoding="utf-8"))


def handle(link, m):
    method, p = m.get("method"), m.get("params") or {}
    if method == "initialize":
        v = p.get("protocolVersion")
        return {"protocolVersion": v if v in VERSIONS else VERSIONS[0], "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "solderbird", "title": "Solderbird", "version": "1.0.0"}, "instructions": HELP}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": tools()}
    if method == "tools/call":
        t = next((t for t in tools() if t["name"] == p.get("name")), None)
        if not t:
            raise LookupError(-32602, "Unknown tool: %s" % p.get("name"))
        args = p.get("arguments") or {}
        props = t["inputSchema"].get("properties", {})
        bad = [k for k in args if k not in props]
        miss = [k for k in t["inputSchema"].get("required", []) if k not in args]
        if bad or miss:
            return fail("%s takes %s.%s%s" % (t["name"], ", ".join(props) or "no arguments", " Unknown: %s." % ", ".join(bad) if bad else "", " Missing: %s." % ", ".join(miss) if miss else ""))
        try:
            r = link.call(t["name"], args)
        except (RuntimeError, OSError, ValueError) as e:
            return fail(str(e))
        if r.get("error"):
            return fail(r["error"])
        out = []
        if r.get("image"):
            out.append({"type": "image", "data": r["image"], "mimeType": "image/png"})
        if r.get("result") is not None:
            out.append({"type": "text", "text": json.dumps(r["result"], ensure_ascii=False)})
        return {"content": out or [{"type": "text", "text": "Done."}], "isError": False}
    raise LookupError(-32601, "Unknown method: %s" % method)


def fail(text):
    return {"content": [{"type": "text", "text": text}], "isError": True}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7325)
    ap.add_argument("--data")
    a = ap.parse_args()
    link, out = Link(a.port, a.data), sys.stdout.buffer

    def send(m):
        out.write(json.dumps(m, ensure_ascii=False).encode() + b"\n")
        out.flush()

    for line in sys.stdin.buffer:
        if not line.strip():
            continue
        try:
            m = json.loads(line)
        except ValueError:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Not valid JSON."}})
            continue
        if not isinstance(m, dict) or "id" not in m or "method" not in m:
            continue  # a notification, or an answer to something never asked
        try:
            send({"jsonrpc": "2.0", "id": m["id"], "result": handle(link, m)})
        except LookupError as e:
            send({"jsonrpc": "2.0", "id": m["id"], "error": {"code": e.args[0], "message": e.args[1]}})
        except Exception as e:
            send({"jsonrpc": "2.0", "id": m["id"], "error": {"code": -32603, "message": str(e) or type(e).__name__}})


if __name__ == "__main__":
    main()
