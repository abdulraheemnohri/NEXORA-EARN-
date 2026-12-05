"""Local freelance CRM: lead pipeline, proposal drafts and delivery projects."""
import re
from core.database import connect, now

LEAD_STATUSES = {"new", "contacted", "qualified", "proposal", "won", "lost"}
PROJECT_STATUSES = {"planned", "active", "review", "delivered", "cancelled"}

def _clean(value, field, limit, required=False):
    value = str(value or "").strip()
    if required and not value:
        raise ValueError(f"{field} is required.")
    if len(value) > limit:
        raise ValueError(f"{field} must be {limit} characters or fewer.")
    return value

def create_lead(name, source="", service="", notes="", contact=""):
    name = _clean(name, "Client name", 120, True)
    source = _clean(source, "Source", 80)
    service = _clean(service, "Service", 160)
    notes = _clean(notes, "Notes", 3000)
    contact = _clean(contact, "Contact reference", 180)
    with connect() as db:
        cur = db.execute("""INSERT INTO leads(name,source,service,status,notes,contact,created_at,updated_at)
                            VALUES(?,?,?,?,?,?,?,?)""",
                         (name, source, service, "new", notes, contact, now(), now()))
        lead_id = cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("freelance.lead_created", f"Lead #{lead_id}: {name}", now()))
    return get_lead(lead_id)

def get_lead(lead_id):
    with connect() as db:
        row = db.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
        return dict(row) if row else None

def list_leads():
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT * FROM leads ORDER BY id DESC").fetchall()]

def update_lead_status(lead_id, status):
    status = str(status).strip().lower()
    if status not in LEAD_STATUSES:
        raise ValueError("Unsupported lead status.")
    with connect() as db:
        row = db.execute("SELECT id FROM leads WHERE id=?", (lead_id,)).fetchone()
        if not row:
            raise FileNotFoundError("Lead not found.")
        db.execute("UPDATE leads SET status=?,updated_at=? WHERE id=?", (status, now(), lead_id))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("freelance.lead_status", f"Lead #{lead_id}: {status}", now()))
    return get_lead(lead_id)

def create_proposal(lead_id, title="", scope="", price=0, currency="PKR", timeline="", terms=""):
    lead = get_lead(lead_id)
    if not lead:
        raise FileNotFoundError("Lead not found.")
    title = _clean(title or f"Proposal for {lead['service'] or lead['name']}", "Title", 160, True)
    scope = _clean(scope, "Scope", 5000, True)
    timeline = _clean(timeline, "Timeline", 180)
    terms = _clean(terms, "Terms", 2500)
    currency = str(currency).strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise ValueError("Currency must be a 3-letter code.")
    try:
        price = round(float(price), 2)
    except (TypeError, ValueError):
        raise ValueError("Price must be numeric.")
    if price < 0 or price > 100000000:
        raise ValueError("Price is outside the allowed range.")
    with connect() as db:
        cur = db.execute("""INSERT INTO freelance_proposals
            (lead_id,title,scope,price,currency,timeline,terms,status,created_at)
            VALUES(?,?,?,?,?,?,?,?,?)""",
            (lead_id,title,scope,price,currency,timeline,terms,"draft",now()))
        proposal_id = cur.lastrowid
        db.execute("UPDATE leads SET status='proposal',updated_at=? WHERE id=?", (now(), lead_id))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("freelance.proposal_created", f"Proposal #{proposal_id} for lead #{lead_id}; draft only", now()))
    return get_proposal(proposal_id)

def get_proposal(proposal_id):
    with connect() as db:
        row = db.execute("SELECT * FROM freelance_proposals WHERE id=?", (proposal_id,)).fetchone()
        return dict(row) if row else None

def list_proposals():
    with connect() as db:
        return [dict(r) for r in db.execute("""SELECT p.*,l.name AS client_name FROM freelance_proposals p
            JOIN leads l ON l.id=p.lead_id ORDER BY p.id DESC""").fetchall()]

def create_project(lead_id, name="", description="", currency="PKR"):
    lead = get_lead(lead_id)
    if not lead:
        raise FileNotFoundError("Lead not found.")
    name = _clean(name or lead["service"] or f"Project for {lead['name']}", "Project name", 160, True)
    description = _clean(description or lead["notes"], "Description", 3000)
    currency = str(currency).strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise ValueError("Currency must be a 3-letter code.")
    with connect() as db:
        cur = db.execute("""INSERT INTO freelance_projects(lead_id,name,description,status,currency,created_at,updated_at)
                            VALUES(?,?,?,?,?,?,?)""",
                         (lead_id,name,description,"planned",currency,now(),now()))
        project_id = cur.lastrowid
        checklist = [
            ("Confirm scope and acceptance criteria", "planning"),
            ("Agree milestones and delivery date", "planning"),
            ("Complete implementation", "production"),
            ("Run quality assurance", "quality"),
            ("Prepare documentation and handover", "delivery"),
            ("Obtain client acceptance", "delivery"),
        ]
        for title, category in checklist:
            db.execute("""INSERT INTO project_tasks(project_id,title,category,status,created_at)
                          VALUES(?,?,?,'todo',?)""", (project_id,title,category,now()))
        db.execute("UPDATE leads SET status='won',updated_at=? WHERE id=?", (now(),lead_id))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("freelance.project_created", f"Project #{project_id} from lead #{lead_id}", now()))
    return get_project(project_id)

def get_project(project_id):
    with connect() as db:
        project = db.execute("""SELECT p.*,l.name AS client_name FROM freelance_projects p
                                JOIN leads l ON l.id=p.lead_id WHERE p.id=?""",(project_id,)).fetchone()
        if not project:
            return None
        result = dict(project)
        result["tasks"] = [dict(r) for r in db.execute(
            "SELECT * FROM project_tasks WHERE project_id=? ORDER BY id",(project_id,)).fetchall()]
        return result

def list_projects():
    with connect() as db:
        rows = db.execute("""SELECT p.*,l.name AS client_name FROM freelance_projects p
                             JOIN leads l ON l.id=p.lead_id ORDER BY p.id DESC""").fetchall()
        return [dict(r) for r in rows]

def update_project_task(task_id, status):
    status = str(status).strip().lower()
    if status not in {"todo","doing","done","blocked"}:
        raise ValueError("Unsupported task status.")
    with connect() as db:
        row = db.execute("SELECT project_id FROM project_tasks WHERE id=?", (task_id,)).fetchone()
        if not row:
            raise FileNotFoundError("Project task not found.")
        db.execute("UPDATE project_tasks SET status=?,updated_at=? WHERE id=?", (status,now(),task_id))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("freelance.task_updated", f"Task #{task_id}: {status}", now()))
        project_id = row["project_id"]
    return get_project(project_id)

def update_project_status(project_id, status):
    status = str(status).strip().lower()
    if status not in PROJECT_STATUSES:
        raise ValueError("Unsupported project status.")
    with connect() as db:
        row = db.execute("SELECT id FROM freelance_projects WHERE id=?", (project_id,)).fetchone()
        if not row:
            raise FileNotFoundError("Project not found.")
        db.execute("UPDATE freelance_projects SET status=?,updated_at=? WHERE id=?", (status,now(),project_id))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("freelance.project_status", f"Project #{project_id}: {status}", now()))
    return get_project(project_id)
