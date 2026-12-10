# Expense Tracker

## Configuration

Set these environment variables before starting the application:

- `EXPENSE_TRACKER_USERNAME` and `EXPENSE_TRACKER_PASSWORD` configure login.
  Login is disabled until both are set.
- `FLASK_SECRET_KEY` configures the Flask session signing key.
- `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, and `DB_PORT` configure the
  optional MySQL connection in `db.py`.

For example, in PowerShell:

```powershell
$env:EXPENSE_TRACKER_USERNAME = "your-username"
$env:EXPENSE_TRACKER_PASSWORD = "your-strong-password"
$env:FLASK_SECRET_KEY = "your-random-secret"
python run_app.py
```

Keep actual credentials in environment variables or a local, untracked `.env`
file; do not commit them.
