"""Built-in local business skills with explicit, allowlisted handlers."""
import json
from core.database import connect, now

SKILLS=[
 {"id":"product-launch-plan","name":"Product Launch Planner","category":"product","description":"Build a practical pre-launch checklist and rollout sequence.","inputs":["product_name","audience","problem","offer","channel"]},
 {"id":"seo-metadata-draft","name":"SEO Metadata Draft","category":"marketing","description":"Draft a concise page title, meta description and keyword usage notes.","inputs":["page_name","audience","keywords","benefit"]},
 {"id":"freelance-proposal-outline","name":"Freelance Proposal Outline","category":"freelance","description":"Create a client proposal outline for human review.","inputs":["client","project","scope","deliverables","timeline","price","currency"]},
 {"id":"pricing-break-even","name":"Pricing & Break-even Calculator","category":"finance","description":"Calculate revenue, contribution and break-even from your own assumptions.","inputs":["price","unit_cost","fixed_cost","expected_units"]},
 {"id":"content-week-plan","name":"7-Day Content Planner","category":"marketing","description":"Create a one-week content plan without publishing or sending anything.","inputs":["topic","audience","offer","channel"]},
 {"id":"backup-health-review","name":"Backup Health Review","category":"security","description":"Review local backup availability and integrity indicators.","inputs":[]},
 {"id":"product-validation-checklist","name":"Product Validation Checklist","category":"product","description":"Create a customer discovery and validation checklist before building or investing.","inputs":["idea","target_customer","problem","current_alternative","assumption"]},
 {"id":"competitor-snapshot-brief","name":"Competitor Snapshot Brief","category":"research","description":"Structure a fair competitor comparison from user-provided evidence.","inputs":["product","competitor","competitor_offer","price","strengths","gaps","source"]},
 {"id":"client-onboarding-checklist","name":"Client Onboarding Checklist","category":"freelance","description":"Prepare project kickoff, access, scope and acceptance steps.","inputs":["client","project","scope","deliverables","deadline","communication_channel"]},
 {"id":"customer-support-reply","name":"Customer Support Reply Draft","category":"support","description":"Draft a calm, factual support response for human review.","inputs":["customer_name","issue","known_facts","next_step","timeframe","tone"]},
]

def initialize_skills():
 with connect() as db:
  for skill in SKILLS:
   db.execute("INSERT OR IGNORE INTO installed_skills(skill_id,name,enabled,installed_at) VALUES(?,?,1,?)",(skill["id"],skill["name"],now()))

def list_skills():
 with connect() as db:
  states={r["skill_id"]:bool(r["enabled"]) for r in db.execute("SELECT skill_id,enabled FROM installed_skills")}
  runs={r["skill_id"]:r["n"] for r in db.execute("SELECT skill_id,COUNT(*) n FROM skill_runs GROUP BY skill_id")}
 return [{**s,"enabled":states.get(s["id"],False),"run_count":runs.get(s["id"],0)} for s in SKILLS]

def set_skill_enabled(skill_id,enabled):
 if skill_id not in {s["id"] for s in SKILLS}: raise ValueError("Unknown built-in skill.")
 with connect() as db:
  db.execute("UPDATE installed_skills SET enabled=? WHERE skill_id=?",(1 if bool(enabled) else 0,skill_id))
  db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("skills.enabled" if enabled else "skills.disabled",skill_id,now()))
 return next(s for s in list_skills() if s["id"]==skill_id)

def _s(inputs,key,limit=1000,required=False):
 value=str(inputs.get(key,"") or "").strip()
 if required and not value: raise ValueError(key.replace("_"," ").title()+" is required.")
 if len(value)>limit: raise ValueError(key+" exceeds allowed length.")
 return value

def _number(inputs,key):
 try:n=float(inputs.get(key,0))
 except (TypeError,ValueError):raise ValueError(key+" must be numeric.")
 if n<0 or n>1e12:raise ValueError(key+" outside allowed range.")
 return n

def _launch(i):
 name=_s(i,"product_name",120,True);aud=_s(i,"audience",300,True);problem=_s(i,"problem",500,True);offer=_s(i,"offer",500,True);channel=_s(i,"channel",120,True)
 return {"title":"Launch plan: "+name,"draft":f"## Product\n{name}\n\n## Audience\n{aud}\n\n## Problem\n{problem}\n\n## Offer\n{offer}\n\n## Initial channel\n{channel}\n\n## Launch checklist\n- Validate the problem with real potential customers\n- Check competitor offers and pricing\n- Confirm product works and package is tested\n- Prepare honest product page and screenshots\n- Review privacy, license and refund terms\n- Set a measurable launch goal\n- Publish only after manual approval\n- Track feedback and improve"} 
def _seo(i):
 page=_s(i,"page_name",160,True);aud=_s(i,"audience",250,True);keywords=_s(i,"keywords",300);benefit=_s(i,"benefit",300,True)
 title=(page+" | "+benefit)[:60]
 description=(benefit+" for "+aud+". Learn more about "+page+".")[:155]
 return {"title":"SEO draft: "+page,"meta_title":title,"meta_description":description,"keywords":keywords,"review_notes":"Check accuracy, search intent and character lengths. Do not add unsupported claims or keyword stuffing."}
def _proposal(i):
 client=_s(i,"client",160,True);project=_s(i,"project",200,True);scope=_s(i,"scope",1500,True);deliverables=_s(i,"deliverables",1200,True);timeline=_s(i,"timeline",120,True);price=_s(i,"price",80,True);currency=_s(i,"currency",8,True).upper()
 return {"title":"Proposal outline: "+project,"draft":f"# Proposal for {client}\n\n## Project\n{project}\n\n## Scope\n{scope}\n\n## Deliverables\n{deliverables}\n\n## Timeline\n{timeline}\n\n## Proposed fee\n{price} {currency}\n\n## Acceptance\nConfirm scope, milestones, payment terms, revision limits and delivery criteria in writing before work begins."}
def _pricing(i):
 price=_number(i,"price");cost=_number(i,"unit_cost");fixed=_number(i,"fixed_cost");units=_number(i,"expected_units")
 margin=price-cost
 breakeven=(fixed/margin) if margin>0 else None
 return {"title":"Pricing scenario","price_per_unit":round(price,2),"unit_cost":round(cost,2),"contribution_per_unit":round(margin,2),"expected_units":units,"revenue":round(price*units,2),"contribution_total":round(margin*units,2),"fixed_cost":round(fixed,2),"estimated_profit":round(margin*units-fixed,2),"break_even_units":None if breakeven is None else int(__import__("math").ceil(breakeven)),"note":"Scenario only; excludes taxes, platform fees, refunds and costs you did not enter."}
def _calendar(i):
 topic=_s(i,"topic",300,True);aud=_s(i,"audience",250,True);offer=_s(i,"offer",300);channel=_s(i,"channel",100,True)
 angles=["Explain the problem","Share a practical tip","Show a product feature","Answer a common question","Compare approaches fairly","Share a customer lesson (with permission)","Make a clear, honest offer"]
 return {"title":"7-day content plan: "+topic,"audience":aud,"channel":channel,"days":[{"day":n+1,"angle":a,"brief":f"Create a {channel} draft about {topic} for {aud}. {offer}".strip()} for n,a in enumerate(angles)],"status":"drafts only; review before posting"}
def _backup(i):
 from modules.backup import list_backups
 items=list_backups()
 return {"title":"Local backup review","backup_count":len(items),"valid_count":sum(1 for x in items if x["valid"]),"backups":items,"recommendation":"Keep a recent verified copy on a separate secure drive. This review does not encrypt backups."}
def _validation(i):
 idea=_s(i,"idea",500,True);customer=_s(i,"target_customer",300,True);problem=_s(i,"problem",500,True);alternative=_s(i,"current_alternative",400,True);assumption=_s(i,"assumption",500,True)
 return {"title":"Validation checklist: "+idea,"customer":customer,"problem":problem,"current_alternative":alternative,"assumption_to_test":assumption,"steps":["Interview 5–10 people in the target segment without pitching first","Ask how often the problem occurs and what it currently costs","Observe the existing workaround","Test willingness to pay with a clear, non-binding offer","Record evidence, contradictory feedback and sample size","Set a pass/fail threshold before building"],"decision":"Do not treat compliments, survey clicks or this generated checklist as proof of demand."}
def _competitor(i):
 product=_s(i,"product",180,True);competitor=_s(i,"competitor",180,True);offer=_s(i,"competitor_offer",700,True);price=_s(i,"price",80);strengths=_s(i,"strengths",600);gaps=_s(i,"gaps",600);source=_s(i,"source",500)
 return {"title":"Competitor snapshot: "+competitor,"product":product,"competitor":competitor,"offer":offer,"price":price,"strengths":strengths,"possible_gaps":gaps,"source":source,"review_notes":"Verify price, feature claims and source date. Compare like-for-like and do not infer weaknesses without evidence."}
def _onboarding(i):
 client=_s(i,"client",180,True);project=_s(i,"project",180,True);scope=_s(i,"scope",900,True);deliverables=_s(i,"deliverables",800,True);deadline=_s(i,"deadline",120,True);channel=_s(i,"communication_channel",120,True)
 return {"title":"Client onboarding: "+project,"client":client,"scope":scope,"deliverables":deliverables,"deadline":deadline,"communication_channel":channel,"checklist":["Confirm signed scope, fee, payment milestones and revision limits","Confirm project owner and decision-maker","Collect only required project files and access; never request passwords or OTPs","Agree on communication channel and response expectations","Confirm milestone dates and acceptance criteria","Create project workspace and task list","Send kickoff summary for written approval"]}
def _support(i):
 name=_s(i,"customer_name",140);issue=_s(i,"issue",900,True);facts=_s(i,"known_facts",900,True);next_step=_s(i,"next_step",500,True);timeframe=_s(i,"timeframe",120,True);tone=_s(i,"tone",40) or "professional"
 return {"title":"Support reply draft","draft":f"Hello {name or 'there'},\n\nThank you for contacting us about: {issue}.\n\nWhat we know so far: {facts}.\n\nNext step: {next_step}. We expect to update you {timeframe}.\n\nThank you for your patience.\n\nTone requested: {tone}.","review_notes":"Confirm facts and timeframe before sending. Do not promise refunds, fixes or outcomes that have not been approved. Draft only; not sent."}
HANDLERS={"product-launch-plan":_launch,"seo-metadata-draft":_seo,"freelance-proposal-outline":_proposal,"pricing-break-even":_pricing,"content-week-plan":_calendar,"backup-health-review":_backup,"product-validation-checklist":_validation,"competitor-snapshot-brief":_competitor,"client-onboarding-checklist":_onboarding,"customer-support-reply":_support}

def run_skill(skill_id,inputs=None):
 inputs=inputs or {}
 if not isinstance(inputs,dict):raise ValueError("Skill inputs must be a JSON object.")
 if len(json.dumps(inputs,ensure_ascii=False))>12000:raise ValueError("Skill input is too large.")
 skill=next((s for s in SKILLS if s["id"]==skill_id),None)
 if not skill:raise ValueError("Unknown built-in skill.")
 with connect() as db:
  row=db.execute("SELECT enabled FROM installed_skills WHERE skill_id=?",(skill_id,)).fetchone()
 if not row or not row["enabled"]:raise ValueError("This skill is disabled.")
 result=HANDLERS[skill_id](inputs)
 with connect() as db:
  cur=db.execute("INSERT INTO skill_runs(skill_id,input_json,result_json,created_at) VALUES(?,?,?,?)",(skill_id,json.dumps(inputs,ensure_ascii=False),json.dumps(result,ensure_ascii=False),now()))
  run_id=cur.lastrowid
  db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("skills.run",skill_id+" run #"+str(run_id),now()))
 return {"run_id":run_id,"skill_id":skill_id,"result":result,"requires_review":True}

def list_skill_runs(limit=50):
 try:limit=max(1,min(200,int(limit)))
 except (TypeError,ValueError):limit=50
 with connect() as db:
  return [dict(r) for r in db.execute("SELECT id,skill_id,input_json,result_json,created_at FROM skill_runs ORDER BY id DESC LIMIT ?",(limit,))]
