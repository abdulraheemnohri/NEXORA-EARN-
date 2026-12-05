import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import database
from modules import scheduler

class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.patches = [patch.object(database, "DB", root / "nexora.db"),
                        patch.object(database, "DATA", root),
                        patch("modules.backup.BACKUP_DIR", root / "backups")]
        for item in self.patches: item.start()
        database.initialize()

    def tearDown(self):
        patch.stopall()
        self.tmp.cleanup()

    def _make_due(self, job):
        with database.connect() as db:
            db.execute("UPDATE automation_jobs SET next_run_at=? WHERE id=?",
                       ("2000-01-01T00:00:00+00:00", job["id"]))

    def test_allowlisted_reminder_executes_and_records_history(self):
        job = scheduler.create_job("Lead follow-ups", "lead_followup_reminder", 3600)
        self._make_due(job)
        result = scheduler.run_due(now="2099-01-01T00:00:00+00:00")
        self.assertEqual(result[0]["status"], "success")
        self.assertIn("leads need pipeline review", result[0]["message"])
        self.assertEqual(scheduler.list_runs()[0]["status"], "success")

    def test_scheduled_backup_job(self):
        job = scheduler.create_job("Daily backup", "backup", 86400)
        self._make_due(job)
        result = scheduler.run_due(now="2099-01-01T00:00:00+00:00")
        self.assertEqual(result[0]["status"], "success")
        self.assertTrue(list((Path(self.tmp.name) / "backups").glob("*.db")))

    def test_pause_and_resume(self):
        job = scheduler.create_job("Finance review", "finance_summary", 3600)
        self.assertEqual(scheduler.set_job_status(job["id"], "paused")["status"], "paused")
        self.assertEqual(scheduler.set_job_status(job["id"], "active")["status"], "active")

    def test_rejects_unsafe_job_and_bad_interval(self):
        with self.assertRaises(ValueError):
            scheduler.create_job("Run command", "shell")
        with self.assertRaises(ValueError):
            scheduler.create_job("Too frequent", "backup", 10)

if __name__ == "__main__":
    unittest.main()
