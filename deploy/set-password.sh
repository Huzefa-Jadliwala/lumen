#!/usr/bin/env bash
# Set the login for the demo URL (https://lumen.zavex.in). Run it yourself:
#
#   ./deploy/set-password.sh
#
# The password is typed here, hashed on this laptop with Caddy (bcrypt) and only the hash goes to the VM
# (~/lumen/caddy.env, mode 600). The password itself is never written anywhere.
# Afterwards run ./deploy/deploy.sh (or, if the app already runs, it restarts Caddy below).
set -euo pipefail
source "$(dirname "$0")/common.sh"

DOMAIN="${LUMEN_DOMAIN:-lumen.zavex.in}"

read -rp "Username [lumen]: " LOGIN_USER
LOGIN_USER="${LOGIN_USER:-lumen}"
[[ "$LOGIN_USER" =~ ^[A-Za-z0-9._@-]+$ ]] || { echo "Use letters, digits, '.', '_', '@' or '-' only."; exit 1; }

read -rsp "Password (8+ characters): " PASSWORD; echo
read -rsp "Password again: " PASSWORD_AGAIN; echo
[[ "$PASSWORD" == "$PASSWORD_AGAIN" ]] || { echo "The passwords differ."; exit 1; }
(( ${#PASSWORD} >= 8 )) || { echo "Too short: use at least 8 characters."; exit 1; }

HASH="$(printf '%s\n' "$PASSWORD" | docker run --rm -i "$CADDY_IMAGE" caddy hash-password)"
unset PASSWORD PASSWORD_AGAIN
[[ "$HASH" == \$2* ]] || { echo "Hashing failed."; exit 1; }

step "writing the hash to $VM:~/$REMOTE_DIR/caddy.env"
# Single quotes: docker compose takes the value literally (a bcrypt hash contains '$').
printf "LUMEN_DOMAIN=%s\nLUMEN_USER=%s\nLUMEN_PASSWORD_HASH='%s'\n" "$DOMAIN" "$LOGIN_USER" "$HASH" |
  on_vm "mkdir -p ~/$REMOTE_DIR && umask 077 && cat > ~/$REMOTE_DIR/caddy.env"

# If Caddy already runs, restart it so the new login applies at once.
on_vm "cd ~/$REMOTE_DIR && test -f docker-compose.vm.yml && $VM_COMPOSE ps -q caddy 2>/dev/null | grep -q . && $VM_COMPOSE restart caddy >/dev/null || true"
echo "Done. Login for https://$DOMAIN: user '$LOGIN_USER' and the password you just typed."
