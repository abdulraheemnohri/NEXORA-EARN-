# Freelance CRM

The CRM is local-only and stores leads, proposal drafts, projects and delivery tasks in SQLite.

## Lead pipeline
Statuses: new → contacted → qualified → proposal → won/lost. Update the status as the relationship progresses. Store only contact references you are comfortable keeping locally; do not store passwords, OTPs or payment credentials.

## Proposal drafts
Create a proposal from a lead with a title, scope, price, currency, timeline and terms. It remains a draft. Review scope, pricing, delivery capacity and legal terms before exporting or sending it to a client. This version does not email or message clients.

## Project delivery
Create a project from a qualified lead. The CRM creates a six-step checklist: confirm scope, agree milestones, implement, QA, prepare handover and obtain acceptance. Mark each task todo/doing/done/blocked and update project status.

## Commercial controls
The CRM does not accept payments, issue refunds, sign contracts or make promises to clients. Record actual revenue separately in the financial ledger after reconciling it with the payment provider.
