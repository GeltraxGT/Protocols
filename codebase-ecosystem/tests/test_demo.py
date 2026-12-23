import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
FILES = {
    "index.html": WEB / "index.html",
    "ecosystem.js": WEB / "ecosystem.js",
    "style.css": WEB / "style.css",
}


def read(name):
    return FILES[name].read_text(encoding="utf-8")


class DemoFiles(unittest.TestCase):
    def test_files_exist(self):
        for name, path in FILES.items():
            self.assertTrue(path.is_file(), f"missing web/{name}")
            self.assertGreater(path.stat().st_size, 0, f"empty web/{name}")

    def test_no_external_urls(self):
        # No http/https in any src/href, and no absolute URLs at all:
        # the demo is self-contained with zero external resources.
        for name in FILES:
            text = read(name)
            self.assertIsNone(
                re.search(r"""(?:src|href)\s*=\s*["']https?://""", text),
                f"external src/href in web/{name}",
            )
            self.assertNotIn("http://", text, f"external URL in web/{name}")
            self.assertNotIn("https://", text, f"external URL in web/{name}")
            self.assertNotIn("@import", text, f"CSS import in web/{name}")
            self.assertIsNone(
                re.search(r"url\(\s*['\"]?https?://", text),
                f"external CSS url() in web/{name}",
            )

    def test_local_assets_linked(self):
        html = read("index.html")
        self.assertIn('href="style.css"', html)
        self.assertIn('src="ecosystem.js"', html)
        self.assertIn("<canvas", html)


class DemoLabels(unittest.TestCase):
    def test_honest_label(self):
        self.assertIn("In-browser simulation", read("index.html"))

    def test_controls_present(self):
        html = read("index.html")
        for label in ("Play", "Step one generation", "Reset",
                      "Managed", "Static", "Management mode"):
            self.assertIn(label, html)
        # Pause is the toggled label of the play/pause button.
        self.assertIn('"Pause"', read("ecosystem.js"))

    def test_readouts_in_words(self):
        html = read("index.html")
        for label in ("Generation", "Dead fraction", "Diversity",
                       "Population", "Mean fitness", "Total size",
                       "change cost", "Species legend (in words)"):
            self.assertIn(label, html)
        js = read("ecosystem.js")
        # Verbal interpretation, not colour alone.
        self.assertIn("deadWords", js)
        self.assertIn("diversityWords", js)
        self.assertIn("grey with a cross", html)

    def test_loading_state_first(self):
        html = read("index.html")
        self.assertIn("Loading ecosystem", html)
        self.assertIn('id="loading"', html)
        self.assertIn("loading.hidden = true", read("ecosystem.js"))

    def test_reduced_motion_and_keyboard(self):
        self.assertIn("prefers-reduced-motion", read("style.css"))
        js = read("ecosystem.js")
        self.assertIn("prefers-reduced-motion", js)
        self.assertIn("keydown", js)
        for key in ('"s"', '"r"', '"m"', '" "'):
            self.assertIn(key, js)

    def test_canvas_semantics_stated(self):
        html = read("index.html")
        self.assertIn("radius = size", html)
        self.assertIn("colour = species", html)
        self.assertIn('aria-live="polite"', html)


class DemoRulesMirror(unittest.TestCase):
    def test_core_rules_mirrored_in_js(self):
        js = read("ecosystem.js").lower()
        for term in ("fitness", "starvation", "reproduction", "speciation",
                     "pruning", "accumulates", "cooperation",
                     "carrying capacity", "shannon", "managed", "static"):
            self.assertIn(term, js)


if __name__ == "__main__":
    unittest.main()
