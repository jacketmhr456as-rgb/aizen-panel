# Aizen

A self-hosted web platform in one container: a website, a realtime API, and a private admin console — behind automatic HTTPS.

Deploys as-is on Railway or any Linux VPS with Docker.

## What's inside

- **Website** — a fast static site (home, pricing, docs, blog, changelog, status) served by nginx, with SEO basics and security headers.
- **Realtime API** — WebSocket and HTTP/2 streaming endpoints for live data.
- **Admin console** — a private console for managing users and settings, with rate limiting and no default credentials.

## Deploy on Railway

1. Create a new Railway project from this repository.
2. Add a persistent volume mounted at `/var/lib/marzban`.
3. In **Settings → Networking**, generate a public domain for port **8080**.
4. Set the variables:

```env
AIZEN_MODE=edge
PORT=8080
PANEL_DOMAIN=your-app.up.railway.app
AIZEN_ADMIN_USER=you
AIZEN_ADMIN_PASS=a-long-strong-password
```

5. Deploy. Run a single replica (the data store is SQLite on the volume).

## Any Linux VPS

Open one TCP port (443 by default), then run as root:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/jacketmhr456as-rgb/aizen-panel/main/install.sh)
```

Without a domain, a free `IP.sslip.io` hostname is used.

## Management

```bash
bash /opt/aizen-panel/install.sh info     # console address and password
bash /opt/aizen-panel/install.sh logs     # follow logs
bash /opt/aizen-panel/install.sh update   # pull and rebuild
bash /opt/aizen-panel/install.sh restart
bash /opt/aizen-panel/install.sh uninstall
```

## Configuration

All variables are optional. The common ones:

| Variable | Default | Description |
|---|---|---|
| `AIZEN_MODE` | `edge` | `edge` runs behind a managed HTTPS edge on 8080; `vps` serves TLS itself on one port |
| `PANEL_DOMAIN` | auto | Public hostname |
| `AIZEN_BRAND` | `AIZEN` | Name shown in the console |
| `AIZEN_ADMIN_USER` / `AIZEN_ADMIN_PASS` | random password on first boot | Admin login |
| `AIZEN_PANEL_PATH` | random `/admin/<32 hex>` | A fixed console path (12+ characters) |

## Requirements

- Linux server with 1 vCPU and 1 GB RAM or more (or a Railway service)
- Docker 24+ for VPS installs (installed automatically by `install.sh`)

## License

Built on open-source components; each keeps its own license.