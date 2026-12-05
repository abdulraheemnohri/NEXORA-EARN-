import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from modules import web_builder

class WebsiteBuilderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.sites = root / "websites"
        self.releases = root / "releases"
        self.p1 = patch.object(web_builder, "SITES", self.sites)
        self.p2 = patch.object(web_builder, "RELEASES", self.releases)
        self.p1.start(); self.p2.start()
        self.root_patch = patch.object(web_builder, "ROOT", root)
        self.root_patch.start()
    def tearDown(self):
        patch.stopall()
        self.tmp.cleanup()
    def test_generate_complete_static_site(self):
        site = web_builder.create_website("Demo Product", "A useful tool", "A clear product description.", "Fast\nPrivate", canonical_url="https://example.test")
        folder = self.sites / site["slug"]
        self.assertTrue((folder / "index.html").exists())
        html = (folder / "index.html").read_text(encoding="utf-8")
        self.assertIn('name="description"', html)
        self.assertIn("Fast", html)
        self.assertTrue((folder / "sitemap.xml").exists())
        self.assertIn("https://example.test/", (folder / "sitemap.xml").read_text(encoding="utf-8"))
        self.assertTrue((folder / "robots.txt").exists())
        self.assertTrue((folder / "privacy.html").exists())
        self.assertTrue((folder / "terms.html").exists())
    def test_escape_untrusted_content(self):
        web_builder.create_website("Safe Site", "Tagline", "<script>alert(1)</script>", "<img src=x>")
        html = (self.sites / "safe-site" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertNotIn("<img src=x>", html)
    def test_reject_non_https_urls(self):
        with self.assertRaises(ValueError):
            web_builder.create_website("Demo", "Tag", "Description", cta_url="http://bad.test")
        with self.assertRaises(ValueError):
            web_builder.create_website("Demo", "Tag", "Description", canonical_url="http://bad.test")
    def test_duplicate_and_invalid_names(self):
        web_builder.create_website("Demo", "Tag", "Description")
        with self.assertRaises(FileExistsError):
            web_builder.create_website("Demo", "Tag", "Description")
        with self.assertRaises(ValueError):
            web_builder.create_website("***", "Tag", "Description")
    def test_package_export(self):
        web_builder.create_website("Export Me", "Tag", "Description")
        path = web_builder.package_website("export-me")
        self.assertTrue((Path(web_builder.ROOT) / path).exists())
        with self.assertRaises(FileNotFoundError):
            web_builder.package_website("../outside")

if __name__ == "__main__":
    unittest.main()
