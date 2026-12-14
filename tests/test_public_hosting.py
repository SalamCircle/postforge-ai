"""Offline checks for the root-ready public dashboard and setup."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class PublicHostingTests(unittest.TestCase):
    def test_root_entry_has_relative_dashboard(self):
        page = (ROOT / "index.html").read_text()
        self.assertIn("url=./docs/mobile/", page)
        self.assertIn('href="./docs/mobile/"', page)
        self.assertTrue((ROOT / ".nojekyll").is_file())
        for name in ("index.html", "app.mjs", "api.mjs", "style.css", "vault.mjs", "manifest.webmanifest", "sw.js"):
            self.assertTrue((ROOT / "docs/mobile" / name).is_file(), name)

    def test_guide_separates_private_publisher_and_public_host(self):
        guide = (ROOT / "docs/UNIFIED-HOSTING.md").read_text()
        self.assertIn("separate public website repository", guide)
        self.assertIn("main → / (root) → Save", guide)
        self.assertIn("Never connect the public website copy as a publishing workspace", guide)
        self.assertIn("https://github.com/SalamCircle/postforge-ai/generate", guide)

    def test_official_template_explains_private_user_workspaces(self):
        readme = (ROOT / "README.md").read_text()
        setup = (ROOT / "docs/UNIFIED-SETUP.md").read_text()
        foundation = (ROOT / "docs/UNIFIED-FOUNDATION.md").read_text()
        self.assertIn("already enabled as a GitHub template", readme)
        self.assertIn("not a shared publishing account", readme)
        self.assertIn("already-enabled official GitHub template", setup)
        self.assertIn("publishing workflows are intentionally skipped in the public source repository", setup)
        self.assertIn("Publishing, schedules, receipts and credentials belong in your own private copy", foundation)
        for content in (readme, setup, foundation):
            self.assertNotIn("once the owner enables the GitHub template setting", content)
            self.assertIn("https://github.com/SalamCircle/postforge-ai/generate", content)

    def test_live_first_use_panel_matches_active_template(self):
        page = (ROOT / "docs/mobile/index.html").read_text()
        illustration = (ROOT / "docs/assets/setup-detail-01-form.svg").read_text()
        self.assertIn("Template is ready", page)
        self.assertIn("The official GitHub template is already enabled", page)
        self.assertIn("Create your private workspace", page)
        self.assertNotIn("owner must enable it in GitHub settings", page)
        self.assertIn("Template is ready", illustration)
        self.assertIn("create your own private workspace", illustration)
        self.assertNotIn("owner must enable GitHub template", illustration)

    def test_optional_website_hosting_uses_active_template_guidance(self):
        page = (ROOT / "docs/mobile/index.html").read_text()
        guide = (ROOT / "docs/UNIFIED-HOSTING.md").read_text()
        self.assertIn("already-enabled GitHub template", page)
        self.assertIn("keep your publishing workspace private", page)
        self.assertIn("The official GitHub template is already enabled", guide)
        self.assertIn("official template creation form", guide)
        self.assertIn("skip these hosting steps", guide)
        self.assertNotIn("when enabled", page.lower())
        self.assertNotIn("Once the owner enables GitHub templates", guide)
        self.assertNotIn("until the owner activates it", guide)
