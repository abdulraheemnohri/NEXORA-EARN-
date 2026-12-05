"""Local multi-currency ledger, donation campaigns and reconciliation reports."""
import csv
import io
import re
from datetime import datetime, timezone
from core.database import connect, now

KINDS={"sale","fee","refund","expense","payout","donation"}
CURRENCIES={"PKR","USD","EUR","GBP","AED","SAR","INR","CAD","AUD"}
DONATION_STATUSES={"draft","active","paused","completed","archived"}

def _clean(value,field,limit,required=False):
    value=str(value or "").strip()
    if required and not value: raise ValueError(f"{field} is required.")
    if len(value)>limit: raise ValueError(f"{field} must be {limit} characters or fewer.")
    return value

def _money(value,field="Amount"):
    try: number=round(float(value),2)
    except (TypeError,ValueError): raise ValueError(f"{field} must be numeric.")
    if number<0 or number>100000000000: raise ValueError(f"{field} is outside the allowed range.")
    return number

def _currency(value):
    value=str(value or "PKR").strip().upper()
    if value not in CURRENCIES:
        raise ValueError("Unsupported currency. Supported: "+", ".join(sorted(CURRENCIES)))
    return value

def _date(value):
    value=_clean(value,"Date",40)
    if not value: return now()
    try:
        parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
    except ValueError: raise ValueError("Date must be ISO 8601, for example 2026-12-05.")
    if parsed.tzinfo is None: parsed=parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")

def create_transaction(kind,amount,currency="PKR",reference="",notes="",occurred_at="",campaign_id=None):
    kind=str(kind or "").strip().lower()
    if kind not in KINDS: raise ValueError("Unsupported transaction type.")
    amount=_money(amount)
    currency=_currency(currency)
    reference=_clean(reference,"Reference",180)
    notes=_clean(notes,"Notes",2000)
    occurred_at=_date(occurred_at)
    if campaign_id in ("",None): campaign_id=None
    else:
        try: campaign_id=int(campaign_id)
        except (TypeError,ValueError): raise ValueError("Campaign ID must be numeric.")
    with connect() as db:
        if campaign_id is not None and not db.execute("SELECT id FROM donation_campaigns WHERE id=?",(campaign_id,)).fetchone():
            raise FileNotFoundError("Donation campaign not found.")
        cur=db.execute("""INSERT INTO transactions(kind,amount,currency,reference,notes,occurred_at,campaign_id)
                          VALUES(?,?,?,?,?,?,?)""",
                       (kind,amount,currency,reference,notes,occurred_at,campaign_id))
        item_id=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("finance.transaction_created",f"{kind} {amount:.2f} {currency}; ledger #{item_id}",now()))
    return get_transaction(item_id)

def get_transaction(item_id):
    with connect() as db:
        row=db.execute("SELECT * FROM transactions WHERE id=?",(item_id,)).fetchone()
        return dict(row) if row else None

def list_transactions(limit=250):
    try: limit=max(1,min(1000,int(limit)))
    except (TypeError,ValueError): limit=250
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT * FROM transactions ORDER BY occurred_at DESC,id DESC LIMIT ?",(limit,)).fetchall()]

def create_donation_campaign(name,goal_amount,currency="PKR",description="",provider="manual",url=""):
    name=_clean(name,"Campaign name",160,True)
    goal_amount=_money(goal_amount,"Goal amount")
    if goal_amount<=0: raise ValueError("Goal amount must be greater than zero.")
    currency=_currency(currency)
    description=_clean(description,"Description",2000)
    provider=_clean(provider,"Provider",80,True).lower()
    if not re.fullmatch(r"[a-z0-9_-]{2,40}",provider): raise ValueError("Provider must be a short identifier.")
    url=_clean(url,"Donation URL",500)
    if url and not re.match(r"^https://",url,re.I): raise ValueError("Donation URL must use HTTPS.")
    with connect() as db:
        cur=db.execute("""INSERT INTO donation_campaigns(name,goal_amount,currency,description,provider,url,status,created_at,updated_at)
                          VALUES(?,?,?,?,?,?,?,?,?)""",
                       (name,goal_amount,currency,description,provider,url,"draft",now(),now()))
        campaign_id=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("finance.donation_campaign_created",name,now()))
    return get_donation_campaign(campaign_id)

def get_donation_campaign(campaign_id):
    with connect() as db:
        row=db.execute("SELECT * FROM donation_campaigns WHERE id=?",(campaign_id,)).fetchone()
        if not row: return None
        item=dict(row)
        item["raised"]=round(float(db.execute(
            "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE kind='donation' AND campaign_id=? AND currency=?",
            (campaign_id,item["currency"])).fetchone()[0]),2)
        item["remaining"]=round(max(0,item["goal_amount"]-item["raised"]),2)
        return item

def list_donation_campaigns():
    with connect() as db:
        ids=[r["id"] for r in db.execute("SELECT id FROM donation_campaigns ORDER BY id DESC").fetchall()]
    return [get_donation_campaign(i) for i in ids]

def update_donation_campaign(campaign_id,status):
    status=str(status or "").strip().lower()
    if status not in DONATION_STATUSES: raise ValueError("Unsupported donation campaign status.")
    with connect() as db:
        if not db.execute("SELECT id FROM donation_campaigns WHERE id=?",(campaign_id,)).fetchone():
            raise FileNotFoundError("Donation campaign not found.")
        db.execute("UPDATE donation_campaigns SET status=?,updated_at=? WHERE id=?",(status,now(),campaign_id))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("finance.donation_campaign_status",f"Campaign #{campaign_id}: {status}",now()))
    return get_donation_campaign(campaign_id)

def report_by_currency():
    with connect() as db:
        currencies=[r["currency"] for r in db.execute("SELECT DISTINCT currency FROM transactions ORDER BY currency").fetchall()]
        reports=[]
        for currency in currencies:
            totals={}
            for kind in sorted(KINDS):
                value=db.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE kind=? AND currency=?",(kind,currency)).fetchone()[0]
                totals[kind]=round(float(value),2)
            totals["currency"]=currency
            totals["net_before_payout"]=round(totals["sale"]+totals["donation"]-totals["fee"]-totals["refund"]-totals["expense"],2)
            totals["cash_after_payout"]=round(totals["net_before_payout"]-totals["payout"],2)
            reports.append(totals)
        return reports

def monthly_report():
    with connect() as db:
        rows=db.execute("""SELECT substr(occurred_at,1,7) AS month,currency,kind,ROUND(SUM(amount),2) AS amount
                           FROM transactions GROUP BY substr(occurred_at,1,7),currency,kind
                           ORDER BY month DESC,currency,kind""").fetchall()
        return [dict(r) for r in rows]

def reconciliation_report():
    with connect() as db:
        orders=db.execute("""SELECT currency,status,COUNT(*) AS count,ROUND(SUM(amount),2) AS amount
                             FROM imported_orders GROUP BY currency,status ORDER BY currency,status""").fetchall()
        linked=db.execute("""SELECT currency,COUNT(*) AS count,ROUND(SUM(amount),2) AS amount
                             FROM transactions WHERE reference LIKE '%:%' AND kind IN ('sale','refund')
                             GROUP BY currency""").fetchall()
        return {"imported_orders":[dict(r) for r in orders],"ledger_imports":[dict(r) for r in linked],
                "note":"This is a review report, not a bank or payment-provider reconciliation. Verify source statements manually."}

def export_transactions_csv():
    output=io.StringIO(newline="")
    fields=["id","kind","amount","currency","reference","notes","occurred_at","campaign_id"]
    writer=csv.DictWriter(output,fieldnames=fields)
    writer.writeheader()
    for item in list_transactions(1000):
        writer.writerow({key:item.get(key,"") for key in fields})
    return output.getvalue()
