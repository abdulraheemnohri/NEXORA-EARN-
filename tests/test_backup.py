import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import database
from modules import backup

class BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.db_patch = patch.object(database, "DB", root / "nexora.db")
        self.data_patch = patch.object(database, "DATA", root)
        self.backup_patch = patch.object(backup, "BACKUP_DIR", root / "backups")
        self.db_patch.start(); self.data_patch.start(); self.backup_patch.start()
        database.initialize()
        database.record_event("test.seed", "before backup")

    def tearDown(self):
        patch.stopall()
        self.tmp.cleanup()

    def test_create_verify_and_list_backup(self):
        item = backup.create_backup()
        self.assertTrue(item["name"].endswith(".db"))
        self.assertEqual(item["integrity"], "ok")
        self.assertEqual(len(backup.list_backups()), 1)

    def test_restore_creates_safety_snapshot(self):
        item = backup.create_backup()
        database.record_event("test.after", "remove after restore")
        result = backup.restore_backup(item["name"])
        self.assertEqual(result["integrity"], "ok")
        self.assertIn("pre-restore", result["safety_backup"])
        self.assertGreaterEqual(len(backup.list_backups()), 2)

    def test_rejects_path_traversal(self):
        with self.assertRaises(ValueError):
            backup.restore_backup("../outside.db")

    def test_security_report(self):
        report = backup.security_report()
        self.assertEqual(report["checks"][0]["status"], "pass")
        self.assertTrue(any(x["name"] == "Backup encryption" and x["status"] == "warning" for x in report["checks"]))
        self.assertTrue(any(x["name"] == "Loopback Host and Origin validation" and x["status"] == "pass" for x in report["checks"]))

if __name__ == "__main__":
    unittest.main()
