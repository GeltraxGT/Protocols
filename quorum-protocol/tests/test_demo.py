import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "web"


class DemoFiles(unittest.TestCase):
    def test_demo_files_exist(self):
        for name in ("index.html", "app.js", "style.css"):
            self.assertTrue((WEB / name).is_file(), f"missing web/{name}")

    def test_no_external_resources(self):
        for name in ("index.html", "app.js", "style.css"):
            text = (WEB / name).read_text(encoding="utf-8")
            self.assertNotRegex(text, r"https?://", f"external URL in web/{name}")
            self.assertNotRegex(text, r"url\(\s*['\"]?//", f"protocol-relative URL in web/{name}")
            self.assertNotRegex(text, r"@import", f"@import in web/{name}")

    def test_research_toy_banner_and_loading(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertIn("RESEARCH TOY", html)
        self.assertIn('id="loading"', html)
        self.assertIn("in-browser simulation", html)

    def test_accessibility_hooks(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        css = (WEB / "style.css").read_text(encoding="utf-8")
        js = (WEB / "app.js").read_text(encoding="utf-8")
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn(":focus-visible", css)
        self.assertIn("aria-live", html)
        # members are real buttons -> keyboard operable
        self.assertIn('document.createElement("button")', js)
        self.assertIn("aria-label", js)

    def test_controls_and_counters_present(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        for element_id in (
            "policy", "approve-next", "steal", "offline", "coerce",
            "new-proposal", "reset", "execute",
            "c-approvals", "c-attacker", "c-available",
            "c-execute", "c-compromised", "c-blocked",
        ):
            self.assertIn(f'id="{element_id}"', html, element_id)
        for policy in ("single", "2-of-3", "3-of-5", "4-of-7"):
            self.assertIn(f'value="{policy}"', html, policy)

    def test_quorum_rules_in_js(self):
        js = (WEB / "app.js").read_text(encoding="utf-8")
        # execute only at >= k honest approvals; compromise only at >= k attacker shares
        self.assertIn("honest()>=policy().k", js)
        self.assertIn("attackerShares()>=policy().k", js)
        self.assertIn("1 steal compromises", js)


if __name__ == "__main__":
    unittest.main()
