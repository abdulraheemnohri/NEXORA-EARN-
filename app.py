from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, unquote
import mimetypes, re
import json
from core.database import initialize, summary, recent_activity, record_product, record_event
from modules.product_factory import create_product, list_products, package_product
from modules.storefront import create_listing, list_listings, approve_listing, import_orders_csv
from modules.freelance import (create_lead, list_leads, update_lead_status, create_proposal, list_proposals, create_project, get_project, list_projects, update_project_task, update_project_status)
from modules.marketing import (add_keyword, list_keywords, create_content, list_content, update_content_status, create_campaign, list_campaigns, update_campaign_status, record_campaign_metrics)
from modules.finance import (create_transaction, list_transactions, create_donation_campaign, list_donation_campaigns, update_donation_campaign, report_by_currency, monthly_report, reconciliation_report, export_transactions_csv)
from modules.backup import create_backup, list_backups, restore_backup, security_report
from modules.scheduler import create_job, list_jobs, list_runs, set_job_status, run_due, start as start_scheduler, stop as stop_scheduler
from modules.local_ai import status as local_ai_status, generate as local_ai_generate
from modules.business_intel import (create_opportunity, list_opportunities, create_source, list_sources, create_competitor, list_competitors, create_feedback, list_feedback, profitability, export_report_csv)
from modules.web_builder import create_website, list_websites, package_website, SITES as WEBSITE_ROOT
from modules.skills import list_skills, list_skill_runs, set_skill_enabled, run_skill, initialize_skills
from modules.marketplace import (create_release, approve_release, list_releases, create_purchase, list_purchases, issue_license, verify_license, set_license_status, list_licenses, prepare_download, download_stats, add_market_channel, list_market_channels)
from modules.growth import (create_launch, list_launches, set_checklist_item, capture_lead, list_leads as list_growth_leads, set_lead_stage, funnel_report, create_email_draft, list_email_drafts, create_ticket, list_tickets, set_ticket_status, add_channel, list_channels)
from modules.settings import get_settings, update_settings, reset_settings, list_tools, set_tool_enabled, initialize_settings, require_tool_enabled

ROOT = Path(__file__).parent
HOST, PORT = "127.0.0.1", 8765
_ALLOWED_HOSTS = {"127.0.0.1:8765", "localhost:8765"}
_ALLOWED_ORIGINS = {"http://127.0.0.1:8765", "http://localhost:8765"}

def _valid_host_header(value):
    return str(value or "").strip().lower() in _ALLOWED_HOSTS

def _valid_origin_header(origin, host):
    # Non-browser clients may omit Origin; browsers send it for POST requests.
    if not origin:
        return True
    origin = str(origin).strip().rstrip("/")
    if origin not in _ALLOWED_ORIGINS:
        return False
    expected_host = str(host or "").strip().lower()
    return origin.rsplit("://", 1)[-1] == expected_host

class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _send_bytes(self, status, data, content_type, filename):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Disposition", 'attachment; filename="'+filename.replace('"','')+'"')
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status, payload):
        return self._send(status, json.dumps(payload), "application/json; charset=utf-8")

    def do_GET(self):
        if not _valid_host_header(self.headers.get("Host", "")):
            return self._send(400, "Invalid local Host header")
        path = urlparse(self.path).path
        if path == "/api/summary":
            return self._json(200, {"summary": summary(), "activity": recent_activity()})
        if path == "/api/settings":
            return self._json(200, {"settings": get_settings()})
        if path == "/api/tools":
            return self._json(200, {"tools": list_tools()})
        if path == "/api/websites":
            return self._json(200, {"websites": list_websites()})
        if path.startswith("/websites/"):
            parts = [unquote(x) for x in path.split("/") if x]
            if len(parts) not in (2, 3, 4) or not re.fullmatch(r"[a-z0-9-]{1,56}", parts[1]):
                return self._send(404, "Not found")
            relative = (parts[2] + "/" + parts[3]) if len(parts) == 4 else (parts[2] if len(parts) == 3 else "index.html")
            if relative not in ("index.html", "privacy.html", "terms.html", "404.html", "sitemap.xml", "robots.txt", "assets/style.css"):
                return self._send(404, "Not found")
            base = (WEBSITE_ROOT / parts[1]).resolve()
            file_path = (base / relative).resolve()
            if base.parent != WEBSITE_ROOT.resolve() or not file_path.is_relative_to(base) or not file_path.is_file():
                return self._send(404, "Not found")
            content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
            return self._send(200, file_path.read_text(encoding="utf-8"), content_type + "; charset=utf-8")
        if path == "/api/skills":
            return self._json(200, {"skills": list_skills()})
        if path == "/api/skills/runs":
            return self._json(200, {"runs": list_skill_runs()})
        if path == "/api/marketplace/releases":
            return self._json(200, {"releases": list_releases()})
        if path == "/api/marketplace/purchases":
            return self._json(200, {"purchases": list_purchases()})
        if path == "/api/marketplace/licenses":
            return self._json(200, {"licenses": list_licenses()})
        if path == "/api/marketplace/channels":
            return self._json(200, {"channels": list_market_channels()})
        if path == "/api/marketplace/downloads":
            return self._json(200, {"downloads": download_stats()})
        if path.startswith("/downloads/"):
            slug=unquote(path.rsplit("/",1)[-1])
            try:
                download=prepare_download(slug)
                return self._send_bytes(200,download["path"].read_bytes(),"application/zip",download["filename"])
            except (ValueError,FileNotFoundError) as exc:
                return self._json(404,{"error":str(exc)})
        if path == "/api/products":
            return self._json(200, {"products": list_products()})
        if path == "/api/storefront/listings":
            return self._json(200, {"listings": list_listings()})
        if path == "/api/freelance/leads":
            return self._json(200, {"leads": list_leads()})
        if path == "/api/freelance/proposals":
            return self._json(200, {"proposals": list_proposals()})
        if path == "/api/freelance/projects":
            return self._json(200, {"projects": list_projects()})
        if path == "/api/marketing/keywords":
            return self._json(200, {"keywords": list_keywords()})
        if path == "/api/marketing/content":
            return self._json(200, {"content": list_content()})
        if path == "/api/marketing/campaigns":
            return self._json(200, {"campaigns": list_campaigns()})
        if path == "/api/finance/transactions":
            return self._json(200, {"transactions": list_transactions()})
        if path == "/api/finance/reports":
            return self._json(200, {"by_currency": report_by_currency(), "monthly": monthly_report(), "reconciliation": reconciliation_report()})
        if path == "/api/finance/donations":
            return self._json(200, {"campaigns": list_donation_campaigns()})
        if path == "/api/finance/export.csv":
            return self._send(200, export_transactions_csv(), "text/csv; charset=utf-8")
        if path == "/api/system/backups":
            return self._json(200, {"backups": list_backups()})
        if path == "/api/system/security":
            return self._json(200, security_report())
        if path == "/api/intel/opportunities":
            return self._json(200, {"opportunities": list_opportunities()})
        if path == "/api/intel/sources":
            return self._json(200, {"sources": list_sources()})
        if path == "/api/intel/competitors":
            return self._json(200, {"competitors": list_competitors()})
        if path == "/api/intel/feedback":
            return self._json(200, {"feedback": list_feedback()})
        if path == "/api/intel/export.csv":
            return self._send(200, export_report_csv(), "text/csv; charset=utf-8")
        if path == "/api/growth/launches":
            return self._json(200, {"launches": list_launches()})
        if path == "/api/growth/leads":
            return self._json(200, {"leads": list_growth_leads(), "funnel": funnel_report()})
        if path == "/api/growth/emails":
            return self._json(200, {"drafts": list_email_drafts()})
        if path == "/api/growth/tickets":
            return self._json(200, {"tickets": list_tickets()})
        if path == "/api/growth/channels":
            return self._json(200, {"channels": list_channels()})
        if path == "/api/ai/status":
            return self._json(200, local_ai_status())
        if path == "/api/automation/jobs":
            return self._json(200, {"jobs": list_jobs()})
        if path == "/api/automation/runs":
            return self._json(200, {"runs": list_runs()})
        if path.startswith("/api/freelance/projects/"):
            try:
                project_id = int(path.rsplit("/", 1)[1])
            except ValueError:
                return self._json(400, {"error": "Invalid project ID."})
            project = get_project(project_id)
            return self._json(200, {"project": project}) if project else self._json(404, {"error": "Project not found."})
        if path in ("/", "/index.html"):
            return self._send(200, (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8"))
        return self._send(404, "Not found")

    def do_POST(self):
        host = self.headers.get("Host", "")
        if not _valid_host_header(host):
            return self._send(400, "Invalid local Host header")
        if not _valid_origin_header(self.headers.get("Origin", ""), host):
            return self._send(403, "Cross-origin request blocked")
        path = urlparse(self.path).path
        allowed = ("/api/products", "/api/products/package", "/api/storefront/listings", "/api/storefront/approve", "/api/storefront/import-orders", "/api/freelance/leads", "/api/freelance/leads/status", "/api/freelance/proposals", "/api/freelance/projects", "/api/freelance/projects/status", "/api/freelance/tasks/status", "/api/marketing/keywords", "/api/marketing/content", "/api/marketing/content/status", "/api/marketing/campaigns", "/api/marketing/campaigns/status", "/api/marketing/metrics", "/api/finance/transactions", "/api/finance/donations", "/api/finance/donations/status", "/api/system/backups", "/api/system/backups/restore", "/api/automation/jobs", "/api/automation/jobs/status", "/api/automation/run-due", "/api/ai/generate", "/api/intel/opportunities", "/api/intel/sources", "/api/intel/competitors", "/api/intel/feedback", "/api/intel/profitability", "/api/growth/launches", "/api/growth/launches/checklist", "/api/growth/leads", "/api/growth/leads/stage", "/api/growth/emails", "/api/growth/tickets", "/api/growth/tickets/status", "/api/growth/channels", "/api/websites", "/api/websites/package", "/api/marketplace/releases", "/api/marketplace/releases/approve", "/api/marketplace/purchases", "/api/marketplace/licenses", "/api/marketplace/licenses/verify", "/api/marketplace/licenses/status", "/api/marketplace/channels", "/api/skills/status", "/api/skills/run", "/api/settings", "/api/settings/reset", "/api/tools/status")
        if path not in allowed:
            return self._send(404, "Not found")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 2 or length > 1_100_000:
                return self._json(400, {"error": "Request body must be between 2 bytes and 1.1 MB."})
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(body, dict):
                return self._json(400, {"error": "JSON object required."})
            required_tools = {
                "/api/products": "product-workspace",
                "/api/products/package": "product-workspace",
                "/api/freelance/proposals": "proposal-draft",
                "/api/system/backups": "backup-create",
                "/api/finance/transactions": "finance-ledger",
                "/api/marketplace/releases": "marketplace-release",
                "/api/ai/generate": "local-ai-draft",
            }
            if path in required_tools:
                require_tool_enabled(required_tools[path])
            if path == "/api/skills/run":
                skill_tools = {
                    "pricing-break-even": "pricing-calculator",
                    "seo-metadata-draft": "seo-draft",
                    "freelance-proposal-outline": "proposal-draft",
                    "backup-health-review": "backup-create",
                }
                tool_id = skill_tools.get(body.get("skill_id",""))
                if tool_id:
                    require_tool_enabled(tool_id)
            if path == "/api/settings":
                return self._json(200, {"settings": update_settings(body.get("settings",{}))})
            if path == "/api/settings/reset":
                return self._json(200, {"settings": reset_settings()})
            if path == "/api/tools/status":
                return self._json(200, {"tool": set_tool_enabled(body.get("tool_id",""),body.get("enabled",False))})
            if path == "/api/skills/status":
                return self._json(200, {"skill": set_skill_enabled(body.get("skill_id",""), body.get("enabled",False))})
            if path == "/api/skills/run":
                return self._json(200, run_skill(body.get("skill_id",""), body.get("inputs",{})))
            if path == "/api/marketplace/releases":
                release=create_release(body.get("product_slug",""),body.get("version",""),body.get("notes",""),False)
                return self._json(201,{"release":release,"public_release":False})
            if path == "/api/marketplace/releases/approve":
                return self._json(200,{"release":approve_release(body.get("id",0)),"published":False})
            if path == "/api/marketplace/purchases":
                purchase=create_purchase(body.get("product_slug",""),body.get("buyer_ref",""),body.get("order_ref",""),body.get("amount",0),body.get("currency","PKR"),body.get("status","pending"))
                return self._json(201,{"purchase":purchase,"payment_processed":False})
            if path == "/api/marketplace/licenses":
                license_record=issue_license(body.get("product_slug",""),body.get("purchase_id"),body.get("expires_at",""))
                return self._json(201,{"license":license_record,"store_key_securely":True})
            if path == "/api/marketplace/licenses/verify":
                return self._json(200,verify_license(body.get("product_slug",""),body.get("license_key","")))
            if path == "/api/marketplace/licenses/status":
                return self._json(200,{"license":set_license_status(body.get("id",0),body.get("status",""))})
            if path == "/api/marketplace/channels":
                return self._json(201,{"channel":add_market_channel(body.get("name",""),body.get("url",""),body.get("cost","unknown"),body.get("notes",""))})
            if path == "/api/websites":
                website = create_website(body.get("name", ""), body.get("tagline", ""), body.get("description", ""), body.get("features", ""), body.get("call_to_action", "Get started"), body.get("cta_url", ""), body.get("contact", ""), body.get("keywords", ""), body.get("canonical_url", ""))
                return self._json(201, {"website": website, "published": False, "preview_url": "/websites/" + website["slug"] + "/"})
            if path == "/api/websites/package":
                return self._json(200, {"package": package_website(body.get("slug", "")), "published": False})
            if path == "/api/products":
                manifest = create_product(body.get("name", ""), body.get("category", "utility"), body.get("description", ""))
                record_product(manifest)
                return self._json(201, {"product": manifest})
            if path == "/api/storefront/listings":
                listing = create_listing(body.get("product_slug", ""), body.get("platform", "manual"),
                                          body.get("price", 0), body.get("currency", "USD"),
                                          body.get("title", ""), body.get("description", ""))
                return self._json(201, {"listing": listing})
            if path == "/api/storefront/approve":
                listing = approve_listing(int(body.get("id", 0)))
                return self._json(200, {"listing": listing, "external_publish": False})
            if path == "/api/storefront/import-orders":
                result = import_orders_csv(body.get("csv", ""), body.get("platform", "manual"))
                return self._json(200, result)
            if path == "/api/freelance/leads":
                lead = create_lead(body.get("name", ""), body.get("source", ""), body.get("service", ""), body.get("notes", ""), body.get("contact", ""))
                return self._json(201, {"lead": lead})
            if path == "/api/freelance/leads/status":
                lead = update_lead_status(int(body.get("id", 0)), body.get("status", ""))
                return self._json(200, {"lead": lead})
            if path == "/api/freelance/proposals":
                proposal = create_proposal(int(body.get("lead_id", 0)), body.get("title", ""), body.get("scope", ""), body.get("price", 0), body.get("currency", "PKR"), body.get("timeline", ""), body.get("terms", ""))
                return self._json(201, {"proposal": proposal, "sent": False})
            if path == "/api/freelance/projects":
                project = create_project(int(body.get("lead_id", 0)), body.get("name", ""), body.get("description", ""), body.get("currency", "PKR"))
                return self._json(201, {"project": project})
            if path == "/api/freelance/projects/status":
                project = update_project_status(int(body.get("id", 0)), body.get("status", ""))
                return self._json(200, {"project": project})
            if path == "/api/freelance/tasks/status":
                project = update_project_task(int(body.get("id", 0)), body.get("status", ""))
                return self._json(200, {"project": project})
            if path == "/api/marketing/keywords":
                item = add_keyword(body.get("keyword", ""), body.get("intent", "informational"), body.get("notes", ""), body.get("target_url", ""))
                return self._json(201, {"keyword": item})
            if path == "/api/marketing/content":
                item = create_content(body.get("title", ""), body.get("content_type", "social_post"), body.get("body", ""), body.get("keywords", ""), body.get("channel", "website"))
                return self._json(201, {"content": item, "published": False})
            if path == "/api/marketing/content/status":
                item = update_content_status(int(body.get("id", 0)), body.get("status", ""))
                return self._json(200, {"content": item, "external_publish": False})
            if path == "/api/marketing/campaigns":
                item = create_campaign(body.get("name", ""), body.get("channel", ""), body.get("objective", ""), body.get("start_date", ""), body.get("end_date", ""))
                return self._json(201, {"campaign": item})
            if path == "/api/marketing/campaigns/status":
                item = update_campaign_status(int(body.get("id", 0)), body.get("status", ""))
                return self._json(200, {"campaign": item})
            if path == "/api/marketing/metrics":
                item = record_campaign_metrics(int(body.get("campaign_id", 0)), body.get("impressions", 0), body.get("clicks", 0), body.get("conversions", 0), body.get("spend", 0), body.get("revenue", 0), body.get("notes", ""))
                return self._json(201, {"metrics": item})
            if path == "/api/growth/launches":
                return self._json(201, {"launch": create_launch(body.get("name", ""), body.get("product", ""), body.get("audience", ""), body.get("offer", ""), body.get("launch_date", "")), "external_publish": False})
            if path == "/api/growth/launches/checklist":
                return self._json(200, {"launch": set_checklist_item(body.get("launch_id", 0), body.get("index", -1), body.get("done", False))})
            if path == "/api/growth/leads":
                return self._json(201, {"lead": capture_lead(body.get("name", ""), body.get("contact", ""), body.get("source", ""), body.get("interest", ""), body.get("consent", False))})
            if path == "/api/growth/leads/stage":
                return self._json(200, {"lead": set_lead_stage(body.get("id", 0), body.get("stage", ""))})
            if path == "/api/growth/emails":
                return self._json(201, {"draft": create_email_draft(body.get("subject", ""), body.get("body", ""), body.get("audience", ""), body.get("launch_id")),"sent":False})
            if path == "/api/growth/tickets":
                return self._json(201, {"ticket": create_ticket(body.get("subject", ""), body.get("description", ""), body.get("customer_ref", ""), body.get("priority", "normal"))})
            if path == "/api/growth/tickets/status":
                return self._json(200, {"ticket": set_ticket_status(body.get("id", 0), body.get("status", ""))})
            if path == "/api/growth/channels":
                return self._json(201, {"channel": add_channel(body.get("name", ""), body.get("url", ""), body.get("cost", "unknown"), body.get("notes", ""))})
            if path == "/api/intel/opportunities":
                item = create_opportunity(body.get("name", ""), body.get("customer", ""), body.get("problem", ""), body.get("solution", ""), body.get("currency", "PKR"), body.get("target_price", 0), body.get("demand", 3), body.get("pain", 3), body.get("differentiation", 3), body.get("feasibility", 3), body.get("monetization", 3), body.get("notes", ""))
                return self._json(201, {"opportunity": item})
            if path == "/api/intel/sources":
                item = create_source(body.get("opportunity_id", 0), body.get("title", ""), body.get("source_type", "other"), body.get("observation", ""), body.get("url", ""), body.get("confidence", 3))
                return self._json(201, {"source": item})
            if path == "/api/intel/competitors":
                item = create_competitor(body.get("opportunity_id", 0), body.get("name", ""), body.get("offer", ""), body.get("price", 0), body.get("currency", "PKR"), body.get("strengths", ""), body.get("gaps", ""), body.get("source_url", ""))
                return self._json(201, {"competitor": item})
            if path == "/api/intel/feedback":
                item = create_feedback(body.get("opportunity_id", 0), body.get("rating", 0), body.get("feedback", ""), body.get("segment", ""))
                return self._json(201, {"feedback": item})
            if path == "/api/intel/profitability":
                return self._json(200, {"scenario": profitability(body.get("name", ""), body.get("price", 0), body.get("unit_cost", 0), body.get("fixed_cost", 0), body.get("expected_units", 0), body.get("currency", "PKR"))})
            if path == "/api/ai/generate":
                result = local_ai_generate(body.get("task", ""), body.get("model", ""), body.get("context", ""))
                return self._json(200, {"draft": result, "requires_review": True})
            if path == "/api/automation/jobs":
                job = create_job(body.get("name", ""), body.get("job_type", ""), body.get("interval_seconds", 86400), body.get("first_run_at", ""))
                return self._json(201, {"job": job})
            if path == "/api/automation/jobs/status":
                return self._json(200, {"job": set_job_status(int(body.get("id", 0)), body.get("status", ""))})
            if path == "/api/automation/run-due":
                return self._json(200, {"runs": run_due()})
            if path == "/api/system/backups":
                return self._json(201, {"backup": create_backup(body.get("label", "manual"))})
            if path == "/api/system/backups/restore":
                return self._json(200, {"restore": restore_backup(body.get("name", "")), "requires_review": True})
            if path == "/api/finance/transactions":
                item = create_transaction(body.get("kind", ""), body.get("amount", 0), body.get("currency", "PKR"), body.get("reference", ""), body.get("notes", ""), body.get("occurred_at", ""), body.get("campaign_id"))
                return self._json(201, {"transaction": item})
            if path == "/api/finance/donations":
                item = create_donation_campaign(body.get("name", ""), body.get("goal_amount", 0), body.get("currency", "PKR"), body.get("description", ""), body.get("provider", "manual"), body.get("url", ""))
                return self._json(201, {"campaign": item})
            if path == "/api/finance/donations/status":
                item = update_donation_campaign(int(body.get("id", 0)), body.get("status", ""))
                return self._json(200, {"campaign": item})
            relative = package_product(body.get("slug", ""))
            record_event("product.packaged", relative)
            return self._json(200, {"package": relative, "status": "draft"})
        except FileExistsError as exc:
            return self._json(409, {"error": str(exc)})
        except FileNotFoundError as exc:
            return self._json(404, {"error": str(exc)})
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            return self._json(400, {"error": str(exc)})
        except Exception:
            return self._json(500, {"error": "Unexpected local error. Check logs."})

    def log_message(self, fmt, *args):
        print("[HTTP]", fmt % args)

if __name__ == "__main__":
    initialize()
    initialize_settings()
    initialize_skills()
    start_scheduler()
    print(f"NEXORA EARN running locally: http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop. Local-only server; do not expose this port to the internet.")
    try:
        ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
    finally:
        stop_scheduler()
