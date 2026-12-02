# Shared settings for the deploy scripts (sourced, not run). See docs/deployment.md, "Demo deployment".

VM="${LUMEN_VM:-lumen-vm}"
ZONE="${LUMEN_ZONE:-europe-west1-b}"
REMOTE_DIR="lumen"   # on the VM, relative to the user's home
CADDY_IMAGE="caddy:2.8.4-alpine"
# Compose on the VM: the app plus the VM-only Caddy layer (run inside ~/$REMOTE_DIR).
VM_COMPOSE="docker compose -f docker-compose.yml -f docker-compose.vm.yml"

GCLOUD="$(command -v gcloud || echo "$HOME/google-cloud-sdk/bin/gcloud")"

step() { printf '\n==> %s\n' "$*"; }
on_vm() { "$GCLOUD" compute ssh "$VM" --zone="$ZONE" --quiet --command="$1"; }
