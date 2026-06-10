# Database Migrations

Run migrations from the `backend` directory:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
```

The migration environment reads `DATABASE_URL` from `.env` through the app settings.

