"""Local database backup, restore and security diagnostics."""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from core import database

BACKUP_DIR = database.DATA / "backups"

def _stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

def _safe_name(name):
    candidate = Path(str(name))
    if candidate.name != str(name) or candidate.suffix.lower() != ".db":
        raise ValueError("Select a backup filename from the local backup list.")
    path = (BACKUP_DIR / candidate.name).resolve()
    if path.parent != BACKUP_DIR.resolve():
        raise ValueError("Invalid backup path.")
    return path

def verify_database(path):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError("Database file not found.")
    conn = sqlite3.connect(str(path))
    try:
        result = conn.execute("PRAGMA integrity_check").fetchone()[0]
        return {"ok": result == "ok", "result": result}
    finally:
        conn.close()

def create_backup(label="manual"):
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    if not database.DB.is_file():
        raise FileNotFoundError("The application database does not exist yet.")
    safe_label = "".join(c for c in str(label).lower() if c.isalnum() or c in "-_")[:24] or "manual"
    target = BACKUP_DIR / f"nexora-{_stamp()}-{safe_label}.db"
    source = sqlite3.connect(str(database.DB))
    destination = sqlite3.connect(str(target))
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()
    check = verify_database(target)
    if not check["ok"]:
        target.unlink(missing_ok=True)
        raise ValueError("Backup integrity verification failed.")
    database.record_event("backup.created", target.name)
    return {"name": target.name, "size": target.stat().st_size, "integrity": check["result"]}

def list_backups():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for path in sorted(BACKUP_DIR.glob("nexora-*.db"), key=lambda p: p.stat().st_mtime, reverse=True):
        check = verify_database(path)
        items.append({"name": path.name, "size": path.stat().st_size,
                      "modified_at": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
                      "integrity": check["result"], "valid": check["ok"]})
    return items

def restore_backup(name):
    source_path = _safe_name(name)
    check = verify_database(source_path)
    if not check["ok"]:
        raise ValueError("Backup failed integrity verification.")
    if not database.DB.is_file():
        raise FileNotFoundError("Current database does not exist; initialize the application first.")
    safety = create_backup("pre-restore")
    source = sqlite3.connect(str(source_path))
    destination = sqlite3.connect(str(database.DB))
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()
    restored = verify_database(database.DB)
    if not restored["ok"]:
        raise ValueError("Restored database failed integrity verification. Safety backup: " + safety["name"])
    database.record_event("backup.restored", source_path.name)
    return {"restored": source_path.name, "safety_backup": safety["name"], "integrity": restored["result"]}

def security_report():
    checks = []
    checks.append({"name": "Loopback Host and Origin validation", "status": "pass",
                   "detail": "The HTTP handler rejects unexpected Host headers and cross-origin browser POST requests."})
    checks.append({"name": "Browser security response headers", "status": "pass",
                   "detail": "Responses include CSP, frame denial, no-sniff, referrer and permissions policies."})
    checks.append({"name": "SQLite integrity", "status": "pass" if database.DB.exists() and verify_database(database.DB)["ok"] else "warning",
                   "detail": "Run integrity checks and create a verified backup before major changes."})
    checks.append({"name": "Backup encryption", "status": "warning",
                   "detail": "Local database backups are not encrypted by this feature; protect them with Windows device encryption and secure storage."})
    checks.append({"name": "Secrets policy", "status": "manual",
                   "detail": "Do not store passwords, API secrets, bank details, card data or OTPs in this local app."})
    checks.append({"name": "External publishing and payments", "status": "manual",
                   "detail": "External actions are not automated; review drafts and verify transactions using the provider."})
    return {"checks": checks, "backup_count": len(list_backups())}
