Prerequisites

- Have a public Postgres database (Vercel functions cannot rely on local SQLite). Use a managed DB (Heroku Postgres, ElephantSQL, Render Postgres, AWS RDS).
- A Vercel account and the `vercel` CLI installed (`npm i -g vercel`).

Quick summary

1. Set required environment variables in Vercel: `DATABASE_URL`, `SECRET_KEY`, etc.
2. Deploy with `vercel` CLI from the project root.
3. Run initialization (create tables / seed admin) using a temporary runner (see notes).

Steps

1) Install Vercel CLI and login

```bash
npm i -g vercel
vercel login
```

2) Add your production dependencies (already in `requirements.txt`)

3) Configure environment variables (example)

```bash
# set in Vercel dashboard or via CLI
vercel env add DATABASE_URL production
vercel env add SECRET_KEY production
# repeat for other envs you need (e.g., EMAIL_* credentials)
```

You can also set values with `vercel env add VARIABLE_NAME` and follow prompts.

4) Deploy

```bash
# from project root
vercel --prod
```

Vercel will build the project using `vercel.json`. The entrypoint is `api/index.py` which imports your ASGI `app` from `app/main.py`.

Important notes & caveats

- Filesystem is ephemeral on Vercel; uploaded files (in `uploads/`) will not persist. Use object storage (S3-compatible) for uploads in production.
- Vercel serverless functions have execution time limits — long-running background jobs won't work there. For background workers or cron jobs, use a separate worker host (Render, DigitalOcean, AWS Fargate, etc.).
- Database connections: prefer a managed Postgres and set `DATABASE_URL`. Avoid SQLite on Vercel.
- Migrations: run Alembic migrations against your production DB before serving traffic. You can run a one-off migration from your local machine or a temporary container.

Running DB initialization / seeder

If your repo includes `init_db.py` or a seeder script that imports `app`, run it from a machine that can reach the `DATABASE_URL` (your dev machine or a small VM):

```bash
# locally (with DATABASE_URL set to the production DB)
source venv/bin/activate
pip install -r requirements.txt
python init_db.py
python scripts/seed_admin.py
```

If you'd like, I can prepare an `alembic` config and minimal `Dockerfile` for a container-based deploy (recommended for full control). If you want me to proceed with that, say: "Prepare Docker".
