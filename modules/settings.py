"""Persistent, validated application settings and safe built-in tool registry."""
import json
from core.database import connect, now

SETTING_SPECS = {
    "business_name": {"label":"Business name","type":"text","default":"","max_length":120},
    "default_currency": {"label":"Default currency","type":"choice","default":"PKR","choices":["PKR","USD","EUR","GBP","INR"]},
    "default_product_category": {"label":"Default product category","type":"choice","default":"utility","choices":["utility","template","script","developer_tool","android_app","desktop_app","website","automation"]},
    "theme": {"label":"Dashboard theme","type":"choice","default":"dark","choices":["dark","light","system"]},
    "language": {"label":"Interface language","type":"choice","default":"en","choices":["en","ur","ur-PK"]},
    "timezone": {"label":"Business timezone","type":"choice","default":"Asia/Karachi","choices":["Asia/Karachi","UTC","Asia/Dubai","Europe/London","America/New_York"]},
    "confirm_external_actions": {"label":"Require confirmation for external actions","type":"boolean","default":True},
    "confirm_financial_actions": {"label":"Require confirmation for financial actions","type":"boolean","default":True},
    "local_ai_enabled": {"label":"Allow optional local AI drafts","type":"boolean","default":False},
}
TOOLS = [
 {"id":"product-workspace","name":"Product Workspace Creator","description":"Create a local product workspace and package draft.","risk":"local-write","default_enabled":True},
 {"id":"pricing-calculator","name":"Pricing & Break-even Calculator","description":"Calculate scenarios from manually entered assumptions.","risk":"read-compute","default_enabled":True},
 {"id":"seo-draft","name":"SEO Draft Generator","description":"Create metadata drafts for review; does not publish.","risk":"draft-only","default_enabled":True},
 {"id":"proposal-draft","name":"Freelance Proposal Draft","description":"Create proposal drafts; does not send messages.","risk":"draft-only","default_enabled":True},
 {"id":"backup-create","name":"Local Backup","description":"Create a local backup and verify SQLite integrity.","risk":"local-write","default_enabled":True},
 {"id":"finance-ledger","name":"Finance Ledger Entry","description":"Record manually verified finance entries; no transfers.","risk":"financial-record","default_enabled":True},
 {"id":"marketplace-release","name":"Marketplace Release Packager","description":"Prepare local release ZIPs; no external publishing.","risk":"local-write","default_enabled":True},
 {"id":"local-ai-draft","name":"Local AI Draft Engine","description":"Use configured local Ollama only; never calls a cloud model.","risk":"local-ai","default_enabled":False},
 {"id":"external-publisher","name":"External Publisher","description":"External publishing integration is not implemented.","risk":"not-implemented","default_enabled":False},
 {"id":"payment-processor","name":"Payment Processor","description":"Payment processing and transfers are not implemented.","risk":"not-implemented","default_enabled":False},
]

def initialize_settings():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS app_settings(
            key TEXT PRIMARY KEY, value_json TEXT NOT NULL, updated_at TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS tool_registry(
            tool_id TEXT PRIMARY KEY, enabled INTEGER NOT NULL, updated_at TEXT NOT NULL)""")
        for key, spec in SETTING_SPECS.items():
            db.execute("INSERT OR IGNORE INTO app_settings(key,value_json,updated_at) VALUES(?,?,?)",
                       (key,json.dumps(spec["default"]),now()))
        for tool in TOOLS:
            db.execute("INSERT OR IGNORE INTO tool_registry(tool_id,enabled,updated_at) VALUES(?,?,?)",
                       (tool["id"],int(tool["default_enabled"]),now()))

def get_settings():
    with connect() as db:
        rows={r["key"]:json.loads(r["value_json"]) for r in db.execute("SELECT key,value_json FROM app_settings")}
    return {key:rows.get(key,spec["default"]) for key,spec in SETTING_SPECS.items()}

def _validate(key,value):
    if key not in SETTING_SPECS: raise ValueError("Unknown setting.")
    spec=SETTING_SPECS[key]
    if spec["type"]=="boolean":
        if not isinstance(value,bool): raise ValueError(key+" must be true or false.")
        return value
    if not isinstance(value,str): raise ValueError(key+" must be text.")
    value=value.strip()
    if spec["type"]=="choice":
        if value not in spec["choices"]: raise ValueError("Unsupported value for "+key+".")
        return value
    if len(value)>spec["max_length"]: raise ValueError(key+" is too long.")
    if key=="business_name" and any(ord(ch)<32 for ch in value): raise ValueError("Business name contains control characters.")
    return value

def update_settings(values):
    if not isinstance(values,dict) or not values: raise ValueError("Provide at least one setting.")
    validated={key:_validate(key,value) for key,value in values.items()}
    with connect() as db:
        for key,value in validated.items():
            db.execute("INSERT INTO app_settings(key,value_json,updated_at) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json,updated_at=excluded.updated_at",
                       (key,json.dumps(value,ensure_ascii=False),now()))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("settings.updated",",".join(sorted(validated)),now()))
    return get_settings()

def reset_settings():
    with connect() as db:
        for key,spec in SETTING_SPECS.items():
            db.execute("INSERT INTO app_settings(key,value_json,updated_at) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json,updated_at=excluded.updated_at",
                       (key,json.dumps(spec["default"]),now()))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("settings.reset","Defaults restored",now()))
    return get_settings()

def list_tools():
    with connect() as db:
        states={r["tool_id"]:bool(r["enabled"]) for r in db.execute("SELECT tool_id,enabled FROM tool_registry")}
    return [{**tool,"enabled":states.get(tool["id"],False)} for tool in TOOLS]

def set_tool_enabled(tool_id,enabled):
    if tool_id not in {t["id"] for t in TOOLS}: raise ValueError("Unknown tool.")
    if not isinstance(enabled,bool): raise ValueError("enabled must be true or false.")
    tool=next(t for t in TOOLS if t["id"]==tool_id)
    if tool["risk"]=="not-implemented" and enabled:
        raise ValueError("This tool is not implemented and cannot be enabled.")
    if tool["risk"]=="local-ai" and enabled and not get_settings()["local_ai_enabled"]:
        raise ValueError("Enable optional local AI in Settings first.")
    with connect() as db:
        db.execute("UPDATE tool_registry SET enabled=?,updated_at=? WHERE tool_id=?",(int(enabled),now(),tool_id))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("tool.enabled" if enabled else "tool.disabled",tool_id,now()))
    return next(t for t in list_tools() if t["id"]==tool_id)

def tool_is_enabled(tool_id):
    return any(t["id"]==tool_id and t["enabled"] for t in list_tools())

def require_tool_enabled(tool_id):
    if not tool_is_enabled(tool_id):
        raise ValueError("Tool is disabled in Settings: "+tool_id)
