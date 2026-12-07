# Deploying RepoMind

RepoMind is three long-lived processes plus two datastores:

| Component    | What it is                              | Where it deploys        |
| ------------ | --------------------------------------- | ----------------------- |
| **backend**  | FastAPI API (`uvicorn app.main:app`)    | Railway (Docker)        |
| **worker**   | ARQ ingestion worker (same image)       | Railway (Docker)        |
| **Postgres** | Postgres 16 + **pgvector**              | Railway plugin          |
| **Redis**    | Job queue for the worker                | Railway plugin          |
| **frontend** | Vite/React SPA                          | Vercel (static)         |

The backend and worker are built from the **same** `backend/Dockerfile`; they
differ only in start command. Everything runs with **zero external API keys**
(local embedding + extractive answers); add keys later to upgrade quality.

---

## 1. Backend + worker on Railway

### 1.1 Create the project and datastores

1. **New Project → Deploy from GitHub repo**, pick this repository.
2. Add **Postgres**: *New → Database → Add PostgreSQL*.
3. Enable pgvector once, from the Postgres service's *Data* / query console:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
4. Add **Redis**: *New → Database → Add Redis*.

### 1.2 Backend (web) service

On the service created from the repo:

- **Settings → Root Directory:** `backend`
- **Settings → Config-as-code path:** `railway.json`
  (build = Dockerfile, start = `alembic upgrade head && uvicorn …`, healthcheck = `/health`)
- **Variables:**
  ```
  DATABASE_URL=postgresql+asyncpg://${{Postgres.PGUSER}}:${{Postgres.PGPASSWORD}}@${{Postgres.RAILWAY_PRIVATE_DOMAIN}}:5432/${{Postgres.PGDATABASE}}
  REDIS_URL=${{Redis.REDIS_URL}}
  JWT_SECRET=<run: openssl rand -hex 32>
  APP_ENV=production
  DEBUG=false
  CORS_ORIGINS=https://<your-vercel-domain>
  ```
  > The app's async engine needs the `+asyncpg` driver, so set `DATABASE_URL`
  > explicitly as above rather than reusing Railway's plain `DATABASE_URL`.
  > Alembic derives its sync URL from the same value automatically.

- **Networking → Generate Domain** to get the public API URL.

Optional quality upgrades (all default to local/no-key):
```
EMBEDDING_PROVIDER=voyage        VOYAGE_API_KEY=…
LLM_PROVIDER=anthropic           ANTHROPIC_API_KEY=…    ANTHROPIC_MODEL=claude-opus-5-5
```

### 1.3 Worker service

Add a **second service from the same repo** (*New → GitHub Repo → same repo*):

- **Root Directory:** `backend`
- **Config-as-code path:** `railway.worker.json` (start = `arq app.worker.WorkerSettings`)
- **Variables:** same `DATABASE_URL` and `REDIS_URL` as the backend (copy them).
  The worker needs no `JWT_SECRET` or `CORS_ORIGINS`.

The worker shares the database and Redis with the backend; the backend enqueues
ingest jobs and the worker clones + indexes repositories.

---

## 2. Frontend on Vercel

1. **Add New → Project**, import the same repository.
2. **Root Directory:** `frontend` (Vercel auto-detects Vite; `vercel.json`
   supplies the SPA rewrite so client-side routes resolve).
3. **Environment Variable:**
   ```
   VITE_API_URL=https://<your-railway-backend-domain>
   ```
   (Vite inlines this at build time — redeploy after changing it.)
4. **Deploy**, then copy the Vercel domain.

---

## 3. Wire the two together

1. Set the backend's `CORS_ORIGINS` to the Vercel domain (step 1.2) and redeploy.
2. (Optional) seed a demo workspace against the deployed database:
   ```bash
   railway run --service <backend> python -m app.seed.seed_demo
   ```
   It prints demo credentials and an MCP token.

---

## 4. Smoke test

```bash
curl https://<railway-backend-domain>/health          # {"status":"ok", ...}
```

- Open the Vercel URL, register, connect a public GitHub repo, watch it index
  (the worker must be running), then ask a question and confirm citations render.
- Point an MCP client at the API with a repo token (see `README.md` → MCP).

---

## 5. Notes & gotchas

- **pgvector**: if `CREATE EXTENSION vector` is rejected, the Railway Postgres
  image predates pgvector — use the *pgvector* database template instead.
- **Migrations** run automatically on every backend boot (`alembic upgrade head`
  in `railway.json`); the worker does not run them.
- **Secrets** live only in Railway/Vercel env vars — never commit `.env`
  (it is git-ignored; `.env.example` documents every key).
- **Scaling**: the worker is the throughput bottleneck for ingestion; add
  replicas or raise `max_jobs` in `app/worker.py` before scaling the API.
