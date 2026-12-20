# Migration verification

Run from the repository root after installing backend dependencies:

```powershell
$env:PYTHONPATH = (Resolve-Path .\backend).Path
python -m alembic -c backend/alembic.ini upgrade head
python -m alembic -c backend/alembic.ini current
```

The initial migration creates missing application tables only. It does not drop, rename,
or rewrite existing conversation or knowledge tables. Verify upgrades on a disposable
PostgreSQL database before using a production database. Runtime verification is currently
IMPLEMENTED_UNVERIFIED until these commands are run against Docker Desktop PostgreSQL.
