import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import database
from modules import storefront

class StorefrontTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db_path = self.root / "test.db"
        self.products = self.root / "products"
        self.products.mkdir()
        self.manifest = self.products / "sample-tool"
        self.manifest.mkdir()
        (self.manifest / "product.json").write_text(json.dumps({
            "name": "Sample Tool", "description": "A useful tool"
        }), encoding="utf-8")
        self.db_patch = patch.object(database, "DB", self.db_path)
        self.data_patch = patch.object(database, "DATA", self.root)
        self.db_patch.start()
        self.data_patch.start()
        self.storefront_path_patch = patch("pathlib.Path.resolve", autospec=True)
        # Use the real workspace path by redirecting the module's Path reference.
        self.path_patch = patch("modules.storefront.Path", Path)
        self.path_patch.start()
        database.initialize()
        with database.connect() as db:
            db.execute("INSERT INTO products(name,category,status,description,created_at) VALUES(?,?,?,?,?)",
                       ("Sample Tool", "utility", "draft", "A useful tool", database.now()))
        # The implementation locates products beside the module; patch its resolved root.
        self.root_patch = patch("modules.storefront.Path.resolve", return_value=self.root / "modules" / "storefront.py")
        self.root_patch.start()

    def tearDown(self):
        patch.stopall()
        self.tmp.cleanup()

    def test_listing_requires_product_workspace_and_approval(self):
        listing = storefront.create_listing("sample-tool", "manual", 4.5, "USD")
        self.assertEqual(listing["status"], "draft")
        approved = storefront.approve_listing(listing["id"])
        self.assertEqual(approved["status"], "approved")

    def test_import_orders_is_idempotent(self):
        content = "order_id,amount,currency,status\nA-1,10,USD,paid\nA-2,3,USD,pending\n"
        first = storefront.import_orders_csv(content, "manual")
        second = storefront.import_orders_csv(content, "manual")
        self.assertEqual(first["imported"], 2)
        self.assertEqual(second["duplicates_skipped"], 2)
        self.assertEqual(database.summary()["gross_sales"], 10.0)

    def test_invalid_amount_rejected(self):
        with self.assertRaises(ValueError):
            storefront.import_orders_csv("order_id,amount\nA-1,nope\n", "manual")

if __name__ == "__main__":
    unittest.main()
