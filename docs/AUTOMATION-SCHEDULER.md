# Local Automation Scheduler

The scheduler is embedded in the local application. It starts when `app.py` starts and stops when the application exits.

## Supported job types
- `backup`: creates and integrity-checks a local SQLite backup.
- `lead_followup_reminder`: records a reminder to review open freelance leads.
- `content_calendar_reminder`: records a reminder to review draft/approved/scheduled marketing content.
- `finance_summary`: prepares a currency-separated finance summary; it does not move money.

Jobs are allowlisted. There is no shell, command, arbitrary Python, browser automation or arbitrary URL execution feature.

## Create a job
Dashboard: Automation Scheduler. Intervals are seconds, minimum 60 and maximum 31,536,000 (365 days). The first run is scheduled one interval after creation unless an ISO-8601 first-run time is supplied through the API.

## Runtime behavior
- Jobs run only while NEXORA EARN is open.
- A background worker checks for due jobs every 15 seconds.
- Pausing prevents future runs; resuming retains the existing next-run time.
- Missed intervals are skipped forward; the scheduler does not replay every missed run.
- Each execution is recorded with success/failure and a bounded error message.
- A failed job is retried at its next scheduled interval.
- No external messages, publishing, purchases, transfers or account changes are performed.

## Windows startup
Run `enable-startup.bat` to register NEXORA EARN to launch at Windows sign-in. Run `disable-startup.bat` to remove that task. This uses Windows Task Scheduler and the current project folder. Review the task in Windows Task Scheduler if the project is moved.
