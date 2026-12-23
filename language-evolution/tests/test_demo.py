"""Static checks for the Slice C demo (web/, root redirect, favicon).

No browser needed: these assert the demo is self-contained (zero external
resources), labelled an in-browser simulation, accessible (loading state,
keyboard, reduced motion, status in words), and mirrors the core rules.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"


def read(path):
    return Path(path).read_text(encoding="utf-8")


class DemoFilesTest(unittest.TestCase):
    def test_files_exist(self):
        for rel in ("web/index.html", "web/style.css", "web/app.js",
                    "web/favicon.svg", "favicon.svg", "index.html"):
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_root_redirects_to_web(self):
        html = read(ROOT / "index.html")
        self.assertIn('url=web/', html)
        self.assertIn('href="web/"', html)

    def test_favicon_is_svg_and_linked(self):
        self.assertIn("<svg", read(WEB / "favicon.svg"))
        self.assertIn('href="favicon.svg"', read(WEB / "index.html"))


class SelfContainedTest(unittest.TestCase):
    def test_zero_external_resources(self):
        for rel in ("web/index.html", "web/style.css", "web/app.js", "index.html"):
            text = read(ROOT / rel)
            self.assertNotRegex(text, r'(?:src|href)\s*=\s*["\']https?://', rel)
            self.assertNotRegex(text, r'@import\s', rel)
            self.assertNotRegex(text, r'url\(\s*["\']?https?://', rel)
            self.assertNotIn("fetch(", text, rel)
            self.assertNotIn("XMLHttpRequest", text, rel)

    def test_local_assets_only(self):
        html = read(WEB / "index.html")
        self.assertIn('href="style.css"', html)
        self.assertIn('src="app.js"', html)


class LabellingAndAccessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read(WEB / "index.html")
        cls.css = read(WEB / "style.css")
        cls.js = read(WEB / "app.js")

    def test_labelled_in_browser_simulation(self):
        self.assertIn("in-browser simulation", self.html.lower())
        self.assertIn("no llm", self.html.lower())

    def test_loading_state(self):
        self.assertIn('id="loading"', self.html)
        self.assertIn("Loading simulation", self.html)
        self.assertIn('$("loading").hidden = true', self.js)

    def test_controls_present(self):
        for cid in ("play", "step", "reset", "cross", "mutation", "seed",
                    "status", "chart", "agents-a", "agents-b", "lex-a", "lex-b"):
            self.assertIn(f'id="{cid}"', self.html, cid)

    def test_keyboard_support(self):
        self.assertIn("keydown", self.js)
        for key in ('"p"', '"s"', '"r"'):
            self.assertIn(key, self.js)
        self.assertIn("Keyboard:", self.html)

    def test_reduced_motion_support(self):
        self.assertIn("prefers-reduced-motion", self.css)
        self.assertIn("prefers-reduced-motion", self.js)

    def test_status_in_words_not_colour_alone(self):
        self.assertIn('aria-live="polite"', self.html)
        self.assertIn("dialects nearly identical", self.js)
        self.assertIn("communication succeeded", self.js)
        self.assertIn('role="img"', self.html)  # chart described in words


class MirrorsCoreRulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = read(WEB / "app.js")

    def test_core_concepts_present(self):
        for token in ('ALPHABET = "abcd"', "inventCode", "mutateCode",
                      "ostensive", "inherit", "communityLexicon",
                      "lexiconDistance", "translate", "meaning pivot",
                      "SHORTEN_PROB", "FIDELITY", "sampleMeaning"):
            self.assertIn(token, self.js, token)

    def test_two_communities_and_dialect_tables(self):
        self.assertIn('["A", "B"]', self.js)
        self.assertIn("Majority dialect codes", read(WEB / "index.html"))

    def test_deterministic_seed(self):
        self.assertIn("makeRng", self.js)
        self.assertNotIn("Math.random", self.js)


if __name__ == "__main__":
    unittest.main()
