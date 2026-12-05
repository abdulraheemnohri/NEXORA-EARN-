import unittest
from core.database import SCHEMA
import sqlite3

class DatabaseSchemaTests(unittest.TestCase):
    def test_schema_creates_tables(self):
        db = sqlite3.connect(":memory:")
        db.executescript(SCHEMA)
        names = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"products","leads","transactions","tasks","audit_log"}.issubset(names))

    def test_transaction_kinds_are_constrained(self):
        db = sqlite3.connect(":memory:")
        db.executescript(SCHEMA)
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO transactions(kind,amount,currency,occurred_at) VALUES('transfer',1,'PKR','now')")

if __name__ == "__main__":
    unittest.main()
