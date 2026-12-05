"""Safe, local automation scheduler. Jobs are allowlisted; no shell or arbitrary code execution."""
import json
import threading
import time
from datetime import datetime, timedelta, timezone
from core import database

MIN_INTERVAL = 60
MAX_INTERVAL = 365 * 24 * 60 * 60
JOB_TYPES = {"backup", "lead_followup_reminder", "content_calendar_reminder", "finance_summary"}
_lock = threading.Lock()
_stop = threading.Event()
_worker = None

def _parse_time(value):
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Run time must be an ISO-8601 date/time.") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)

def create_job(name, job_type, interval_seconds=86400, first_run_at=""):
    name = str(name).strip()
    if not name or len(name) > 100:
        raise ValueError("Job name is required (maximum 100 characters).")
    if job_type not in JOB_TYPES:
        raise ValueError("Unsupported job type.")
    try:
        interval = int(interval_seconds)
    except (TypeError, ValueError) as exc:
        raise ValueError("Interval must be an integer number of seconds.") from exc
    if interval < MIN_INTERVAL or interval > MAX_INTERVAL:
        raise ValueError("Interval must be between 60 seconds and 365 days.")
    next_run = _parse_time(first_run_at) if first_run_at else datetime.now(timezone.utc) + timedelta(seconds=interval)
    stamp = database.now()
    with database.connect() as db:
        cur = db.execute("""INSERT INTO automation_jobs
            (name,job_type,interval_seconds,next_run_at,status,payload,created_at,updated_at)
            VALUES(?,?,?,?,?,?,?,?)""",
            (name, job_type, interval, next_run.isoformat(timespec="seconds"), "active", "{}", stamp, stamp))
        job_id = cur.lastrowid
    database.record_event("scheduler.job_created", f"{job_id}: {name} ({job_type})")
    return get_job(job_id)

def get_job(job_id):
    with database.connect() as db:
        row = db.execute("SELECT * FROM automation_jobs WHERE id=?", (int(job_id),)).fetchone()
        return dict(row) if row else None

def list_jobs():
    with database.connect() as db:
        return [dict(row) for row in db.execute("SELECT * FROM automation_jobs ORDER BY id DESC").fetchall()]

def list_runs(limit=50):
    with database.connect() as db:
        return [dict(row) for row in db.execute(
            "SELECT r.*,j.name AS job_name FROM automation_runs r JOIN automation_jobs j ON j.id=r.job_id ORDER BY r.id DESC LIMIT ?",
            (max(1, min(int(limit), 200)),)).fetchall()]

def set_job_status(job_id, status):
    if status not in {"active", "paused"}:
        raise ValueError("Status must be active or paused.")
    with database.connect() as db:
        cur = db.execute("UPDATE automation_jobs SET status=?,updated_at=? WHERE id=?",
                         (status, database.now(), int(job_id)))
        if not cur.rowcount:
            raise FileNotFoundError("Automation job not found.")
    database.record_event("scheduler.job_status", f"{job_id}: {status}")
    return get_job(job_id)

def _perform(job):
    kind = job["job_type"]
    if kind == "backup":
        from modules.backup import create_backup
        result = create_backup("scheduled")
        return "Verified backup created: " + result["name"]
    if kind == "lead_followup_reminder":
        with database.connect() as db:
            count = db.execute("SELECT COUNT(*) FROM leads WHERE status IN ('new','contacted','qualified','proposal')").fetchone()[0]
        return f"Follow-up review reminder: {count} leads need pipeline review."
    if kind == "content_calendar_reminder":
        with database.connect() as db:
            count = db.execute("SELECT COUNT(*) FROM marketing_content WHERE status IN ('draft','approved','scheduled')").fetchone()[0]
        return f"Content calendar review reminder: {count} items are in progress."
    if kind == "finance_summary":
        from modules.finance import report_by_currency
        report = report_by_currency()
        return "Finance summary prepared for " + str(len(report)) + " currency group(s); no money moved."
    raise ValueError("Unsupported job type.")

def run_due(now=None):
    current = _parse_time(now) if now else datetime.now(timezone.utc)
    with _lock:
        with database.connect() as db:
            due = [dict(row) for row in db.execute(
                "SELECT * FROM automation_jobs WHERE status='active' AND next_run_at<=? ORDER BY next_run_at,id",
                (current.isoformat(timespec="seconds"),)).fetchall()]
        results = []
        for job in due:
            started = database.now()
            try:
                message = _perform(job)
                status = "success"
            except Exception as exc:
                message = f"{type(exc).__name__}: {str(exc)[:300]}"
                status = "failed"
            finished = database.now()
            with database.connect() as db:
                db.execute("INSERT INTO automation_runs(job_id,status,message,started_at,finished_at) VALUES(?,?,?,?,?)",
                           (job["id"], status, message, started, finished))
                if job["interval_seconds"] == 0:
                    next_status = "paused"
                    next_run = job["next_run_at"]
                else:
                    next_status = "active"
                    next_run_dt = _parse_time(job["next_run_at"])
                    while next_run_dt <= current:
                        next_run_dt += timedelta(seconds=job["interval_seconds"])
                    next_run = next_run_dt.isoformat(timespec="seconds")
                db.execute("UPDATE automation_jobs SET status=?,next_run_at=?,last_run_at=?,updated_at=? WHERE id=?",
                           (next_status, next_run, finished, finished, job["id"]))
            database.record_event("scheduler.job_" + status, f"{job['id']}: {message}")
            results.append({"job_id": job["id"], "status": status, "message": message})
        return results

def _loop():
    while not _stop.wait(15):
        try:
            run_due()
        except Exception as exc:
            database.record_event("scheduler.loop_error", f"{type(exc).__name__}: {str(exc)[:200]}")

def start():
    global _worker
    if _worker and _worker.is_alive():
        return False
    _stop.clear()
    _worker = threading.Thread(target=_loop, name="NexoraScheduler", daemon=True)
    _worker.start()
    return True

def stop():
    _stop.set()
    return True
