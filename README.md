# NEXORA EARN

Local-first online business workbench for Windows 10/11, with human approval for external and financial actions. See the setup, architecture, earning engines, security rules and development instructions below.

## Quick start
1. Install Python 3.11+ and enable Add Python to PATH.
2. Run install.bat.
3. Run start.bat and open http://127.0.0.1:8765.
4. Core application uses only the Python standard library and SQLite; no Docker or paid hosting.

## Current foundation
- Local-only dashboard and SQLite database.
- Product and freelance lead counters.
- Revenue ledger for sales, fees, refunds, expenses, payouts and donations; currency-separated reports and donation campaign tracking.
- Safe-mode policy: generated work remains draft; publishing and financial actions require approval.
- Windows launch scripts and CI tests.

## Implemented local modules
Digital product factory, storefront listing drafts, CSV order import with duplicate protection, freelance lead pipeline, proposal drafts, project delivery checklists, SEO keyword workspace, content drafts, campaign calendar and performance metrics, multi-currency finance ledger, donation campaign tracking, CSV exports, reconciliation reports, verified local backups, restore with pre-restore safety snapshot, security diagnostics, allowlisted automation scheduler, execution history, Windows sign-in startup scripts optional loopback-only Ollama AI draft generation, evidence-backed opportunity scoring, competitor snapshots, customer feedback records, profitability scenarios, CSV research export, launch readiness checklists, lead capture and funnel reporting, email campaign drafts, support tickets, a user-managed distribution directory, a static website builder with SEO metadata, sitemap, robots.txt, local preview and ZIP export, plus versioned product releases, manual purchase records, hashed license verification, approved downloads, and marketplace directory.

## Local Skills Hub
See [docs/SKILLS-HUB.md](docs/SKILLS-HUB.md). Includes ten built-in, allowlisted workflows with enable/disable controls and run history: launch plan, SEO metadata, freelance proposal, pricing/break-even, 7-day content plan, backup review, product validation, competitor snapshot, client onboarding and support reply draft. Skills do not execute arbitrary downloaded code or publish automatically.

## Settings and Tools

Validated persistent settings include business name, default currency/category, theme, language/timezone preferences and safety toggles. The built-in tool registry can enable/disable supported local tools; disabled mapped actions are blocked. External publisher and payment processor entries remain unavailable. See [docs/SETTINGS-TOOLS.md](docs/SETTINGS-TOOLS.md).

## Digital Product Marketplace
See [docs/MARKETPLACE-DISTRIBUTION.md](docs/MARKETPLACE-DISTRIBUTION.md). Purchase entries are manual records, not payment processing. License plaintext is displayed once; store it securely. Releases require approval before local download.

## Product Website Builder
See [docs/WEBSITE-BUILDER.md](docs/WEBSITE-BUILDER.md). Generates responsive static product pages and ZIP exports locally. Review legal-page placeholders and all claims before publishing.

## Sales & Growth Engine
See [docs/SALES-GROWTH.md](docs/SALES-GROWTH.md). Leads and customer support records remain local; email and launch content are drafts only. Channel cost labels are user-entered and must be checked before use.

## Safety and realistic expectations
No income is guaranteed. Third-party selling and payout services require the user's own account, identity verification, internet access and compliance with their terms. Never store banking passwords, card data or OTPs in this app. No autonomous spending, money transfers, spam or fake engagement.

## Backup and restore
See [docs/BACKUP-SECURITY.md](docs/BACKUP-SECURITY.md). Backups are on-device, unencrypted by this feature, and should be copied to a separate secure drive. Restore creates a pre-restore snapshot first.

## Project review
See [docs/PROJECT-REVIEW.md](docs/PROJECT-REVIEW.md) for current implementation boundaries, security findings and next priorities. See [docs/SETTINGS-TOOLS.md](docs/SETTINGS-TOOLS.md) for persistent settings and the safe tool registry. The application is a local workbench, not an autonomous income generator or hosted customer portal.

## Tests
Run: `py -m unittest discover -s tests -v`

All business data stays local by default. Online integrations will be opt-in and use documented platform APIs where available.
