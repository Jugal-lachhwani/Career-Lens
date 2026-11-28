#!/usr/bin/env sh
# Obtain the first Let's Encrypt certificate. Run once on the server.
#
#   DOMAIN=jobs.example.com EMAIL=you@example.com ./deploy/init-tls.sh
#
# Add STAGING=1 for a test certificate that does not count against rate limits.
# DNS for DOMAIN must already point here, and port 80 must be free.
set -eu

: "${DOMAIN:?Set DOMAIN}"
: "${EMAIL:?Set EMAIL}"
cd "$(dirname "$0")/.."

docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm --no-deps \
    -p 80:80 --entrypoint certbot certbot \
    certonly --standalone --non-interactive --agree-tos \
    --email "$EMAIL" -d "$DOMAIN" ${STAGING:+--staging}
