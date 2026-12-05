# Storefront and sales workflow

NEXORA EARN currently prepares local listing drafts and imports order CSV files. It does not publish to Gumroad, GitHub Releases, or another marketplace yet.

## Listing workflow
1. Create a product in Digital Product Factory.
2. Create a listing draft for a platform identifier (for example `manual`, `gumroad`, or `github`).
3. Review title, description, price and currency.
4. Approve the draft inside the local dashboard.
5. Publish manually on the platform until a documented connector is implemented and tested.

Approval in this version is an internal review marker, not external publication.

## Order CSV import
Use a UTF-8 CSV with these headers:

```csv
order_id,amount,currency,status,occurred_at
ORDER-1001,9.99,USD,paid,2026-12-05T12:00:00Z
ORDER-1002,2.50,USD,pending,2026-12-05T12:10:00Z
```

Required: `order_id`, `amount`. Optional: `currency` (defaults to USD), `status` (defaults to paid), `occurred_at` (defaults to import time). Supported statuses: paid, completed, succeeded, refunded, pending, failed. Duplicate order IDs from the same platform are skipped. Paid/completed/succeeded rows add a sale; refunded rows add a refund.

## Safety and reconciliation
- Import only exports you are authorized to access.
- Reconcile totals against the provider dashboard and payout statements.
- Imported values are records, not verified bank deposits.
- Do not paste access tokens, passwords, OTPs, card numbers, or bank credentials.
- No automatic refunds, spending, transfers, or external publication.
