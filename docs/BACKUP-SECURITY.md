# Backup, Restore & Security Center

NEXORA EARN stores business data in a local SQLite database. Backups are ordinary SQLite database files in `data/backups/`.

## Create and verify
Use the dashboard Backup & Security section or POST `/api/system/backups`. A backup is copied using SQLite's online backup API and checked with `PRAGMA integrity_check`.

## Restore
Restore only a backup shown in the local backup list. The application first creates and verifies a `pre-restore` safety backup, then restores the selected database. Never delete the safety snapshot until the restored data has been checked.

## Important limitations
- Backups are stored on the same computer and disk. They do not protect against disk failure, theft, ransomware or loss of the device. Periodically copy verified backups to a separately secured drive.
- Backups are not encrypted by this feature. Protect the Windows account and backup folder; use Windows device encryption where available.
- No scheduled background backup service is enabled yet. This milestone provides on-demand backup and restore.
- The security panel is a diagnostic checklist, not a penetration test or antivirus replacement.
- The local dashboard binds to 127.0.0.1. Do not port-forward it or expose it to a public network.
