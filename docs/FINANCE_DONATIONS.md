# Finance and Donations

## Ledger
Record sales, platform fees, refunds, operating expenses, payouts and donations. Every entry stores an amount, ISO currency code, reference, notes and occurrence timestamp. The supported currencies are PKR, USD, EUR, GBP, AED, SAR, INR, CAD and AUD.

**Do not add amounts in different currencies together.** Reports are grouped by currency and do not apply exchange rates. Net before payout is sales + donations - fees - refunds - expenses. Cash after payout subtracts recorded payouts from that amount. Payouts are not an expense and are not subtracted twice.

## Donation campaigns
Create a campaign with goal, currency, provider label and optional HTTPS donation URL. Provider names such as GitHub Sponsors, Ko-fi, Open Collective or manual are tracking labels only. This app does not connect to provider accounts, create payment links or process donations. Record received donations manually after verifying the provider statement.

## Reconciliation
Order-import summaries are a review aid only. Compare imported records against original marketplace exports, payment-provider statements and bank statements. Resolve refunds, fees, chargebacks, settlement timing and currency conversion manually. Never assume a local CSV is a verified bank balance.

## Export
Export the ledger as CSV for offline review or spreadsheet use. Protect exported financial records and backups.

## Security and controls
- No banking credentials, card numbers, private keys or OTPs are stored.
- No transfers, payouts, purchases or advertising spend are initiated.
- A ledger entry is a local record, not proof that money was received.
- Human approval and external provider verification remain mandatory.
