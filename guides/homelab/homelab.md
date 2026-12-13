# Self-Hosting on a Raspberry Pi: The nerdnest Stack

## Executive Summary

This guide covers running a complete home lab from a single Docker Compose tree on a Raspberry Pi:

- **Pi-hole** for DNS and ad blocking — and for serving the `*.home` names every service lives behind
- **nginx** as a plain-HTTP reverse proxy, so every service gets a clean URL instead of a port number
- **Portainer** as the ops layer: the only thing booted by compose, and the runtime every other service runs in as a stack
- **qBittorrent**, **Samba**, **nAlpine** (DLNA), and the **homepage** dashboard
- An ops story that survives contact with reality: updates, rebuilds, backups, troubleshooting

Three principles shape the whole stack:

1. **Names over IPs.** Every service is reachable as `http://<service>.home`; nothing depends on remembering an address.
2. **Plain HTTP inside a trusted LAN.** No certificate dance, no client cert stores. Remote access, if ever needed, belongs on a VPN — not on public ports with self-signed TLS.
3. **The repo is the design, Portainer is the runtime.** Compose files in git are the canonical definitions; the live box runs them as Portainer stacks, and secrets live in Portainer's stack environment — never in git. A clone plus the Portainer UI rebuilds the box.

What is deliberately *not* here: automatic update agents (removed — updates are manual or through Portainer), Immich (moved off the Pi to a GPU box; it gets its own guide), and a TLS edge (see "What We Removed, and Why").

## How the Pieces Fit

One request path, start to finish:

1. A client asks for `page.home`.
2. **Pi-hole** answers from its local DNS records: `<name>.home → <pi-ip>`.
3. **nginx**, listening on `:80`, matches the `Host` header to a vhost and proxies to the service's local port.
4. The service answers; the dashboard (**homepage**) links everything together with live widgets.

| URL | Proxied to | Service |
|---|---|---|
| `http://pihole.home` | `127.0.0.1:8095` | Pi-hole admin |
| `http://portainer.home` | `127.0.0.1:9000` | Portainer |
| `http://nalpine.home` | `127.0.0.1:8200` | nAlpine control UI |
| `http://qbittorrent.home` | `127.0.0.1:8280` | qBittorrent WebUI |
| `http://homeassistant.home` | `127.0.0.1:8123` | Home Assistant (when enabled) |
| `http://page.home` | `127.0.0.1:3000` | homepage dashboard |

Samba sits beside the proxy, not behind it: shares appear as `\\<pi-name>` on the LAN via WS-Discovery.

## Bootstrap

Prerequisites: a Pi running Docker (Pi OS or Alpine), and `git`.

The compose tree is deliberately minimal at the edge — **only Portainer boots from it**:

```sh
git clone <your-fork>/nerdnest.git && cd nerdnest
git submodule init && git submodule update
docker compose up -d portainer
```

Everything else is a **Portainer stack**:

1. Portainer UI → **Stacks → Add stack**.
2. Paste — or point at — the per-service compose file from this repo
   (`pihole/compose.yml`, `nginx/compose.yml`, …). The repo file is the
   definition; the stack is the instance.
3. Set secrets in the stack's **Environment** section (`PIHOLE_WEBPASSWORD`,
   share credentials, widget keys…). The variable *names* are documented in
   `.env.example`, `homepage/.env.example`, and `samba/data/config.example.yml`;
   the *values* live in Portainer and never touch git.
4. Deploy.

One stack needs the repo checkout on the Pi: **nAlpine** builds from source, so
its stack's build context points into the clone. Keep the clone; it is also the
mirror the sync rule below is measured against.

nAlpine's image lives on the Pi, not in a registry, so it has to be built there
before the stack can start. The reliable path is the compose command — and the
root compose does not include nAlpine, so name the file:

```sh
docker compose -f nAlpine/compose.yml build
```

Deploy (or redeploy) the stack in Portainer afterwards. The same command is the
rebuild path after any change to nAlpine's source.

The gitignored `.env` copies still exist for running a stack *outside* Portainer
(a second box, an experiment). On this Pi, Portainer's stack environment is the
source of truth.

## Two Layers: Repo as Design, Portainer as Runtime

This split is deliberate, and it has rules:

- **Why.** One UI for logs, restarts, and redeploy across every service; secrets
  physically out of git; daily ops without SSH.
- **The sync rule.** The repo is canonical. Any change made in the Portainer UI
  is mirrored back into the repo **in the same sitting**. Drift is the failure
  mode: a stack edited only in the UI gets silently lost the next time the box
  is rebuilt from the repo — and a repo change that never reached the UI simply
  does nothing.
- **Secrets live in stack env.** Consequence for backups: Portainer's `/data`
  holds every stack definition *and* its environment. If the box dies, that one
  directory is the whole runtime state — back it up, or export stacks on a
  schedule. The `.env.example` files document variable names so a fresh box can
  be rebuilt in minutes.
- **What stays in git:** topology (compose files), the nginx conf, homepage
  config, and example files. Definitions and names — never values.

## The DNS Layer (the Part Everyone Skips)

The reverse proxy is useless until names resolve. Two one-time steps in the Pi-hole admin:

1. **Settings → DNS:** set real upstream resolvers. The container must never use its own loopback as upstream — that is a resolver talking to itself.
2. **Filters → DNS → Local DNS:** add one record per name above (`pihole.home`, `portainer.home`, `nalpine.home`, `qbittorrent.home`, `homeassistant.home`, `page.home`), each pointing at `<pi-ip>`.

Then point your router's DHCP DNS at `<pi-ip>` so the whole LAN — phones, TVs, guests — resolves the names without per-device configuration.

Verify from any client:

```sh
nslookup page.home <pi-ip>    # should answer with <pi-ip>
```

If this step is missing, nothing else in the stack will appear broken — it will just *not resolve*, which is more confusing than an error.

## The Reverse Proxy, Plain HTTP Only

Each vhost is the same four lines: match a name, forward to loopback, pass the real client along.

```nginx
server {
        listen 80;
        server_name portainer.home;
        location / {
                proxy_pass http://127.0.0.1:9000;
                proxy_set_header Host $host;
                proxy_set_header X-Real-IP $remote_addr;
                proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }
}
```

Why no TLS: a self-signed CA means installing a trust anchor on *every client device* to earn a green padlock inside your own living room — a week of clicking for zero real security gain on a LAN you already trust. The threat model that matters here is remote access, and the right answer for that is a VPN (WireGuard/Tailscale) reaching the Pi, not exposed ports. If remote access ever ships, it lands on the VPN, and TLS on the LAN stays optional.

## Service Notes: the One Non-Obvious Knob Each

- **Pi-hole** — password comes from the stack environment in Portainer
  (`${PIHOLE_WEBPASSWORD}` interpolation), never from the compose file or git.
  It runs with `NET_ADMIN` and an IPv6-capable bridge; its data lives in a
  gitignored `data/` directory.
- **Portainer** — mounts `/var/run/docker.sock`. That socket is root-equivalent access to the host; on a single-user LAN box that trade is accepted knowingly.
- **qBittorrent** — `WEBUI_PORT`, `PUID/PGID`, and a downloads mount are the three lines worth understanding before debugging permissions.
- **nAlpine** — a git submodule that **builds from source**: the Dockerfile compiles `sserver/main.c` in a build stage, so there are no prebuilt binaries and no arch-specific swaps. It listens on `8200` (the port nginx, the dashboard, and its own embedded UI all expect). Because it is `pull_policy: never`, `docker compose pull` never touches it — rebuild after changing its source, and remember its Portainer stack builds against the repo checkout on the Pi.
- **Samba** — `data/config.yml` is gitignored (it holds credentials); commit an example, copy, edit. `WSDD2_ENABLE=1` is what makes `\\<pi-name>` appear in file pickers without typing paths.
- **homepage** — widget keys resolve from `homepage/.env` as `{{HOMEPAGE_VAR_*}}`. A blank widget is a missing variable, not a broken widget.
- **Home Assistant** — a compose file lives here, but no Portainer stack yet. When you deploy it, keep `privileged: true`: it is genuinely required there for USB/Zigbee passthrough. That is the only place privileged survives in this stack — nAlpine and everything else run unprivileged, and "it needed privileged once" is not a reason.

## Ops

**Updates:**

Redeploy a stack from the Portainer UI — that is the primary path. Compose
commands remain for services run outside Portainer and for nAlpine's rebuild:

```sh
docker compose -f nAlpine/compose.yml build   # nAlpine: rebuild, don't pull
```

Redeploy the nAlpine stack in Portainer afterwards so the running container
picks up the new image — a CLI `up` from that file would create a container
Portainer does not manage.

There is no update daemon on this box by choice: an agent that restarts
containers behind your back turned out to be more trouble than the manual
pass it replaced.

**Backups — what actually matters:**

- **Portainer's `/data`** — every stack definition and its environment lives
  there. This is the single directory that makes the box restorable.
- Pi-hole config lives in its gitignored `data/`; snapshot it before gravity/regex changes.
- Samba shares are your media and repos — they live on the Pi's disks; treat the Pi as single-copy hardware and back up off-box.
- `homepage/config/` and all compose files are in git already.

**Troubleshooting, in the order things actually fail:**

| Symptom | First place to look |
|---|---|
| `*.home` doesn't resolve | Pi-hole local DNS records; router DHCP DNS pointed at the Pi |
| 502 / connection refused via a `.home` URL | compose `ports:` vs the vhost's `proxy_pass` — the ports must agree (nAlpine once served 8202 while everything expected 8200) |
| Pi-hole has no upstream / flaky resolution | container `dns:` and Settings → DNS upstreams |
| Blank dashboard widget | the matching `HOMEPAGE_VAR_*` in the stack environment |
| Share doesn't appear in network browse | `WSDD2_ENABLE=1` and same-subnet broadcast |
| A change works in the UI but not in the repo (or vice versa) | Drift — apply the sync rule: mirror the change into the repo in the same sitting |

## What We Removed, and Why

- **Watchtower (auto-updates).** It never worked reliably on this box. An update system you don't trust is worse than no update system: remove it, own the manual pass.
- **Immich.** It worked, then moved to a WSL box so its ML and transcoding could use a GPU. A guide has to describe the box that exists; the GPU Immich story is a separate guide waiting to be written.
- **The TLS edge.** A test that worked, but the cost (trust anchors on every client) never paid for itself on a LAN. Removed rather than half-maintained.
- **Secrets in git.** Committed passwords were the single worst thing in the old tree. They now live in Portainer's stack environment, with `.env.example` files documenting names only — and anything that was ever committed should be considered rotated-and-dead.

## Next Steps

- [ ] Rotate anything whose password was ever committed
- [ ] Schedule an off-box backup of the Pi's disks — Portainer `/data` first
- [ ] Export Portainer stacks (or snapshot `/data`) on a schedule
- [ ] Re-enable Home Assistant when a USB radio is attached
- [ ] Evaluate WireGuard for remote access (the only sanctioned way "off the LAN")