"""Static checks for the Slice C web demo (no browser required)."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML_PATH = ROOT / "web" / "index.html"
JS_PATH = ROOT / "web" / "abacus.js"


class WebDemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = HTML_PATH.read_text(encoding="utf-8") if HTML_PATH.exists() else ""
        cls.js = JS_PATH.read_text(encoding="utf-8") if JS_PATH.exists() else ""
        cls.both = cls.html + "\n" + cls.js

    def test_files_exist(self):
        self.assertTrue(HTML_PATH.is_file(), "web/index.html missing")
        self.assertTrue(JS_PATH.is_file(), "web/abacus.js missing")
        self.assertGreater(len(self.html), 1000)
        self.assertGreater(len(self.js), 1000)

    def test_root_redirects_to_web(self):
        root = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("web/", root)

    def test_zero_external_resources(self):
        for text, name in ((self.html, "html"), (self.js, "js")):
            self.assertNotRegex(text, r"https?://", f"external URL in {name}")
            self.assertNotRegex(text, r"""(?:src|href)\s*=\s*["']//""",
                                f"protocol-relative URL in {name}")
            self.assertNotIn("@import", text)
            self.assertNotRegex(text, r"url\(\s*['\"]?https?:", name)
        # The only script is the local abacus.js; no CDN / fonts / images.
        scripts = re.findall(r"<script[^>]*\bsrc=[\"']([^\"']+)[\"']", self.html)
        self.assertEqual(scripts, ["abacus.js"])
        self.assertNotRegex(self.html, r"<link\b")
        self.assertNotRegex(self.html, r"<img\b")
        # No network calls from the simulation.
        for token in ("fetch(", "XMLHttpRequest", "WebSocket", "import("):
            self.assertNotIn(token, self.js)

    def test_labelled_simulation(self):
        self.assertIn("simulation", self.html.lower())
        self.assertIn("research toy", self.html.lower())

    def test_loading_state(self):
        self.assertIn('id="loading"', self.html)
        self.assertIn("Loading the abacus", self.html)
        self.assertIn('$("loading").hidden = true', self.js)
        self.assertIn("<noscript>", self.html)

    def test_controls_present(self):
        for element_id in ("operand", "btn-set", "btn-add", "btn-multiply",
                           "btn-reset", "btn-slip", "btn-check", "btn-repair",
                           "slip-kind", "rods", "shown-value", "expected-value",
                           "check-result", "log", "motion-toggle"):
            self.assertIn(f'id="{element_id}"', self.html, element_id)

    def test_add_multiply_and_animation(self):
        self.assertIn("runOperation(\"add\")", self.js)
        self.assertIn("runOperation(\"multiply\")", self.js)
        self.assertIn("animateTo", self.js)
        self.assertIn("transition:transform", self.html)  # animated beads
        self.assertIn("heaven", self.js)
        self.assertIn("earth", self.js)
        self.assertIn("Overflow", self.js)

    def test_slip_injection_and_position_check(self):
        self.assertIn("injectSlip", self.js)
        self.assertIn("impossible", self.html)
        self.assertIn("plausible", self.html)
        self.assertIn("checkPositions", self.js)
        self.assertIn("earth beads at the beam", self.js)
        self.assertIn("above nine", self.js)
        self.assertIn("ledger", self.js.lower())

    def test_register_comparison_counters_in_words(self):
        self.assertIn("Register machine", self.html)
        for element_id in ("c-bead-moves", "c-carries", "c-bead-ticks",
                           "c-reg-ops", "c-reg-ticks", "c-reg-value"):
            self.assertIn(f'id="{element_id}"', self.html, element_id)
        self.assertIn("function words(", self.js)
        self.assertIn("wordsWithNumeral", self.js)
        self.assertIn("registerAddOps", self.js)
        self.assertIn("registerMultiplyOps", self.js)

    def test_keyboard_and_reduced_motion(self):
        self.assertIn("prefers-reduced-motion", self.html)
        self.assertIn("prefers-reduced-motion", self.js)
        self.assertIn("reduced-motion", self.html)
        self.assertIn("ArrowUp", self.js)
        self.assertIn("ArrowDown", self.js)
        self.assertIn("keydown", self.js)
        for key in ('"a"', '"m"', '"s"', '"c"', '"r"'):
            self.assertIn(key, self.js)

    def test_accessibility_hooks(self):
        self.assertIn('aria-live="polite"', self.html)
        self.assertIn('lang="en"', self.html)
        self.assertIn("aria-label", self.js)
        self.assertIn(":focus-visible", self.html)


if __name__ == "__main__":
    unittest.main()
