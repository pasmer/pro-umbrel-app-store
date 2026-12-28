FROM node:22-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    HOME=/home/dev \
    PATH=/home/dev/.local/bin:/home/dev/.local/share/claude/versions:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    LANG=C.UTF-8 \
    TERM=xterm-256color

RUN apt-get update && apt-get install -y --no-install-recommends \
      openssh-server git curl ca-certificates ripgrep procps less nano vim-tiny \
      jq python3 make g++ tini gosu \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 1000 dev \
    && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash dev \
    && mkdir -p /run/sshd /var/lib/ssh /etc/ssh/authorized_keys /workspace \
    && chmod 0755 /var/lib/ssh

COPY sshd_config /etc/ssh/sshd_config
COPY entrypoint.sh /usr/local/sbin/claude-dev-entrypoint
RUN chmod 0755 /usr/local/sbin/claude-dev-entrypoint

EXPOSE 2222
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/sbin/claude-dev-entrypoint"]
