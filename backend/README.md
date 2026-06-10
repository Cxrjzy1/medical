# Medical QA Backend

FastAPI backend scaffold for a multi-agent medical Q&A system.

## Local run

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env
uvicorn app.main:app --reload
```

## Local infrastructure

Start MySQL and Redis for PyCharm/local FastAPI development:

```powershell
cd E:\medical\backend
docker compose up -d mysql redis
.\.venv\Scripts\alembic.exe upgrade head
uvicorn app.main:app --reload
```

Run the backend in Docker as well:

```powershell
cd E:\medical\backend
docker compose up -d --build
docker compose exec api alembic upgrade head
```

Default host ports:

```text
FastAPI: http://localhost:8000
MySQL:   localhost:3307
Redis:   localhost:6380
```

Health check:

```text
GET http://localhost:8000/health
GET http://localhost:8000/api/v1/health
```

## Dify

The backend calls Dify Agent/RAG through the server-side `DIFY_API_KEY`.

Read the Dify setup notes here:

```text
docs/dify-integration.md
```

## API Reference

Frontend integration notes are here:

```text
docs/api-reference.md
```
