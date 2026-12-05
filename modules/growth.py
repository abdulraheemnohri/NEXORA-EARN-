"""Local-first sales growth workspace. Outbound actions always remain manual."""
import re
from core.database import connect, now

STAGES={"new","qualified","proposal","customer","lost"}
TICKET_STATUSES={"open","waiting","resolved","closed"}

def _text(v, field, limit, required=False):
    v=str(v or "").strip()
    if required and not v: raise ValueError(field+" is required.")
    if len(v)>limit: raise ValueError(field+" must be "+str(limit)+" characters or fewer.")
    return v

def _id(v, field):
    try: n=int(v)
    except (TypeError,ValueError): raise ValueError(field+" must be an integer.")
    if n<1: raise ValueError(field+" must be positive.")
    return n

def create_launch(name, product, audience="", offer="", launch_date=""):
    name=_text(name,"Launch name",160,True); product=_text(product,"Product",160,True)
    audience=_text(audience,"Audience",500); offer=_text(offer,"Offer",1000)
    launch_date=_text(launch_date,"Launch date",30)
    if launch_date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}",launch_date): raise ValueError("Launch date must use YYYY-MM-DD.")
    checklist=["Product scope and price verified","Landing page and screenshots reviewed","Support contact and FAQ prepared","Distribution channels checked","Launch copy approved by a person","Post-launch metrics review scheduled"]
    with connect() as db:
        cur=db.execute("INSERT INTO growth_launches(name,product,audience,offer,launch_date,checklist,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
            (name,product,audience,offer,launch_date,"\n".join(checklist),now(),now()))
        i=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("growth.launch_created",name,now()))
    return get_launch(i)

def get_launch(i):
    with connect() as db:
        r=db.execute("SELECT * FROM growth_launches WHERE id=?",(_id(i,"Launch ID"),)).fetchone()
        if not r:return None
        x=dict(r); x["checklist"]=x["checklist"].splitlines(); return x

def list_launches():
    with connect() as db: ids=[r[0] for r in db.execute("SELECT id FROM growth_launches ORDER BY id DESC")]
    return [get_launch(i) for i in ids]

def set_checklist_item(launch_id,index,done):
    i=_id(launch_id,"Launch ID")
    with connect() as db:
        r=db.execute("SELECT checklist FROM growth_launches WHERE id=?",(i,)).fetchone()
        if not r: raise FileNotFoundError("Launch not found.")
        items=r[0].splitlines()
        try: idx=int(index)
        except (TypeError,ValueError): raise ValueError("Checklist index must be numeric.")
        if idx<0 or idx>=len(items): raise ValueError("Checklist item does not exist.")
        label=items[idx].removeprefix("[x] ").removeprefix("[ ] ")
        items[idx]=("[x] " if bool(done) else "[ ] ")+label
        db.execute("UPDATE growth_launches SET checklist=?,updated_at=? WHERE id=?",("\n".join(items),now(),i))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("growth.checklist_updated",f"Launch #{i}: {idx}",now()))
    return get_launch(i)

def capture_lead(name,contact="",source="",interest="",consent=False):
    name=_text(name,"Lead name",120,True); contact=_text(contact,"Contact reference",180)
    source=_text(source,"Source",100); interest=_text(interest,"Interest",500)
    if not contact and not interest: raise ValueError("Provide a contact reference or an interest note.")
    consent=bool(consent)
    with connect() as db:
        cur=db.execute("INSERT INTO growth_leads(name,contact,source,interest,consent,stage,created_at,updated_at) VALUES(?,?,?,?,?,'new',?,?)",
            (name,contact,source,interest,int(consent),now(),now()))
        i=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("growth.lead_captured",f"Lead #{i}",now()))
    return get_lead(i)

def get_lead(i):
    with connect() as db:
        r=db.execute("SELECT * FROM growth_leads WHERE id=?",(_id(i,"Lead ID"),)).fetchone()
        return dict(r) if r else None

def list_leads():
    with connect() as db: return [dict(r) for r in db.execute("SELECT * FROM growth_leads ORDER BY id DESC")]

def set_lead_stage(lead_id,stage):
    stage=str(stage or "").strip().lower()
    if stage not in STAGES: raise ValueError("Unsupported funnel stage.")
    i=_id(lead_id,"Lead ID")
    with connect() as db:
        if not db.execute("SELECT id FROM growth_leads WHERE id=?",(i,)).fetchone(): raise FileNotFoundError("Growth lead not found.")
        db.execute("UPDATE growth_leads SET stage=?,updated_at=? WHERE id=?",(stage,now(),i))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("growth.lead_stage",f"Lead #{i}: {stage}",now()))
    return get_lead(i)

def funnel_report():
    with connect() as db:
        rows=db.execute("SELECT stage,COUNT(*) AS count FROM growth_leads GROUP BY stage").fetchall()
    counts={s:0 for s in sorted(STAGES)}
    counts.update({r["stage"]:r["count"] for r in rows})
    total=sum(counts.values())
    return {"stages":counts,"total":total,"conversion_percent":round(counts["customer"]*100/total,2) if total else 0}

def create_email_draft(subject,body,audience="",campaign_id=None):
    subject=_text(subject,"Subject",180,True); body=_text(body,"Email body",12000,True)
    audience=_text(audience,"Audience",300)
    if campaign_id not in (None,""):
        campaign_id=_id(campaign_id,"Launch ID")
        if not get_launch(campaign_id): raise FileNotFoundError("Launch not found.")
    else: campaign_id=None
    with connect() as db:
        cur=db.execute("INSERT INTO growth_email_drafts(subject,body,audience,launch_id,status,created_at) VALUES(?,?,?,?, 'draft',?)",
            (subject,body,audience,campaign_id,now()))
        i=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("growth.email_draft",subject,now()))
    return get_email_draft(i)

def get_email_draft(i):
    with connect() as db:
        r=db.execute("SELECT * FROM growth_email_drafts WHERE id=?",(_id(i,"Draft ID"),)).fetchone()
        return dict(r) if r else None

def list_email_drafts():
    with connect() as db: return [dict(r) for r in db.execute("SELECT * FROM growth_email_drafts ORDER BY id DESC")]

def create_ticket(subject,description,customer_ref="",priority="normal"):
    subject=_text(subject,"Subject",180,True); description=_text(description,"Description",5000,True)
    customer_ref=_text(customer_ref,"Customer reference",180)
    priority=str(priority or "normal").lower()
    if priority not in {"low","normal","high","urgent"}: raise ValueError("Unsupported priority.")
    with connect() as db:
        cur=db.execute("INSERT INTO growth_tickets(subject,description,customer_ref,priority,status,created_at,updated_at) VALUES(?,?,?,?,'open',?,?)",
            (subject,description,customer_ref,priority,now(),now()))
        i=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("growth.ticket_created",f"Ticket #{i}: {subject}",now()))
    return get_ticket(i)

def get_ticket(i):
    with connect() as db:
        r=db.execute("SELECT * FROM growth_tickets WHERE id=?",(_id(i,"Ticket ID"),)).fetchone()
        return dict(r) if r else None

def list_tickets():
    with connect() as db: return [dict(r) for r in db.execute("SELECT * FROM growth_tickets ORDER BY id DESC")]

def set_ticket_status(ticket_id,status):
    status=str(status or "").lower()
    if status not in TICKET_STATUSES: raise ValueError("Unsupported ticket status.")
    i=_id(ticket_id,"Ticket ID")
    with connect() as db:
        if not db.execute("SELECT id FROM growth_tickets WHERE id=?",(i,)).fetchone(): raise FileNotFoundError("Ticket not found.")
        db.execute("UPDATE growth_tickets SET status=?,updated_at=? WHERE id=?",(status,now(),i))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("growth.ticket_status",f"Ticket #{i}: {status}",now()))
    return get_ticket(i)

def add_channel(name,url,cost="free",notes=""):
    name=_text(name,"Channel name",120,True); url=_text(url,"URL",500,True)
    if not re.match(r"^https://",url,re.I): raise ValueError("Channel URL must use HTTPS.")
    cost=str(cost or "free").lower()
    if cost not in {"free","freemium","paid","unknown"}: raise ValueError("Cost must be free, freemium, paid or unknown.")
    notes=_text(notes,"Notes",1000)
    with connect() as db:
        cur=db.execute("INSERT INTO growth_channels(name,url,cost,notes,created_at) VALUES(?,?,?,?,?)",(name,url,cost,notes,now()))
        i=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("growth.channel_added",name,now()))
    with connect() as db:return dict(db.execute("SELECT * FROM growth_channels WHERE id=?",(i,)).fetchone())

def list_channels():
    with connect() as db:return [dict(r) for r in db.execute("SELECT * FROM growth_channels ORDER BY id DESC")]
