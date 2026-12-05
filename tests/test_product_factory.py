import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from modules import product_factory as pf

class ProductFactoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.products = Path(self.tmp.name) / "products"
        self.releases = Path(self.tmp.name) / "releases"
        self.root = Path(self.tmp.name)
        self.p1 = patch.object(pf, "PRODUCTS", self.products)
        self.p2 = patch.object(pf, "ROOT", self.root)
        self.p1.start(); self.p2.start()
    def tearDown(self):
        self.p1.stop(); self.p2.stop(); self.tmp.cleanup()
    def test_create_product_workspace(self):
        result = pf.create_product("Invoice Helper", "utility", "Simple invoice tool")
        self.assertEqual(result["slug"], "invoice-helper")
        self.assertTrue((self.products / "invoice-helper" / "README.md").exists())
        self.assertTrue((self.products / "invoice-helper" / "tests" / "QA-CHECKLIST.md").exists())
    def test_duplicate_rejected(self):
        pf.create_product("Demo")
        with self.assertRaises(FileExistsError): pf.create_product("Demo")
    def test_invalid_category_rejected(self):
        with self.assertRaises(ValueError): pf.create_product("Demo", "unknown")
    def test_zip_package_created(self):
        pf.create_product("Pack Me")
        result = pf.package_product("pack-me")
        self.assertTrue((self.root / result).is_file())

if __name__ == "__main__": unittest.main()
