import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


class DemoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = (WEB / "index.html").read_text(encoding="utf-8")
        cls.js = (WEB / "bonsai.js").read_text(encoding="utf-8")
        cls.root_index = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.all_demo = cls.index + cls.js + cls.root_index

    def test_files_exist(self):
        self.assertTrue((WEB / "index.html").is_file())
        self.assertTrue((WEB / "bonsai.js").is_file())
        self.assertTrue((ROOT / "index.html").is_file())

    def test_no_external_urls(self):
        # No http/https anywhere in the demo: no CDN, fonts, images, links.
        self.assertNotIn("http://", self.all_demo)
        self.assertNotIn("https://", self.all_demo)
        # No protocol-relative or absolute-path resource references either.
        for match in re.finditer(r'(?:src|href)\s*=\s*"([^"]*)"', self.all_demo):
            url = match.group(1)
            self.assertFalse(url.startswith("//"), url)
            self.assertFalse(url.startswith("/"), url)
        self.assertNotIn("@import", self.all_demo)
        self.assertNotIn("url(", self.index)

    def test_favicon_inline_data_uri(self):
        self.assertIn('rel="icon" href="data:image/svg+xml,', self.index)
        self.assertIn('rel="icon" href="data:image/svg+xml,', self.root_index)

    def test_honest_simulation_label(self):
        self.assertIn("In-browser simulation", self.index)
        self.assertIn("not real trees or real systems", self.index)

    def test_root_redirects_to_web(self):
        self.assertIn('url=web/', self.root_index)
        self.assertIn('href="web/"', self.root_index)

    def test_policy_names_present(self):
        for policy in ("bonsai", "unpruned", "rewrite"):
            self.assertIn(f'data-policy="{policy}"', self.index)
            self.assertIn(f'"{policy}"', self.index)

    def test_scenario_buttons_present(self):
        for scenario in (
            "steady_pressure",
            "feature_flood",
            "shifting_taste",
            "maintenance_drought",
            "legacy_debt",
        ):
            self.assertIn(f'data-scenario="{scenario}"', self.index)

    def test_controls_and_accessibility_hooks(self):
        for element_id in ("play", "step", "reset", "seed", "status", "loading"):
            self.assertIn(f'id="{element_id}"', self.index)
        self.assertIn('aria-live="polite"', self.index)
        self.assertIn("prefers-reduced-motion", self.index)
        self.assertIn("prefers-reduced-motion", self.js)
        self.assertIn("keydown", self.js)
        self.assertIn("ArrowRight", self.js)

    def test_counters_in_words(self):
        for word in (
            "Size",
            "Branches alive",
            "Health",
            "Delivered value",
            "Rejected value",
            "Pruned value",
            "Total cost",
            "Root mass",
            "Season",
        ):
            self.assertIn(word, self.index)

    def test_seeded_trace_and_seasons_in_code(self):
        # Deterministic PRNG + shared trace + labelled seasons.
        self.assertIn("mulberry32", self.index)
        self.assertIn("makeTrace", self.index)
        self.assertIn('"growth"', self.index)
        self.assertIn('"rest"', self.index)
        self.assertIn("Season: REST", self.js)
        self.assertIn("Season: GROWTH", self.js)


if __name__ == "__main__":
    unittest.main()
