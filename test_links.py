"""Checks how Solderbird finds PolarTrace. Run: python -m unittest test_links"""
import os, tempfile, unittest
from pathlib import Path
from unittest import mock
from mcp_client import EXE, Servers


def fake(folder, built=True):
    p = folder / "python" / "polartrace" / "agent"
    p.mkdir(parents=True)
    (p / "mcp_server.py").write_text("")
    if built:
        b = folder / "target" / "release"
        b.mkdir(parents=True)
        (b / EXE).write_text("")
    return folder


class Links(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.top = Path(t.name).resolve()
        self.app = self.top / "solderbird"
        self.app.mkdir()
        for p in (mock.patch("importlib.util.find_spec", return_value=None), mock.patch("shutil.which", return_value=None), mock.patch.dict(os.environ)):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("POLARTRACE_PT", None)
        self.s = Servers(self.app / "mcp-servers.json", self.top / "data")

    def test_without_polartrace(self):
        self.assertEqual(self.s.status()["state"], "none")
        self.assertEqual(self.s.names(), [])
        with self.assertRaisesRegex(ValueError, "not linked"):
            self.s.call("polartrace", "evaluate", {})

    def test_found_next_to_solderbird(self):
        fake(self.top / "polartrace")
        self.assertEqual((self.s.status()["state"], self.s.status()["how"]), ("ready", "beside"))
        self.assertEqual(self.s.names(), ["polartrace"])
        self.assertEqual(self.s.link("")["state"], "none")  # unlinked on purpose stays unlinked
        self.assertEqual(self.s.link(None)["state"], "ready")

    def test_linked_folder(self):
        f = fake(self.top / "else where" / "my lenses")
        for give in (f, f / "python", '"%s"' % f):
            self.assertEqual(self.s.link(str(give))["state"], "ready")
        self.assertIn(str(f / "python"), self.s.spec()["polartrace"]["env"]["PYTHONPATH"])
        f.rename(f.with_name("moved"))
        self.assertEqual(self.s.status()["state"], "missing")
        self.assertEqual(self.s.names(), [])

    def test_engine_not_built(self):
        r = self.s.link(str(fake(self.top / "pt", built=False)))
        self.assertEqual((r["state"], r["command"]), ("build", "cargo build --release"))
        self.assertEqual(self.s.names(), [])

    def test_refuses_other_folders(self):
        (self.top / "other").mkdir()
        for bad in (str(self.top / "other"), str(self.top / "nowhere"), "polartrace", r"\\server\share\polartrace", "//server/share"):
            with self.assertRaises(ValueError):
                self.s.link(bad)
        self.assertFalse(self.s.links.exists())

    def test_own_command_wins(self):
        self.s.file.write_text('{"mcpServers": {"polartrace": {"command": "x"}}}')
        self.assertEqual(self.s.spec()["polartrace"]["command"], "x")
        self.assertEqual(self.s.status()["how"], "file")


if __name__ == "__main__":
    unittest.main()
