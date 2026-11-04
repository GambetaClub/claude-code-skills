---
name: run-branch
description: Bring up a <repo> branch locally — handles the Docker compose mount swap when the engineer has multiple working copies, applies pending migrations, and verifies the stack is reachable. Use when the engineer says "run this branch", "start dev", "is this running locally?", "swap dev to this branch", "make this branch run", or asks why his local doesn't reflect his current branch.
---

# run-branch

End-to-end "make sure the dev stack is serving *this* working copy" flow for `<repo>`.

## Why this skill exists

The repo uses a shared Docker compose stack (project name `backend`, derived from the directory) plus a host-side Vite dev server. The engineer maintains **two working trees** of the same repo (`~/code/<repo>` and `~/code/<repo>`) on different branches. The Docker stack can only mount one tree at a time, so "is this running locally?" is rarely obvious — the container could be serving a different branch than the one the engineer is looking at.

This skill removes the guesswork.

## Stack shape

- **Build tool**: `just` (the repo is migrating away from `make`; both exist, prefer `just`).
- **Backend**: Docker compose, defined in `backend/docker-compose.yml`. Containers: `backend`, `db`, `redis`, `minio`, `mailpit`, `flower`, plus 3 Celery workers (`celery-worker`, 2× `celery-heavy-worker`, `celery-beat`).
- **Mount**: `<working-tree>/backend → /app` inside the `backend` container. Code changes hot-reload via Django's `StatReloader`.
- **Frontend**: native Vite on the host. `cd frontend && pnpm run dev` on port 5173. Proxies `/api/*` to `localhost:8000`.
- **Ports**: 8000 (Django), 5173 (Vite), 5432 (Postgres), 6379 (Redis), 9000/9001 (MinIO), 5555 (Flower), 8025/1025 (Mailpit).
- **Docker project name**: `backend` (from the directory name). **Both working copies use the same project name**, so they cannot run side-by-side — switching working trees requires `docker compose down` first.

## Key commands

| Goal | Command |
|------|---------|
| Start both backend + frontend | `just dev` (from repo root) |
| Same, rebuilding the backend image first | `just dev-build` |
| Apply Django migrations | `just migrate` (runs `docker compose exec backend uv run python manage.py migrate`) |
| Make new migration files | `just makemigrations` |
| Run any Django management command | `just manage <subcmd>` (e.g. `just manage createsuperuser`) |
| Bring stack down | `cd backend && docker compose down` |
| Tail logs | `just logs` |
| Run pytest | `just check-backend` |

The legacy `make dev` / `make migrate` targets still work — the root `Justfile` delegates to `backend/Makefile` for some recipes — but always prefer `just` because that's where new recipes land.

## Workflow

### 1. Identify the target working tree

The engineer is usually inside the tree they want to run. Confirm by:

```bash
pwd                          # working dir
git -C "$(pwd)" rev-parse --show-toplevel    # repo root
git branch --show-current    # branch name
```

If a path is ambiguous, ask which tree.

### 1b. Link the `.env` credentials (worktrees only)

`.env` is gitignored, so a fresh `git worktree add` has none — the frontend then
boots without `VITE_MAPBOX_TOKEN` and the map panel renders "Set VITE_MAPBOX_TOKEN
to enable map" instead of a basemap. Symlink both from the primary tree before
starting anything, so credential edits stay in one place:

```bash
primary=~/code/<repo>
for d in frontend backend; do
  [ -e "$target_repo_root/$d/.env" ] || ln -s "$primary/$d/.env" "$target_repo_root/$d/.env"
done
```

`-e` follows symlinks, so this is a no-op when the file (or link) already exists,
and it never clobbers a real `.env` a worktree deliberately diverged on. Skip
entirely when `$target_repo_root` *is* the primary tree.

Vite reads `.env` at boot — if the dev server is already running when the link is
created, restart it.

### 2. Diagnose what's currently running

```bash
# What's bound to the dev ports?
lsof -nP -i :8000 -i :5173 2>/dev/null | grep LISTEN

# What containers exist (any state)?
docker ps -a --filter "name=backend-" --format "table {{.Names}}\t{{.Status}}"

# Which tree is the backend container mounting?
docker inspect backend-backend-1 --format '{{range .Mounts}}{{if eq .Destination "/app"}}{{.Source}}{{end}}{{end}}' 2>/dev/null
```

Compare the mount source against the target tree's `backend/` path. If they match → stack is already serving the right tree, skip to step 4.

### 3. Swap the stack (only if needed)

If a different tree is mounted, or if the stack is partially up (some containers missing), tear it down cleanly:

```bash
# From WHATEVER tree the stack is currently rooted in — locate it:
mounted_tree="$(docker inspect backend-backend-1 --format '{{range .Mounts}}{{if eq .Destination "/app"}}{{.Source}}{{end}}{{end}}' 2>/dev/null)"
mounted_repo_root="${mounted_tree%/backend}"

# Bring down the old stack from there (so it finds docker-compose.yml correctly)
(cd "$mounted_repo_root/backend" && docker compose down)

# Kill any stale host-side Vite (it may belong to the old tree)
pkill -f "vite.*$mounted_repo_root" 2>/dev/null || true
```

If no stack is mounted (`docker inspect` errored), skip the down-step.

### 4. Start `just dev` for the target tree

`just dev` runs in the foreground and follows logs. To start it in the background so the skill can continue:

```bash
cd "$target_repo_root"
just dev > /tmp/run-branch-dev.log 2>&1 &
disown
```

Wait until both ports are listening (poll for ~60 s):

```bash
# Sanity loop — exit when Django + Vite both bound, or after 60 s.
for i in $(seq 1 30); do
  d=$(lsof -nP -i :8000 2>/dev/null | grep -q LISTEN && echo y)
  v=$(lsof -nP -i :5173 2>/dev/null | grep -q LISTEN && echo y)
  [[ "$d" == y && "$v" == y ]] && break
  sleep 2
done
```

If after 60 s either port is still empty, `tail -50 /tmp/run-branch-dev.log` and report the error to the engineer.

### 5. Apply pending migrations

Always run after a stack start — branches that introduce migrations will print *"You have N unapplied migration(s)"* to the Django log but won't refuse to serve. So check + apply:

```bash
just manage showmigrations --plan | grep -c "\[ \]"     # count unapplied
just migrate                                            # apply
```

### 6. Smoke-check

```bash
# /api/docs/ returns 200 once DRF is fully booted (good smoke check).
curl -sf http://localhost:8000/api/docs/ -o /dev/null && echo "BE ok" || echo "BE not reachable"
curl -sf http://localhost:5173/ -o /dev/null && echo "FE ok" || echo "FE not reachable"
```

Report URLs + branch + applied-migration count back to the engineer.

## Gotchas

- **`make dev` is deprecated** — still works (root Makefile delegates), but the team is on `just`. Don't suggest `make` recipes when the equivalent `just` recipe exists.
- **`docker compose` (no hyphen)** — modern v2 syntax, not `docker-compose`.
- **Rancher Desktop** — the engineer runs Docker via Rancher Desktop (lima). An SSH listener on a system port can be Rancher's tunnel, not a dev process. Don't kill PID-on-port without confirming with `ps -p <pid>`.
- **Vite proxy errors before backend is up** — `[vite] http proxy error: /api/v1/auth/jwt/create/ — socket hang up` is normal during the ~10–15 s gap between `just dev` starting and the Django container finishing boot. Ignore unless they persist after step 4's wait.
- **Migrations against the wrong DB** — `just migrate` only ever talks to the local Postgres container (port 5432). Production migrations are `just aws-migrate <target>` and require explicit AWS target name.
- **Mailpit + Flower** — these come up "for free" with `just dev`. If the engineer needs to inspect outbound email or Celery tasks: <http://localhost:8025> / <http://localhost:5555>.

- **Celery workers don't hot-reload** — only the Django dev server picks up Python edits via `StatReloader`. The `celery-worker` / `celery-heavy-worker` containers hold imported modules in memory until restarted. If the engineer just edited code in a Celery task (e.g. anything in `apps.ground_data.tasks` / `services.gef_import` async path) and his upload still produces the old behaviour, restart the workers:

  ```bash
  cd backend && docker compose restart celery-worker celery-heavy-worker
  ```

  Symptoms: Django returns 201 / "upload succeeded" but the file silently fails or shows the old error in the toast.

## When not to use this skill

- "Run *just* the backend" → `just dev-backend` directly, no swap needed unless mount mismatch.
- "Run tests" → `just check-backend` / `cd frontend && pnpm run test:run`. Different skill (`test-pr`) handles PR-driven full flows.
- Production debugging → that's `prod-health` skill territory; do not touch local containers for prod issues.
