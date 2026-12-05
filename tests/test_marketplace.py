import tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
from core import database
from modules import marketplace

class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.patches=[patch.object(database,"DB",self.root/"db.sqlite"),patch.object(database,"DATA",self.root),
          patch.object(marketplace,"ROOT",self.root),patch.object(marketplace,"PRODUCTS",self.root/"products"),
          patch.object(marketplace,"RELEASES",self.root/"releases")]
        for p in self.patches:p.start()
        database.initialize()
        folder=self.root/"products"/"sample-product";folder.mkdir(parents=True)
        (folder/"product.json").write_text(json.dumps({"name":"Sample Product"}),encoding="utf-8")
        (folder/"README.md").write_text("A test product",encoding="utf-8")
    def tearDown(self):patch.stopall();self.tmp.cleanup()
    def test_release_requires_approval_for_download(self):
        r=marketplace.create_release("sample-product","1.0.0","First release")
        self.assertEqual(r["status"],"draft")
        with self.assertRaises(FileNotFoundError):marketplace.prepare_download("sample-product")
        marketplace.approve_release(r["id"])
        d=marketplace.prepare_download("sample-product")
        self.assertTrue(d["path"].is_file())
        self.assertEqual(marketplace.download_stats()[0]["downloads"],1)
    def test_purchase_and_duplicate_order(self):
        p=marketplace.create_purchase("sample-product","buyer-1","order-1",12.5,"USD","paid")
        self.assertEqual(p["status"],"paid")
        with self.assertRaises(ValueError):marketplace.create_purchase("sample-product","buyer-1","order-1",12.5,"USD","paid")
        self.assertEqual(database.summary()["gross_sales"],0)
    def test_license_hash_verification_and_revoke(self):
        p=marketplace.create_purchase("sample-product","buyer-2","order-2",100,"PKR","paid")
        key=marketplace.issue_license("sample-product",p["id"])
        self.assertTrue(marketplace.verify_license("sample-product",key["license_key"])["valid"])
        self.assertNotIn("license_key",marketplace.list_licenses()[0])
        marketplace.set_license_status(key["id"],"revoked")
        self.assertFalse(marketplace.verify_license("sample-product",key["license_key"])["valid"])
    def test_channel_validation(self):
        c=marketplace.add_market_channel("Directory","https://example.org","unknown")
        self.assertEqual(c["cost"],"unknown")
        with self.assertRaises(ValueError):marketplace.add_market_channel("bad","http://example.org")
    def test_expiry_and_validation(self):
        p=marketplace.create_purchase("sample-product","buyer-3","order-3",1,"PKR","paid")
        key=marketplace.issue_license("sample-product",p["id"],"2020-01-01")
        self.assertFalse(marketplace.verify_license("sample-product",key["license_key"])["valid"])
        with self.assertRaises(ValueError):marketplace.create_release("../bad","1.0")
        with self.assertRaises(ValueError):marketplace.create_release("sample-product","bad version")

if __name__=="__main__":unittest.main()
