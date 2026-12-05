"""Evidence-aware local business research and product validation workspace."""
import csv
import io
from core.database import connect, now

CURRENCIES={"PKR","USD","EUR","GBP","AED","SAR","INR","CAD","AUD"}
SOURCE_TYPES={"customer_interview","competitor_site","marketplace","search_trend","community","internal","other"}

def _text(value,field,limit,required=False):
    value=str(value or "").strip()
    if required and not value: raise ValueError(f"{field} is required.")
    if len(value)>limit: raise ValueError(f"{field} must be {limit} characters or fewer.")
    return value

def _score(value,field):
    try: n=int(value)
    except (TypeError,ValueError): raise ValueError(f"{field} must be an integer from 1 to 5.")
    if n<1 or n>5: raise ValueError(f"{field} must be from 1 to 5.")
    return n

def _money(value,field,allow_zero=True):
    try: n=round(float(value),2)
    except (TypeError,ValueError): raise ValueError(f"{field} must be numeric.")
    if n<0 or n>100000000000 or (not allow_zero and n<=0): raise ValueError(f"{field} is outside the allowed range.")
    return n

def _currency(value):
    value=str(value or "PKR").strip().upper()
    if value not in CURRENCIES: raise ValueError("Unsupported currency.")
    return value

def create_opportunity(name,customer,problem,solution="",currency="PKR",target_price=0,demand=3,pain=3,differentiation=3,feasibility=3,monetization=3,notes=""):
    name=_text(name,"Opportunity name",140,True)
    customer=_text(customer,"Target customer",300,True)
    problem=_text(problem,"Customer problem",2000,True)
    solution=_text(solution,"Proposed solution",2000)
    notes=_text(notes,"Notes",3000)
    currency=_currency(currency)
    target_price=_money(target_price,"Target price")
    scores=[_score(v,k) for v,k in ((demand,"Demand"),(pain,"Pain"),(differentiation,"Differentiation"),(feasibility,"Feasibility"),(monetization,"Monetization"))]
    # Transparent weighted rubric; score is a hypothesis, not a market measurement.
    weighted=round((scores[0]*25+scores[1]*25+scores[2]*15+scores[3]*20+scores[4]*15)/5,1)
    with connect() as db:
        cur=db.execute("""INSERT INTO research_opportunities(name,customer,problem,solution,currency,target_price,demand,pain,differentiation,feasibility,monetization,score,notes,status,created_at,updated_at)
                          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                       (name,customer,problem,solution,currency,target_price,*scores,weighted,notes,"research",now(),now()))
        oid=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("intel.opportunity_created",name,now()))
    return get_opportunity(oid)

def get_opportunity(oid):
    with connect() as db:
        row=db.execute("SELECT * FROM research_opportunities WHERE id=?",(oid,)).fetchone()
        if not row: return None
        item=dict(row)
        item["source_count"]=db.execute("SELECT COUNT(*) FROM research_sources WHERE opportunity_id=?",(oid,)).fetchone()[0]
        item["feedback_count"]=db.execute("SELECT COUNT(*) FROM customer_feedback WHERE opportunity_id=?",(oid,)).fetchone()[0]
        item["average_rating"]=db.execute("SELECT ROUND(AVG(rating),2) FROM customer_feedback WHERE opportunity_id=?",(oid,)).fetchone()[0]
        return item

def list_opportunities():
    with connect() as db:
        ids=[r["id"] for r in db.execute("SELECT id FROM research_opportunities ORDER BY score DESC,id DESC").fetchall()]
    return [get_opportunity(i) for i in ids]

def create_source(opportunity_id,title,source_type,observation,url="",confidence=3):
    try: oid=int(opportunity_id)
    except (TypeError,ValueError): raise ValueError("Opportunity ID must be numeric.")
    title=_text(title,"Source title",180,True)
    source_type=str(source_type or "").strip().lower()
    if source_type not in SOURCE_TYPES: raise ValueError("Unsupported source type.")
    observation=_text(observation,"Observation",3000,True)
    url=_text(url,"Source URL",800)
    if url and not url.startswith(("https://","http://")): raise ValueError("Source URL must start with http:// or https://.")
    confidence=_score(confidence,"Confidence")
    with connect() as db:
        if not db.execute("SELECT id FROM research_opportunities WHERE id=?",(oid,)).fetchone(): raise FileNotFoundError("Opportunity not found.")
        cur=db.execute("""INSERT INTO research_sources(opportunity_id,title,source_type,observation,url,confidence,created_at)
                          VALUES(?,?,?,?,?,?,?)""",(oid,title,source_type,observation,url,confidence,now()))
        sid=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("intel.source_added",f"Opportunity #{oid}: {title}",now()))
    return get_source(sid)

def get_source(sid):
    with connect() as db:
        row=db.execute("SELECT * FROM research_sources WHERE id=?",(sid,)).fetchone()
        return dict(row) if row else None

def list_sources(opportunity_id=None):
    with connect() as db:
        if opportunity_id not in (None,""):
            try: oid=int(opportunity_id)
            except (TypeError,ValueError): raise ValueError("Opportunity ID must be numeric.")
            rows=db.execute("SELECT * FROM research_sources WHERE opportunity_id=? ORDER BY id DESC",(oid,)).fetchall()
        else: rows=db.execute("SELECT * FROM research_sources ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

def create_competitor(opportunity_id,name,offer="",price=0,currency="PKR",strengths="",gaps="",source_url=""):
    try: oid=int(opportunity_id)
    except (TypeError,ValueError): raise ValueError("Opportunity ID must be numeric.")
    name=_text(name,"Competitor name",160,True)
    offer=_text(offer,"Offer",1200)
    price=_money(price,"Price")
    currency=_currency(currency)
    strengths=_text(strengths,"Strengths",1200)
    gaps=_text(gaps,"Gaps",1200)
    source_url=_text(source_url,"Source URL",800)
    if source_url and not source_url.startswith(("https://","http://")): raise ValueError("Source URL must start with http:// or https://.")
    with connect() as db:
        if not db.execute("SELECT id FROM research_opportunities WHERE id=?",(oid,)).fetchone(): raise FileNotFoundError("Opportunity not found.")
        cur=db.execute("""INSERT INTO competitor_profiles(opportunity_id,name,offer,price,currency,strengths,gaps,source_url,created_at)
                          VALUES(?,?,?,?,?,?,?,?,?)""",(oid,name,offer,price,currency,strengths,gaps,source_url,now()))
        cid=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("intel.competitor_added",f"Opportunity #{oid}: {name}",now()))
    return get_competitor(cid)

def get_competitor(cid):
    with connect() as db:
        row=db.execute("SELECT * FROM competitor_profiles WHERE id=?",(cid,)).fetchone()
        return dict(row) if row else None

def list_competitors(opportunity_id=None):
    with connect() as db:
        if opportunity_id not in (None,""):
            rows=db.execute("SELECT * FROM competitor_profiles WHERE opportunity_id=? ORDER BY id DESC",(int(opportunity_id),)).fetchall()
        else: rows=db.execute("SELECT * FROM competitor_profiles ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

def create_feedback(opportunity_id,rating,feedback,segment=""):
    try: oid=int(opportunity_id)
    except (TypeError,ValueError): raise ValueError("Opportunity ID must be numeric.")
    rating=_score(rating,"Rating")
    feedback=_text(feedback,"Feedback",3000,True)
    segment=_text(segment,"Customer segment",180)
    with connect() as db:
        if not db.execute("SELECT id FROM research_opportunities WHERE id=?",(oid,)).fetchone(): raise FileNotFoundError("Opportunity not found.")
        cur=db.execute("INSERT INTO customer_feedback(opportunity_id,rating,feedback,segment,created_at) VALUES(?,?,?,?,?)",(oid,rating,feedback,segment,now()))
        fid=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("intel.feedback_added",f"Opportunity #{oid}: rating {rating}/5",now()))
    return get_feedback(fid)

def get_feedback(fid):
    with connect() as db:
        row=db.execute("SELECT * FROM customer_feedback WHERE id=?",(fid,)).fetchone()
        return dict(row) if row else None

def list_feedback(opportunity_id=None):
    with connect() as db:
        if opportunity_id not in (None,""):
            rows=db.execute("SELECT * FROM customer_feedback WHERE opportunity_id=? ORDER BY id DESC",(int(opportunity_id),)).fetchall()
        else: rows=db.execute("SELECT * FROM customer_feedback ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

def profitability(name,price,unit_cost,fixed_cost,expected_units,currency="PKR"):
    name=_text(name,"Product name",160,True)
    price=_money(price,"Selling price",False)
    unit_cost=_money(unit_cost,"Unit cost")
    fixed_cost=_money(fixed_cost,"Fixed costs")
    try: units=int(expected_units)
    except (TypeError,ValueError): raise ValueError("Expected units must be a non-negative integer.")
    if units<0 or units>100000000: raise ValueError("Expected units are outside the allowed range.")
    currency=_currency(currency)
    contribution=round(price-unit_cost,2)
    margin=round((contribution/price)*100,2)
    break_even=None if contribution<=0 else int((fixed_cost+contribution-0.000001)//contribution)+1
    # Use ceiling without importing extra packages.
    if contribution>0:
        break_even=int((fixed_cost+contribution-0.000001)//contribution)
    revenue=round(price*units,2)
    variable=round(unit_cost*units,2)
    profit=round(revenue-variable-fixed_cost,2)
    return {"name":name,"currency":currency,"price":price,"unit_cost":unit_cost,"fixed_cost":fixed_cost,
            "expected_units":units,"revenue":revenue,"variable_cost":variable,"contribution_per_unit":contribution,
            "gross_margin_percent":margin,"break_even_units":break_even,"estimated_profit":profit,
            "assumption_note":"Scenario estimate only; excludes taxes, payment fees, refunds and unlisted costs."}

def export_report_csv():
    output=io.StringIO(newline="")
    fields=["id","name","customer","problem","solution","currency","target_price","demand","pain","differentiation","feasibility","monetization","score","source_count","feedback_count","average_rating","status","notes"]
    writer=csv.DictWriter(output,fieldnames=fields)
    writer.writeheader()
    for item in list_opportunities(): writer.writerow({k:item.get(k,"") for k in fields})
    return output.getvalue()
