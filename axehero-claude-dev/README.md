# Claude Code + Herdr TUI on Umbrel (Raspberry Pi 5 / ARM64)

This bundle runs Claude Code and Herdr TUI in a dedicated Debian/Node container. SSH terminates **inside the container**. Docker publishes TCP/2222 only on the Umbrel host's Tailscale IPv4 address, not on all interfaces.

## Layout and persistence

All persistent data is stored under `/storage/claude-dev`:

- `home/`: Claude Code login/configuration, Herdr configuration and session data, user SSH keys for GitHub.
- `projects/`: only the repositories you choose to clone.
- `ssh/authorized_keys`: public SSH key used by Termius to log in as `dev`.
- `ssh/hostkeys/`: persistent SSH server identity, so the host key does not change on rebuild.

The image installs Claude Code and Herdr into the persistent home directory at first startup. A rebuild does not erase the home or project data.

## Prerequisites

- Umbrel host with Docker and `docker compose` available.
- Tailscale already connected on Umbrel.
- iPhone connected to the same tailnet.
- A Termius Ed25519 key pair. Copy its **public** key, never its private key.

## Install

1. In Termius, create an Ed25519 key pair and copy the public key (`ssh-ed25519 AAAA...`).
2. Copy this folder to Umbrel, for example to `~/claude-dev-umbrel`.
3. From that folder, run:

   ```bash
   chmod +x install.sh
   ./install.sh 'ssh-ed25519 AAAAC3... termius-iphone'
   ```

4. Follow first-start progress:

   ```bash
   docker logs -f claude-dev
   ```

5. In Termius create a host:
   - Address: the Tailscale IP printed by `install.sh` (100.x.y.z)
   - Port: `2222`
   - Username: `dev`
   - Authentication: the matching Termius private key

No port is published on the LAN address or public interface. Do not change the Compose port mapping to `0.0.0.0:2222:2222`.

## First login

Connect from Termius. The first SSH login may take a little time if the installers are still running. Then:

```bash
cd /workspace
claude --version
herdr
```

Herdr starts or attaches to its persistent background session. Start Claude Code from a Herdr pane in the selected repository. Detach from Herdr with `Ctrl+B`, then `q`; do not use `herdr server stop` unless you intend to stop the session server.

## Add only selected repositories

Generate a dedicated GitHub key inside the container (separate from the Termius login key):

```bash
ssh-keygen -t ed25519 -C 'umbrel-claude-dev' -f ~/.ssh/github_ed25519
cat ~/.ssh/github_ed25519.pub
```

Add that public key to GitHub (SSH key or deploy key with the minimum permissions required), then create `~/.ssh/config`:

```sshconfig
Host github.com
  HostName github.com
  User git
  IdentityFile ~/.ssh/github_ed25519
  IdentitiesOnly yes
```

Set permissions and test:

```bash
chmod 700 ~/.ssh
chmod 600 ~/.ssh/config ~/.ssh/github_ed25519
ssh -T git@github.com
```

Clone only the repositories you want:

```bash
cd /workspace
git clone git@github.com:OWNER/REPOSITORY.git
```

For the user's known repositories, examples (clone only if desired):

```bash
git clone git@github.com:pasmer/operational-risk-management.git
git clone git@github.com:pasmer/ai-os.git
git clone git@github.com:pasmer/tmp-RAG.git
```

## Useful commands

Run from the Umbrel host in this project folder:

```bash
docker compose ps
docker logs -f claude-dev
docker compose restart
docker compose down       # stops/removes container; persistent /storage data remains
docker compose up -d --build
```

Inside the container:

```bash
herdr                    # attach/create Herdr session
herdr update             # update Herdr installed by its installer
claude                   # start Claude Code in current repository
git status
```

## Security notes

- SSH password login is disabled; only the Termius public key is accepted.
- Root SSH login is disabled; only user `dev` is allowed.
- The Docker published port is bound to the host's Tailscale IPv4 address. Confirm it remains that way with `docker compose ps` and `docker port claude-dev`.
- Keep the Termius private key and GitHub private key private. Do not commit `.env`, private keys, `.claude` or home-directory contents to Git.
- Claude Code can execute commands and modify files in `/workspace`; use it only on repositories you trust and review changes before pushing.
- The container shares the Umbrel host kernel. It is an isolated app environment, not a separate VM.

## Important persistence limitation

Disconnecting Termius while Herdr is running does **not** stop panes or Claude Code. A container/host reboot does stop running processes. Herdr restores its saved layout; Claude Code conversations may be resumable where the installed Herdr Claude integration reports a native session reference. Do not assume an in-progress shell process survives a reboot.

## Troubleshooting

- `bind: cannot assign requested address`: the Tailscale IP in `.env` is stale or Tailscale is not up. Run `tailscale ip -4`, update `.env`, then `docker compose up -d`.
- Cannot connect from iPhone: verify both devices are online in Tailscale, confirm Termius uses port 2222 and user `dev`, and inspect `docker logs claude-dev`.
- `Permission denied (publickey)`: verify the public key in `/storage/claude-dev/ssh/authorized_keys` matches the Termius private key and has no line wrapping.
- GitHub authentication fails: verify the separate GitHub key is registered with GitHub and `~/.ssh/config` points to it.
- First startup: installation downloads Claude Code and Herdr; wait for `docker logs -f claude-dev` to finish before connecting.
