"""Local SEO and marketing workspace. No scraping or automatic publishing."""
import re
from core.database import connect, now

CONTENT_TYPES={"product_description","landing_page","social_post","email_draft","blog_outline"}
CONTENT_STATUSES={"idea","draft","approved","scheduled","published","archived"}
CAMPAIGN_STATUSES={"draft","planned","active","paused","completed"}

def _text(value, field, limit, required=False):
    value=str(value or "").strip()
    if required and not value:
        raise ValueError(f"{field} is required.")
    if len(value)>limit:
        raise ValueError(f"{field} must be {limit} characters or fewer.")
    return value

def add_keyword(keyword, intent="informational", notes="", target_url=""):
    keyword=_text(keyword,"Keyword",180,True)
    intent=str(intent).strip().lower()
    if intent not in {"informational","commercial","transactional","navigational"}:
        raise ValueError("Unsupported search intent.")
    notes=_text(notes,"Notes",1200)
    target_url=_text(target_url,"Target URL",500)
    with connect() as db:
        cur=db.execute("""INSERT INTO seo_keywords(keyword,intent,notes,target_url,status,created_at)
                          VALUES(?,?,?,?,?,?)""",(keyword,intent,notes,target_url,"research",now()))
        item_id=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("marketing.keyword_added",keyword,now()))
    return get_keyword(item_id)

def get_keyword(item_id):
    with connect() as db:
        row=db.execute("SELECT * FROM seo_keywords WHERE id=?",(item_id,)).fetchone()
        return dict(row) if row else None

def list_keywords():
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT * FROM seo_keywords ORDER BY id DESC").fetchall()]

def create_content(title, content_type, body="", keywords="", channel="website"):
    title=_text(title,"Title",180,True)
    content_type=str(content_type).strip().lower()
    if content_type not in CONTENT_TYPES:
        raise ValueError("Unsupported content type.")
    body=_text(body,"Content",20000)
    keywords=_text(keywords,"Keywords",1000)
    channel=_text(channel,"Channel",80,True)
    with connect() as db:
        cur=db.execute("""INSERT INTO marketing_content(title,content_type,body,keywords,channel,status,created_at,updated_at)
                          VALUES(?,?,?,?,?,?,?,?)""",
                       (title,content_type,body,keywords,channel,"draft",now(),now()))
        content_id=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("marketing.content_created",f"{content_type}: {title}",now()))
    return get_content(content_id)

def get_content(content_id):
    with connect() as db:
        row=db.execute("SELECT * FROM marketing_content WHERE id=?",(content_id,)).fetchone()
        return dict(row) if row else None

def list_content():
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT * FROM marketing_content ORDER BY id DESC").fetchall()]

def update_content_status(content_id,status):
    status=str(status).strip().lower()
    if status not in CONTENT_STATUSES:
        raise ValueError("Unsupported content status.")
    with connect() as db:
        row=db.execute("SELECT id FROM marketing_content WHERE id=?",(content_id,)).fetchone()
        if not row:
            raise FileNotFoundError("Content item not found.")
        db.execute("UPDATE marketing_content SET status=?,updated_at=? WHERE id=?",(status,now(),content_id))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("marketing.content_status",f"Content #{content_id}: {status}",now()))
    return get_content(content_id)

def create_campaign(name, channel, objective="", start_date="", end_date=""):
    name=_text(name,"Campaign name",160,True)
    channel=_text(channel,"Channel",80,True)
    objective=_text(objective,"Objective",1200)
    start_date=_text(start_date,"Start date",30)
    end_date=_text(end_date,"End date",30)
    if start_date and end_date and end_date<start_date:
        raise ValueError("End date cannot be before start date.")
    with connect() as db:
        cur=db.execute("""INSERT INTO marketing_campaigns(name,channel,objective,start_date,end_date,status,created_at,updated_at)
                          VALUES(?,?,?,?,?,?,?,?)""",
                       (name,channel,objective,start_date,end_date,"draft",now(),now()))
        campaign_id=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("marketing.campaign_created",name,now()))
    return get_campaign(campaign_id)

def get_campaign(campaign_id):
    with connect() as db:
        row=db.execute("SELECT * FROM marketing_campaigns WHERE id=?",(campaign_id,)).fetchone()
        if not row:
            return None
        item=dict(row)
        item["metrics"]=[dict(x) for x in db.execute(
            "SELECT * FROM campaign_metrics WHERE campaign_id=? ORDER BY recorded_at DESC",(campaign_id,)).fetchall()]
        return item

def list_campaigns():
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT * FROM marketing_campaigns ORDER BY id DESC").fetchall()]

def update_campaign_status(campaign_id,status):
    status=str(status).strip().lower()
    if status not in CAMPAIGN_STATUSES:
        raise ValueError("Unsupported campaign status.")
    with connect() as db:
        row=db.execute("SELECT id FROM marketing_campaigns WHERE id=?",(campaign_id,)).fetchone()
        if not row:
            raise FileNotFoundError("Campaign not found.")
        db.execute("UPDATE marketing_campaigns SET status=?,updated_at=? WHERE id=?",(status,now(),campaign_id))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("marketing.campaign_status",f"Campaign #{campaign_id}: {status}",now()))
    return get_campaign(campaign_id)

def record_campaign_metrics(campaign_id, impressions=0, clicks=0, conversions=0, spend=0, revenue=0, notes=""):
    with connect() as db:
        if not db.execute("SELECT id FROM marketing_campaigns WHERE id=?",(campaign_id,)).fetchone():
            raise FileNotFoundError("Campaign not found.")
        values=[]
        for field,value in (("impressions",impressions),("clicks",clicks),("conversions",conversions)):
            try: number=int(value)
            except (TypeError,ValueError): raise ValueError(f"{field} must be an integer.")
            if number<0 or number>100000000000: raise ValueError(f"{field} is out of range.")
            values.append(number)
        money=[]
        for field,value in (("spend",spend),("revenue",revenue)):
            try: number=round(float(value),2)
            except (TypeError,ValueError): raise ValueError(f"{field} must be numeric.")
            if number<0 or number>100000000: raise ValueError(f"{field} is out of range.")
            money.append(number)
        notes=_text(notes,"Notes",1000)
        cur=db.execute("""INSERT INTO campaign_metrics(campaign_id,impressions,clicks,conversions,spend,revenue,notes,recorded_at)
                          VALUES(?,?,?,?,?,?,?,?)""",
                       (campaign_id,*values,*money,notes,now()))
        metric_id=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("marketing.metrics_recorded",f"Campaign #{campaign_id}",now()))
        return dict(db.execute("SELECT * FROM campaign_metrics WHERE id=?",(metric_id,)).fetchone())
