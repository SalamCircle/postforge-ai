"""Release build tests: static files only and deterministic versioning."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from scripts.build_hosted_frontend import build, FILES

ROOT = Path(__file__).resolve().parents[1]

class HostedFrontendBuildTests(unittest.TestCase):
    def test_version_and_allowlist(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            shutil.copytree(ROOT / "docs/mobile", source)
            a = build(source, root / "a")
            b = build(source, root / "b")
            self.assertEqual(a, b)
            out = root / "a/mobile"
            self.assertEqual({p.name for p in out.iterdir()}, set(FILES))
            self.assertEqual(json.loads((out / "manifest.webmanifest").read_text())["postforge_release"]["id"], a)
            self.assertIn('content="'+a+'"', (out / "index.html").read_text())
            self.assertIn("./api.mjs?v="+a, (out / "app.mjs").read_text())
            self.assertIn("./vault.mjs?v="+a, (out / "app.mjs").read_text())
            with (source / "style.css").open("a") as file:
                file.write("\n/* changed */\n")
            self.assertNotEqual(build(source, root / "c"), a)
            (source / "private.json").write_text("{}")
            with self.assertRaises(ValueError):
                build(source, root / "refused")
