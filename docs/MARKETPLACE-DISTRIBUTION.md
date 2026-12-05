# Digital Product Marketplace & Distribution Engine

Milestone 13 adds local product release, download, purchase-record, license and marketplace-directory workflows.

## Features
- Versioned release ZIPs; each starts as draft and requires a separate approval action before download.
- Manual purchase records with unique order references and optional sale ledger entry when marked paid.
- License keys generated using a cryptographically secure random generator. Only SHA-256 hashes are stored; the plaintext key is shown once at issue time.
- License verification, expiry and revocation.
- Download tracking for approved release packages.
- User-managed marketplace directory with free/freemium/paid/unknown labels. Labels are not independently verified.

## Important limitations
No payment gateway, charge handling, automatic refund, account integration, external listing or public download portal exists. Purchase status is manually entered and is not proof of payment. This module does not expose customer downloads to the internet. It is an administrative local workflow. Store issued license keys securely; the app cannot recover a lost plaintext key. A license key is not DRM and cannot prevent copying of downloaded files.
