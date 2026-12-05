# Sales & Growth Engine

Milestone 11 adds a local workspace for product launches, lead qualification, funnel measurement, email drafts, support tickets and a user-managed distribution directory.

## Included
- Launch records with a six-step readiness checklist.
- Minimal lead capture with optional consent flag and explicit funnel stages.
- Funnel counts and customer conversion percentage (based only on locally entered leads).
- Email campaign drafts stored locally; no SMTP, API integration or sending.
- Customer-support tickets with priority and status workflow.
- Distribution channel directory. Cost labels are user-entered and are not independently verified.

## Safety
The server remains bound to 127.0.0.1. Do not expose the lead capture API publicly. Store only contact references needed for follow-up; do not collect passwords, payment details, identity documents or sensitive personal data. Consent is a local record, not proof of legal compliance. Publishing, outreach and customer replies remain manual and require human review.

## Metrics limitations
Conversion percentage = locally recorded leads in the customer stage / all locally recorded growth leads. It is not a market-wide conversion rate. No tracking pixels, website scraping, email delivery, ad buying or payment processing are included.
