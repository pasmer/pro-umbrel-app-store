#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
  echo 'Run this script as the normal Umbrel user, not root.' >&2
  exit 1
fi

PUBKEY="${1:-}"
if [ -z "$PUBKEY" ]; then
  echo 'Usage: ./install.sh "ssh-ed25519 AAAA... termius-iphone"' >&2
  echo 'Create an Ed25519 key in Termius and pass its PUBLIC key as the argument.' >&2
  exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
  echo 'Docker not found. Run this from Umbrel where Docker is available.' >&2
  exit 1
fi
if ! docker compose version >/dev/null 2>&1; then
  echo 'Docker Compose plugin not found (docker compose). Cannot continue.' >&2
  exit 1
fi
if ! command -v tailscale >/dev/null 2>&1; then
  echo 'Tailscale CLI not found on the Umbrel host. Install/enable Tailscale first.' >&2
  exit 1
fi

TS_IP="$(tailscale ip -4 | head -n1 | tr -d '[:space:]')"
if [ -z "$TS_IP" ]; then
  echo 'Could not determine Umbrel Tailscale IPv4 address.' >&2
  exit 1
fi

BASE=/storage/claude-dev
mkdir -p "$BASE/home" "$BASE/projects" "$BASE/ssh/hostkeys"
printf '%s\n' "$PUBKEY" > "$BASE/ssh/authorized_keys"
chmod 700 "$BASE/ssh" "$BASE/ssh/hostkeys"
chmod 600 "$BASE/ssh/authorized_keys"

cat > .env <<ENVEOF
TAILSCALE_IP=$TS_IP
ENVEOF

# Ensure files used by Docker are readable; the home/project data remains owned by UID 1000.
mkdir -p "$BASE/home" "$BASE/projects"

printf '\nUmbrel Tailscale IP: %s\n' "$TS_IP"
printf 'Building and starting claude-dev...\n\n'
docker compose build --pull
docker compose up -d

printf '\nContainer status:\n'
docker compose ps
printf '\nConnect from Termius to %s, port 2222, user dev, using the matching private key.\n' "$TS_IP"
printf 'The first container startup installs Claude Code and Herdr; check logs with: docker logs -f claude-dev\n'
