# Settings and Tool Registry

NEXORA EARN stores settings in its local SQLite database.

## Settings

The Settings panel accepts a JSON object with these validated keys:

- `business_name`: optional name, up to 120 characters.
- `default_currency`: PKR, USD, EUR, GBP or INR.
- `default_product_category`: one of the built-in product categories.
- `theme`: dark, light or system (the preference is stored; theme switching remains a UI follow-up).
- `language`: en, ur or ur-PK (language preference is stored; full translations remain a follow-up).
- `timezone`: a supported timezone preset.
- `confirm_external_actions`, `confirm_financial_actions`: boolean safety preferences.
- `local_ai_enabled`: allow local Ollama draft tools.

Unknown keys and invalid values are rejected. Reset restores defaults. Settings changes are written to the audit log. Theme, business name, default product category and default currency are applied in the dashboard. Language and timezone preferences are stored for future localization and date-format integration; full translations are not included yet.

## Built-in tool registry

The registry includes local workspace, pricing, SEO, proposal, backup, finance ledger, marketplace packaging and optional local AI tools. Tool enable/disable state persists in SQLite and is checked by mapped API actions and related built-in skills.

External publisher and payment processor entries are intentionally disabled and cannot be enabled because those integrations do not exist. The registry does not execute arbitrary shell commands, downloaded scripts, plug-ins or model-generated code.

## Local API

- `GET /api/settings`
- `POST /api/settings` with `{"settings":{...}}`
- `POST /api/settings/reset` with an empty JSON object
- `GET /api/tools`
- `POST /api/tools/status` with `{"tool_id":"...","enabled":true}`

Keep the local server bound to loopback. Do not expose it to a LAN or internet-facing reverse proxy.
