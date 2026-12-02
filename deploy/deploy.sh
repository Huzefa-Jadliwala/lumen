#!/usr/bin/env bash
# Deploy Lumen to the demo VM on Google Cloud (docs/deployment.md, "Demo deployment").
#
#   ./deploy/deploy.sh
#
# 1. checks   backend tests + ruff, frontend lint (stops on the first failure)
# 2. build    both images here: the VM is small (e2-small, 2 GB), so it never builds
# 3. ship     docker save | gzip | ssh | docker load   (no image registry needed)
# 4. files    compose files, Caddyfile and samples/ to ~/lumen on the VM
#             (.env with the API key and caddy.env with the login are put there once, by hand)
# 5. start    app + Caddy (HTTPS, login) on the VM, then wait for /api/health
#
# Settings (environment variables):
#   LUMEN_VM, LUMEN_ZONE   which VM                  (default: lumen-vm, europe-west1-b)
#   PYTHON                 Python with the backend dev dependencies (default: backend/.venv/bin/python)
#   SKIP_CHECKS=1          skip step 1 (only when the checks just ran)
set -euo pipefail
source "$(dirname "$0")/common.sh"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-$ROOT/backend/.venv/bin/python}"
IMAGES=(lumen-api:latest lumen-web:latest)

if docker compose version >/dev/null 2>&1; then
  COMPOSE=(docker compose)
else
  COMPOSE=(/run/host/usr/libexec/docker/cli-plugins/docker-compose)   # Flatpak VS Code terminal
fi

cd "$ROOT"

if [[ "${SKIP_CHECKS:-0}" != "1" ]]; then
  step "1/5 checks"
  (cd backend && "$PYTHON" -m pytest -q && "$PYTHON" -m ruff check .)
  (cd frontend && npm run lint)
else
  step "1/5 checks skipped (SKIP_CHECKS=1)"
fi

step "2/5 build images"
"${COMPOSE[@]}" build

step "3/5 copy images to $VM (compressed)"
docker save "${IMAGES[@]}" | gzip -1 | on_vm "gunzip | docker load"

step "4/5 copy compose files, Caddyfile and samples/"
on_vm "mkdir -p ~/$REMOTE_DIR"
"$GCLOUD" compute scp --zone="$ZONE" --quiet --recurse \
  docker-compose.yml deploy/docker-compose.vm.yml deploy/Caddyfile samples "$VM:~/$REMOTE_DIR/"

missing="$(on_vm "cd ~/$REMOTE_DIR; for f in .env caddy.env; do test -f \$f || echo \$f; done")"
if [[ -n "$missing" ]]; then
  echo
  echo "Missing on the VM: $missing. Put it there once, then run this script again:"
  echo "  .env       (API key):  $GCLOUD compute scp .env $VM:~/$REMOTE_DIR/.env --zone=$ZONE"
  echo "  caddy.env  (login):    ./deploy/set-password.sh"
  exit 1
fi

step "5/5 start on $VM"
on_vm "cd ~/$REMOTE_DIR && $VM_COMPOSE up -d --no-build --remove-orphans && docker image prune -f >/dev/null"
on_vm "cd ~/$REMOTE_DIR && for i in \$(seq 1 30); do $VM_COMPOSE exec -T web wget -qO- http://api:8000/api/health >/dev/null 2>&1 && exit 0; sleep 2; done; echo 'not healthy after 60 s'; $VM_COMPOSE ps; exit 1"

DOMAIN="$(on_vm "grep -oP '^LUMEN_DOMAIN=\K.*' ~/$REMOTE_DIR/caddy.env")"
echo
echo "Deployed: https://$DOMAIN"
