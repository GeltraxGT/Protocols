import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "web"


class DemoFiles(unittest.TestCase):
    def test_demo_files_exist(self):
        self.assertTrue((WEB / "index.html").is_file())
        self.assertTrue((WEB / "aegis.js").is_file())
        self.assertTrue((ROOT / "index.html").is_file())

    def test_root_redirects_to_web(self):
        text = (ROOT / "index.html").read_text()
        self.assertIn("url=web/", text)
        self.assertIn('href="web/"', text)

    def test_no_external_resources(self):
        for path in (WEB / "index.html", WEB / "aegis.js", ROOT / "index.html"):
            text = path.read_text()
            self.assertNotRegex(text, r"https?://", str(path))
            self.assertNotRegex(text, r'(?:src|href)\s*=\s*["\']//', str(path))
            self.assertNotIn("@import", text, str(path))

    def test_banner_and_labelling(self):
        html = (WEB / "index.html").read_text()
        self.assertIn("RESEARCH TOY", html)
        self.assertIn("Not cryptography", html)
        self.assertIn("in-browser simulation", html)
        self.assertIn("modelled", html.lower())
        js = (WEB / "aegis.js").read_text()
        self.assertIn("RESEARCH TOY", js)
        self.assertIn("modelled", js.lower())

    def test_demo_features_present(self):
        html = (WEB / "index.html").read_text()
        for marker in ("attacker", "ablation", "client-epoch", "server-epoch",
                       "policy", "counters", "bars", "loading",
                       "prefers-reduced-motion", "aria-live"):
            self.assertIn(marker, html, marker)
        js = (WEB / "aegis.js").read_text()
        for marker in ("negotiate", "DETECTED AND REFUSED",
                       "DOWNGRADE SUCCEEDED", "aegis-hybrid-768",
                       "aegis-hybrid-1024", "aegis-pq-only-768",
                       "tls13-x25519", "aegis-legacy-rsa",
                       "preferredForEpoch"):
            self.assertIn(marker, js, marker)

    def test_status_in_words_not_colour_alone(self):
        js = (WEB / "aegis.js").read_text()
        # Outcome text is set as words on the status element.
        self.assertRegex(js, re.compile(r'status\.textContent\s*=\s*result\.reason'))
        self.assertIn("Shield:", js)


if __name__ == "__main__":
    unittest.main()
