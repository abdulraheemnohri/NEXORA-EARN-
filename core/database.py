import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone

DATA = Path(__file__).resolve().parents[1] / "data"
DB = DATA / "nexora.db"

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS products (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL DEFAULT 'utility',
 status TEXT NOT NULL DEFAULT 'idea', description TEXT DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS leads (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, source TEXT DEFAULT '', service TEXT DEFAULT '',
 status TEXT NOT NULL DEFAULT 'new', notes TEXT DEFAULT '', created_at TEXT NOT NULL,
 contact TEXT DEFAULT '', updated_at TEXT
);
CREATE TABLE IF NOT EXISTS donation_campaigns (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, goal_amount REAL NOT NULL CHECK(goal_amount > 0),
 currency TEXT NOT NULL, description TEXT DEFAULT '', provider TEXT NOT NULL, url TEXT DEFAULT '',
 status TEXT NOT NULL DEFAULT 'draft', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS transactions (
 id INTEGER PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('sale','fee','refund','expense','payout','donation')),
 amount REAL NOT NULL CHECK(amount >= 0), currency TEXT NOT NULL DEFAULT 'PKR',
 reference TEXT DEFAULT '', notes TEXT DEFAULT '', occurred_at TEXT NOT NULL, campaign_id INTEGER
);
CREATE TABLE IF NOT EXISTS tasks (
 id INTEGER PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft',
 requires_approval INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log (
 id INTEGER PRIMARY KEY, event TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS storefront_listings (
 id INTEGER PRIMARY KEY, product_slug TEXT NOT NULL, platform TEXT NOT NULL,
 title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', price REAL NOT NULL CHECK(price >= 0),
 currency TEXT NOT NULL DEFAULT 'USD', status TEXT NOT NULL DEFAULT 'draft',
 created_at TEXT NOT NULL, approved_at TEXT
);
CREATE TABLE IF NOT EXISTS imported_orders (
 id INTEGER PRIMARY KEY, platform TEXT NOT NULL, external_id TEXT NOT NULL,
 amount REAL NOT NULL CHECK(amount >= 0), currency TEXT NOT NULL DEFAULT 'USD',
 status TEXT NOT NULL, occurred_at TEXT NOT NULL, imported_at TEXT NOT NULL,
 UNIQUE(platform, external_id)
);
CREATE TABLE IF NOT EXISTS freelance_proposals (
 id INTEGER PRIMARY KEY, lead_id INTEGER NOT NULL REFERENCES leads(id),
 title TEXT NOT NULL, scope TEXT NOT NULL, price REAL NOT NULL CHECK(price >= 0),
 currency TEXT NOT NULL, timeline TEXT DEFAULT '', terms TEXT DEFAULT '',
 status TEXT NOT NULL DEFAULT 'draft', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS freelance_projects (
 id INTEGER PRIMARY KEY, lead_id INTEGER NOT NULL REFERENCES leads(id),
 name TEXT NOT NULL, description TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'planned',
 currency TEXT NOT NULL DEFAULT 'PKR', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS project_tasks (
 id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES freelance_projects(id) ON DELETE CASCADE,
 title TEXT NOT NULL, category TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'todo',
 created_at TEXT NOT NULL, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS seo_keywords (
 id INTEGER PRIMARY KEY, keyword TEXT NOT NULL, intent TEXT NOT NULL, notes TEXT DEFAULT '', target_url TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'research', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS marketing_content (
 id INTEGER PRIMARY KEY, title TEXT NOT NULL, content_type TEXT NOT NULL, body TEXT DEFAULT '', keywords TEXT DEFAULT '', channel TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS marketing_campaigns (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, channel TEXT NOT NULL, objective TEXT DEFAULT '', start_date TEXT DEFAULT '', end_date TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'draft', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS automation_jobs (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, job_type TEXT NOT NULL,
 interval_seconds INTEGER NOT NULL, next_run_at TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'active', payload TEXT NOT NULL DEFAULT '{}',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL, last_run_at TEXT
);
CREATE TABLE IF NOT EXISTS automation_runs (
 id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL REFERENCES automation_jobs(id) ON DELETE CASCADE,
 status TEXT NOT NULL, message TEXT NOT NULL DEFAULT '', started_at TEXT NOT NULL,
 finished_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS campaign_metrics (
 id INTEGER PRIMARY KEY, campaign_id INTEGER NOT NULL REFERENCES marketing_campaigns(id) ON DELETE CASCADE,
 impressions INTEGER NOT NULL DEFAULT 0, clicks INTEGER NOT NULL DEFAULT 0, conversions INTEGER NOT NULL DEFAULT 0,
 spend REAL NOT NULL DEFAULT 0, revenue REAL NOT NULL DEFAULT 0, notes TEXT DEFAULT '', recorded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS research_opportunities (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, customer TEXT NOT NULL, problem TEXT NOT NULL,
 solution TEXT DEFAULT '', currency TEXT NOT NULL DEFAULT 'PKR', target_price REAL NOT NULL DEFAULT 0,
 demand INTEGER NOT NULL, pain INTEGER NOT NULL, differentiation INTEGER NOT NULL,
 feasibility INTEGER NOT NULL, monetization INTEGER NOT NULL, score REAL NOT NULL,
 notes TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'research',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS research_sources (
 id INTEGER PRIMARY KEY, opportunity_id INTEGER NOT NULL REFERENCES research_opportunities(id) ON DELETE CASCADE,
 title TEXT NOT NULL, source_type TEXT NOT NULL, observation TEXT NOT NULL, url TEXT DEFAULT '',
 confidence INTEGER NOT NULL DEFAULT 3, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS competitor_profiles (
 id INTEGER PRIMARY KEY, opportunity_id INTEGER NOT NULL REFERENCES research_opportunities(id) ON DELETE CASCADE,
 name TEXT NOT NULL, offer TEXT DEFAULT '', price REAL NOT NULL DEFAULT 0, currency TEXT NOT NULL DEFAULT 'PKR',
 strengths TEXT DEFAULT '', gaps TEXT DEFAULT '', source_url TEXT DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS customer_feedback (
 id INTEGER PRIMARY KEY, opportunity_id INTEGER NOT NULL REFERENCES research_opportunities(id) ON DELETE CASCADE,
 rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5), feedback TEXT NOT NULL,
 segment TEXT DEFAULT '', created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS growth_launches (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, product TEXT NOT NULL, audience TEXT DEFAULT '',
 offer TEXT DEFAULT '', launch_date TEXT DEFAULT '', checklist TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS growth_leads (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, contact TEXT DEFAULT '', source TEXT DEFAULT '',
 interest TEXT DEFAULT '', consent INTEGER NOT NULL DEFAULT 0, stage TEXT NOT NULL DEFAULT 'new',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS growth_email_drafts (
 id INTEGER PRIMARY KEY, subject TEXT NOT NULL, body TEXT NOT NULL, audience TEXT DEFAULT '',
 launch_id INTEGER REFERENCES growth_launches(id) ON DELETE SET NULL,
 status TEXT NOT NULL DEFAULT 'draft', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS growth_tickets (
 id INTEGER PRIMARY KEY, subject TEXT NOT NULL, description TEXT NOT NULL, customer_ref TEXT DEFAULT '',
 priority TEXT NOT NULL DEFAULT 'normal', status TEXT NOT NULL DEFAULT 'open',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS growth_channels (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, url TEXT NOT NULL, cost TEXT NOT NULL DEFAULT 'unknown',
 notes TEXT DEFAULT '', created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS product_releases (
 id INTEGER PRIMARY KEY, product_slug TEXT NOT NULL, version TEXT NOT NULL, notes TEXT DEFAULT '',
 package_path TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft', created_at TEXT NOT NULL, approved_at TEXT,
 UNIQUE(product_slug,version)
);
CREATE TABLE IF NOT EXISTS product_purchases (
 id INTEGER PRIMARY KEY, product_slug TEXT NOT NULL, buyer_ref TEXT NOT NULL, order_ref TEXT NOT NULL UNIQUE,
 amount REAL NOT NULL CHECK(amount >= 0), currency TEXT NOT NULL, status TEXT NOT NULL,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS product_licenses (
 id INTEGER PRIMARY KEY, product_slug TEXT NOT NULL, purchase_id INTEGER REFERENCES product_purchases(id) ON DELETE SET NULL,
 key_hash TEXT NOT NULL UNIQUE, status TEXT NOT NULL DEFAULT 'active', expires_at TEXT DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS product_downloads (
 id INTEGER PRIMARY KEY, product_slug TEXT NOT NULL, release_id INTEGER NOT NULL REFERENCES product_releases(id),
 downloaded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS marketplace_channels (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, url TEXT NOT NULL, cost TEXT NOT NULL DEFAULT 'unknown',
 notes TEXT DEFAULT '', created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS installed_skills (
 skill_id TEXT PRIMARY KEY, name TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, installed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS skill_runs (
 id INTEGER PRIMARY KEY, skill_id TEXT NOT NULL, input_json TEXT NOT NULL, result_json TEXT NOT NULL, created_at TEXT NOT NULL
);
"""

@contextmanager
def connect():
    DATA.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

def initialize():
    with connect() as db:
        db.executescript(SCHEMA)
        # Backward-compatible schema migration for databases created by earlier builds.
        lead_columns = {row["name"] for row in db.execute("PRAGMA table_info(leads)").fetchall()}
        if "contact" not in lead_columns:
            db.execute("ALTER TABLE leads ADD COLUMN contact TEXT DEFAULT ''")
        if "updated_at" not in lead_columns:
            db.execute("ALTER TABLE leads ADD COLUMN updated_at TEXT")
        transaction_columns = {row["name"] for row in db.execute("PRAGMA table_info(transactions)").fetchall()}
        if "campaign_id" not in transaction_columns:
            db.execute("ALTER TABLE transactions ADD COLUMN campaign_id INTEGER")
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("system.startup", "Local database initialized", now()))

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def summary():
    with connect() as db:
        def total(kind):
            row = db.execute("SELECT COALESCE(SUM(amount),0) AS n FROM transactions WHERE kind=? AND currency='PKR'", (kind,)).fetchone()
            return round(float(row["n"]), 2)
        return {
            "products": db.execute("SELECT COUNT(*) FROM products").fetchone()[0],
            "leads": db.execute("SELECT COUNT(*) FROM leads").fetchone()[0],
            "gross_sales": total("sale"),
            "donations": total("donation"),
            "fees": total("fee"),
            "refunds": total("refund"),
            "expenses": total("expense"),
            "payouts": total("payout"),
            "net_before_payout": round(total("sale")+total("donation")-total("fee")-total("refund")-total("expense"),2)
        }

def recent_activity(limit=12):
    with connect() as db:
        rows = db.execute("SELECT event,detail,created_at FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]


def record_product(manifest):
    with connect() as db:
        db.execute("INSERT INTO products(name,category,status,description,created_at) VALUES(?,?,?,?,?)",
                   (manifest["name"], manifest["category"], "draft", manifest.get("description",""), manifest["created_at"]))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("product.created", manifest["name"], now()))

def record_event(event, detail=""):
    with connect() as db:
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)", (event, detail, now()))