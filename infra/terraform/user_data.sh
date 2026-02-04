#!/usr/bin/env bash
set -euo pipefail

# Fully automated bootstrap for demo/POC.
# - Pull frontend + backend artifacts from S3
# - Configure nginx (static + /api proxy)
# - Run backend as a systemd service (binds 127.0.0.1:8000)
# - Optional: obtain and install HTTPS cert (Certbot) if DNS is already in place

export DEBIAN_FRONTEND=noninteractive

exec > >(tee /var/log/user-data.log | logger -t user-data -s 2>/dev/console) 2>&1

apt-get update -y
apt-get install -y nginx python3 python3-venv python3-pip unzip awscli curl ca-certificates

ARTIFACTS_BUCKET="${artifacts_bucket_name}"
FRONTEND_ZIP_KEY="${frontend_zip_key}"
BACKEND_ZIP_KEY="${backend_zip_key}"
BACKEND_ENV_KEY="${backend_env_key}"

SITE_DOMAINS="${site_domains}"
CERTBOT_DOMAINS_ARGS="${certbot_domains_args}"
CERTBOT_EMAIL="${certbot_email}"
ENABLE_HTTPS="${enable_https}"

# App dirs
mkdir -p /opt/dinheiro-do-povo
mkdir -p /var/www/dinheiro-do-povo
mkdir -p /etc/dinheiro-do-povo

cat >/var/www/dinheiro-do-povo/index.html <<'HTML'
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Bootstrap in progress…</title>
  </head>
  <body>
    <h1>Bootstrap in progress…</h1>
    <p>If you see this for more than ~2 minutes, check <code>/var/log/user-data.log</code>.</p>
  </body>
</html>
HTML

write_nginx_site() {
  cat >/etc/nginx/sites-available/dinheiro-do-povo <<'NGINX'
# --- Basic hardening defaults (nginx-level) ---
# Rate limiting zones (shared memory):
# - api_general: for read-only/public API requests
# - api_ingest: stricter for ingestion endpoints
limit_req_zone $binary_remote_addr zone=api_general:10m rate=30r/s;
limit_req_zone $binary_remote_addr zone=api_ingest:10m rate=2r/s;

server {
  listen 80 default_server;
  listen [::]:80 default_server;
  server_name __SERVER_NAMES__;

  root /var/www/dinheiro-do-povo;
  index index.html;

  # Request size limits
  client_max_body_size 2m;

  # Security headers (safe baseline)
  add_header X-Content-Type-Options "nosniff" always;
  add_header Referrer-Policy "strict-origin-when-cross-origin" always;
  add_header X-Frame-Options "DENY" always;
  # CSP baseline for SPA + same-origin API. Update if you add third-party scripts/assets.
  add_header Content-Security-Policy "default-src 'self'; base-uri 'self'; object-src 'none'; frame-ancestors 'none'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self';" always;

  location /healthz {
    return 200 "ok\n";
    add_header Content-Type text/plain;
  }

  location / {
    # SPA fallback (React Router)
    try_files $uri $uri/ /index.html;
  }

  location /api/ {
    # API rate limiting (general)
    limit_req zone=api_general burst=60 nodelay;

    # Proxy timeouts (nginx -> backend)
    proxy_connect_timeout 5s;
    proxy_send_timeout 60s;
    proxy_read_timeout 60s;
    send_timeout 60s;

    proxy_pass http://127.0.0.1:8000/;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
  }

  # Stricter limits for ingestion endpoints
  # Backend routes:
  # - POST /deputados/{deputy_id}/ingest
  # - POST /deputados/ingest-all
  # Externally (via nginx /api/ prefix): /api/deputados/.../ingest
  location ~ ^/api/deputados/(ingest-all|[^/]+/ingest)$ {
    limit_req zone=api_ingest burst=5 nodelay;
    client_max_body_size 2m;

    proxy_connect_timeout 5s;
    # Ingestion can legitimately take a long time. Nginx timeouts cannot truly be "removed",
    # so we set them very high to behave like "no timeout" for POC usage.
    proxy_send_timeout 30m;
    proxy_read_timeout 30m;
    send_timeout 30m;

    # Regex locations cannot use proxy_pass with a URI part (trailing slash).
    # We first strip the /api prefix, then proxy the rewritten URI as-is.
    rewrite ^/api/(.*)$ /$1 break;
    proxy_pass http://127.0.0.1:8000;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
  }
}
NGINX

  # Always accept direct IP access as a fallback (via `_`).
  if [ -n "$SITE_DOMAINS" ]; then
    sed -i "s/__SERVER_NAMES__/$SITE_DOMAINS _/g" /etc/nginx/sites-available/dinheiro-do-povo
  else
    sed -i "s/__SERVER_NAMES__/_/g" /etc/nginx/sites-available/dinheiro-do-povo
  fi

  rm -f /etc/nginx/sites-enabled/default || true
  ln -sf /etc/nginx/sites-available/dinheiro-do-povo /etc/nginx/sites-enabled/dinheiro-do-povo
  nginx -t
  systemctl enable nginx
  systemctl restart nginx
}

deploy_frontend_from_s3() {
  if [ -z "$ARTIFACTS_BUCKET" ]; then
    echo "ARTIFACTS_BUCKET is empty; skipping frontend deploy."
    return 0
  fi

  echo "Deploying frontend from s3://$ARTIFACTS_BUCKET/$FRONTEND_ZIP_KEY"
  aws s3 cp "s3://$ARTIFACTS_BUCKET/$FRONTEND_ZIP_KEY" /tmp/frontend.zip

  rm -rf /tmp/frontend-dist || true
  mkdir -p /tmp/frontend-dist
  unzip -o /tmp/frontend.zip -d /tmp/frontend-dist

  local stage_root="/tmp/frontend-dist"
  if [ -f "/tmp/frontend-dist/dist/index.html" ] && [ -d "/tmp/frontend-dist/dist/assets" ]; then
    stage_root="/tmp/frontend-dist/dist"
  fi

  # Replace web root atomically-ish.
  rm -rf /var/www/dinheiro-do-povo/* || true
  cp -R "$stage_root/." /var/www/dinheiro-do-povo/

  if [ ! -f /var/www/dinheiro-do-povo/index.html ] || [ ! -d /var/www/dinheiro-do-povo/assets ]; then
    echo "ERROR: frontend zip does not contain a production build at root (index.html + assets/)."
    echo "Expected either:"
    echo " - zip root: index.html + assets/ (recommended), or"
    echo " - zip contains dist/: dist/index.html + dist/assets/"
    exit 1
  fi
  if grep -q "/src/main.tsx" /var/www/dinheiro-do-povo/index.html; then
    echo "ERROR: frontend looks like source build (index.html references /src/main.tsx). Fix your dist.zip."
    exit 1
  fi
}

deploy_backend_from_s3() {
  if [ -z "$ARTIFACTS_BUCKET" ]; then
    echo "ARTIFACTS_BUCKET is empty; skipping backend deploy."
    return 0
  fi

  echo "Deploying backend from s3://$ARTIFACTS_BUCKET/$BACKEND_ZIP_KEY"
  aws s3 cp "s3://$ARTIFACTS_BUCKET/$BACKEND_ZIP_KEY" /tmp/backend.zip

  mkdir -p /opt/dinheiro-do-povo/backend
  rm -rf /opt/dinheiro-do-povo/backend/* || true
  unzip -o /tmp/backend.zip -d /opt/dinheiro-do-povo/backend

  # Ensure ubuntu can manage venv.
  chown -R ubuntu:ubuntu /opt/dinheiro-do-povo/backend

  if [ ! -f /opt/dinheiro-do-povo/backend/requirements.txt ]; then
    echo "ERROR: backend.zip missing requirements.txt at root."
    exit 1
  fi
  if [ ! -d /opt/dinheiro-do-povo/backend/src ]; then
    echo "ERROR: backend.zip missing src/ at root."
    exit 1
  fi

  su - ubuntu -c "cd /opt/dinheiro-do-povo/backend && rm -rf .venv && python3 -m venv .venv"
  su - ubuntu -c "cd /opt/dinheiro-do-povo/backend && ./.venv/bin/python -m pip install --upgrade pip"
  su - ubuntu -c "cd /opt/dinheiro-do-povo/backend && ./.venv/bin/pip install -r requirements.txt"
}

install_backend_env() {
  if [ -z "$ARTIFACTS_BUCKET" ]; then
    echo "ARTIFACTS_BUCKET is empty; skipping backend env download."
    return 0
  fi

  echo "Downloading backend env from s3://$ARTIFACTS_BUCKET/$BACKEND_ENV_KEY"
  aws s3 cp "s3://$ARTIFACTS_BUCKET/$BACKEND_ENV_KEY" /etc/dinheiro-do-povo/backend.env
  chmod 600 /etc/dinheiro-do-povo/backend.env
}

write_backend_systemd_unit() {
  cat >/etc/systemd/system/dinheiro-do-povo-api.service <<'UNIT'
[Unit]
Description=Dinheiro do povo API (FastAPI)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/opt/dinheiro-do-povo/backend
EnvironmentFile=/etc/dinheiro-do-povo/backend.env
Environment=PYTHONPATH=/opt/dinheiro-do-povo/backend/src
ExecStart=/opt/dinheiro-do-povo/backend/.venv/bin/python -m uvicorn change_brazil_mvp.api:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

  systemctl daemon-reload
  systemctl enable --now dinheiro-do-povo-api
}

imds_public_ipv4() {
  # IMDSv2 first; fallback to IMDSv1.
  local token
  token="$(curl -fsS -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 60" || true)"
  if [ -n "$token" ]; then
    curl -fsS "http://169.254.169.254/latest/meta-data/public-ipv4" -H "X-aws-ec2-metadata-token: $token" || true
  else
    curl -fsS "http://169.254.169.254/latest/meta-data/public-ipv4" || true
  fi
}

maybe_enable_https_with_certbot() {
  if [ "$ENABLE_HTTPS" != "true" ]; then
    echo "ENABLE_HTTPS is false; skipping certbot."
    return 0
  fi
  if [ -z "$SITE_DOMAINS" ]; then
    echo "SITE_DOMAINS is empty; skipping certbot."
    return 0
  fi
  if [ -z "$CERTBOT_EMAIL" ]; then
    echo "CERTBOT_EMAIL is empty; skipping certbot."
    return 0
  fi

  local public_ip
  public_ip="$(imds_public_ipv4)"
  if [ -z "$public_ip" ]; then
    echo "Could not determine public IPv4 via IMDS; skipping certbot."
    return 0
  fi

  # Only attempt certbot if at least one domain resolves to this instance IP.
  local any_ok="false"
  for d in $SITE_DOMAINS; do
    local resolved
    resolved="$(getent ahostsv4 "$d" | awk 'NR==1{print $1}')"
    if [ "$resolved" = "$public_ip" ]; then
      any_ok="true"
    else
      echo "DNS not ready for $d (resolves to '$resolved', expected '$public_ip')."
    fi
  done

  if [ "$any_ok" != "true" ]; then
    echo "DNS does not point to this instance yet; leaving HTTP-only."
    return 0
  fi

  apt-get install -y certbot python3-certbot-nginx
  # Certbot will edit nginx config to add SSL + redirects.
  certbot --nginx $CERTBOT_DOMAINS_ARGS -m "$CERTBOT_EMAIL" --agree-tos --non-interactive --redirect || {
    echo "Certbot failed; leaving HTTP-only. Check /var/log/letsencrypt/letsencrypt.log"
    return 0
  }

  systemctl reload nginx
}

write_nginx_site
deploy_backend_from_s3
install_backend_env
write_backend_systemd_unit

# Basic backend health check (local only)
curl -fsS http://127.0.0.1:8000/health >/dev/null || true

deploy_frontend_from_s3
systemctl reload nginx

maybe_enable_https_with_certbot


