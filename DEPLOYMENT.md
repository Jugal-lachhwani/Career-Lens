# Deploying CareerLens

The target is a single Linux server running Docker with the Compose plugin.

## Pipeline

`.github/workflows/ci-cd.yml` runs these jobs in order:

| Job | Runs on | What it does |
|---|---|---|
| `test` | pushes to `main`, pull requests | Lint, migrations against PostgreSQL, tests |
| `integration` | same | Builds the image, starts the stack, smoke tests it through Nginx |
| `publish` | pushes to `main` | Pushes the image to GitHub Container Registry |
| `deploy` | pushes to `main`, when enabled | Updates the server over SSH |

## First-time server setup

1. Point a DNS A record for your domain at the server. Open ports 22, 80 and 443.
2. Clone the repository and create `.env` (see the README). For a public server also set:

   ```env
   DOMAIN=jobs.example.com
   ALLOWED_ORIGINS=https://jobs.example.com
   DB_PASSWORD=<a long random value>
   ```

3. Make the log directory writable by the container user: `mkdir -p logs && sudo chown 1000:1000 logs`.
4. Get the certificate:

   ```bash
   DOMAIN=jobs.example.com EMAIL=you@example.com ./deploy/init-tls.sh
   ```

5. Start the stack:

   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
   ```

The `certbot` service renews the certificate, and Nginx reloads every 6 hours.

## Enable automatic deployment

In the GitHub repository settings add:

| Type | Name | Value |
|---|---|---|
| Variable | `DEPLOY_ENABLED` | `true` |
| Variable | `DEPLOY_PATH` | Repository directory on the server |
| Secret | `DEPLOY_HOST` | Server address |
| Secret | `DEPLOY_USER` | SSH user that can run Docker |
| Secret | `DEPLOY_SSH_KEY` | Private key used only for deployment |
| Secret | `DEPLOY_KNOWN_HOSTS` | Output of `ssh-keyscan <host>`, verified against the server |

If the container package is private, run `docker login ghcr.io` once on the server
with a token that has `read:packages`.

## Before exposing it publicly

The bundled frontend does not send an API key, and the endpoints that list jobs,
search history and chat sessions have no authentication. Anyone who can reach the
site can read that data and spend your LLM and Apify credits. Restrict access
(for example with HTTP basic auth in Nginx or a firewall allow-list) or add user
authentication first.
