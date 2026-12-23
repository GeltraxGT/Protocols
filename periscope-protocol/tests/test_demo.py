import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEMO = ROOT / "web" / "index.html"


class TestDemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = DEMO.read_text(encoding="utf-8")

    def test_demo_exists_and_root_redirects(self):
        self.assertTrue(DEMO.is_file())
        self.assertIn("web/", (ROOT / "index.html").read_text(encoding="utf-8"))

    def test_zero_external_resources(self):
        self.assertIsNone(re.search(r'(?:src|href)\s*=\s*["\']https?://', self.html))
        self.assertNotIn("@import", self.html)
        self.assertNotIn("url(http", self.html)

    def test_policies_and_scenarios(self):
        for value in ("periscope", "periscope_peek", "direct", "fixed_mirror"):
            self.assertIn(f'value="{value}"', self.html)
        for value in ("open", "obstructed", "watchful", "busy", "sparse", "glint"):
            self.assertIn(f'value="{value}"', self.html)

    def test_labelled_simulation_loading_and_accessibility(self):
        for needle in (
            "simulation",
            "Loading simulation",
            "prefers-reduced-motion",
            "aria-live",
            'role="meter"',
            "never by colour alone",
            "Counters, in words",
            "Exposure meter",
        ):
            self.assertIn(needle, self.html)


if __name__ == "__main__":
    unittest.main()
