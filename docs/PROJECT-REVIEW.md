# NEXORA EARN — Project Review

Review scope: repository tree and architecture, HTTP routes, local persistence, built-in skill execution, backup/restore, scheduler, marketplace release/download flow, dashboard output handling, documentation and automated tests on `feat/local-first-foundation`.

This is a source-level review of the current branch. It is not a penetration test, production certification, or a hands-on test on every Windows configuration.

## Current implementation

- Python standard-library HTTP server bound to `127.0.0.1:8765`; SQLite persistence.
- Product workspaces and ZIP packaging; storefront listing drafts and CSV order import.
- Freelance lead/proposal/project pipeline.
- SEO/content/campaign drafts and performance records.
- Multi-currency finance ledger and donation campaign records.
- Local backups, SQLite integrity checks, restore with pre-restore backup.
- Allowlisted scheduler tasks that run while the application is open.
- Optional local Ollama draft generation.
- Research/opportunity scoring, competitor notes, customer feedback and profitability scenarios.
- Launch planning, lead funnel, email drafts, support tickets and channel directory.
- Static product website generation, local preview and ZIP export.
- Local versioned marketplace releases, manual purchase records, license hash verification/revocation and approved local downloads.
- Six built-in Skills Hub workflows; no arbitrary downloaded skill code is executed.

## Security review and hardening

### Addressed in this branch

- Reject unexpected HTTP Host headers; only the configured loopback hostnames and port are accepted.
- Reject browser POST requests with an unapproved or mismatched Origin.
- Add response security headers: content-type sniffing protection, frame denial, referrer policy, permissions policy and a restrictive Content Security Policy.
- Add regression tests for accepted/rejected Host and Origin values.
- Dashboard user-provided text is generally escaped before insertion into HTML; continue treating any new UI rendering as untrusted.

### Remaining security limitations

- No application login or per-user authorization. Anyone with access to the same Windows account/session and local port can operate the workbench.
- SQLite data and backup files are not encrypted by this feature. Use Windows device encryption/BitLocker and store a separate backup securely.
- The local HTTP server is not designed to be exposed to LAN or the public internet. Do not reverse-proxy or port-forward it.
- The CSP currently permits inline scripts because the dashboard is a single-file UI. Keep all user-controlled strings escaped and consider moving scripts to separate files with nonces/hashes in a future hardening pass.
- License keys are hashed at rest, but licensing is not DRM and can be bypassed by modifying a locally controlled application.
- Imported CSV and manually entered finance records are not bank-verified accounting records.

## Functional boundaries — not yet implemented

- No real payment gateway, automated payment confirmation, refunds, transfers, or payout execution.
- No automatic marketplace/social-platform publishing or sending emails.
- No hosted customer account portal, online customer library, cloud sync, or multi-user roles.
- No guarantee that products will sell or generate income.
- No dynamic third-party skill installation; the current skills are fixed allowlisted handlers.
- Scheduler is process-local and stops when the application exits; Windows startup is optional, not a Windows service.
- Website privacy/terms pages are placeholders and require review before public deployment.
- No release signing or cryptographic update channel yet.

## New Settings & Tools milestone

- Persistent validated settings are stored in SQLite: business name, default currency/category, theme, language/timezone preferences and safety toggles.
- Dashboard applies theme, business name and default category/currency. Language/timezone values are saved but full translation and date localization remain future work.
- The built-in tool registry exposes supported local tools and blocks mapped actions when disabled. External publishing/payment entries are deliberately unavailable.
- Skills Hub now contains ten allowlisted skills, including product validation, competitor snapshot, client onboarding and customer support reply drafts.

## Recommended next priorities

1. Run the complete Windows test suite after each milestone and add HTTP integration tests for request validation and key workflows.
2. Add a first-run local passphrase/Windows-user protection design before considering multi-user access; avoid custom password storage unless a vetted OS-backed approach is used.
3. Add encrypted backup export using a documented, vetted encryption tool or Windows-native protection; keep restore recoverable.
4. Add import/export and deletion controls for local customer/contact records before expanding customer-facing features.
5. Add signed release manifests and integrity verification before any remote distribution/update feature.
6. Improve dashboard accessibility, mobile layout checks and browser-based end-to-end tests.

## CI

The Skills Hub baseline commit `6b367fd70a85723832cb2b7d9a1284829d405a48` passed the Windows Python 3.11 workflow. The later Host/Origin hardening commits and regression tests require their own CI run; check the latest branch workflow before treating them as verified.
