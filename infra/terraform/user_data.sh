#!/usr/bin/env bash
set -euo pipefail

# Basic bootstrap for POC.
# This script intentionally keeps deployment steps minimal; you can harden later.

export DEBIAN_FRONTEND=noninteractive

apt-get update -y
apt-get install -y nginx python3 python3-venv python3-pip unzip awscli

# App dirs
mkdir -p /opt/dinheiro-do-povo
mkdir -p /var/www/dinheiro-do-povo

# Placeholder page so you can verify the deploy before uploading the real frontend build.
cat >/var/www/dinheiro-do-povo/index.html <<'HTML'
<!doctype html>
<html lang="pt-BR">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Dinheiro do povo — POC</title>
    <style>
      body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 40px; }
      .box { max-width: 760px; padding: 20px; border: 1px solid #e5e7eb; border-radius: 12px; }
      code { background: #f3f4f6; padding: 2px 6px; border-radius: 6px; }
    </style>
  </head>
  <body>
    <div class="box">
      <h1>Dinheiro do povo — POC</h1>
      <p>Infra criada com sucesso. Próximo passo: enviar o build do frontend para <code>/var/www/dinheiro-do-povo</code>
      e iniciar o backend FastAPI em <code>127.0.0.1:8000</code>.</p>
      <p>Nginx está configurado para proxy <code>/api/*</code> → <code>127.0.0.1:8000</code>.</p>
    </div>
  </body>
</html>
HTML

# NOTE:
# - Put built frontend into /var/www/dinheiro-do-povo (e.g. rsync/scp from CI).
# - Run FastAPI on 127.0.0.1:8000 (systemd) and proxy via nginx /api/.
# - Set env vars for Aura and INGEST_API_KEY in the systemd unit.

cat >/etc/nginx/sites-available/dinheiro-do-povo <<'NGINX'
server {
  listen 80;
  server_name dinheirodopovo.com.br www.dinheirodopovo.com.br;

  root /var/www/dinheiro-do-povo;
  index index.html;

  location / {
    try_files $uri /index.html;
  }

  location /api/ {
    proxy_pass http://127.0.0.1:8000/;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
  }
}
NGINX

rm -f /etc/nginx/sites-enabled/default || true
ln -sf /etc/nginx/sites-available/dinheiro-do-povo /etc/nginx/sites-enabled/dinheiro-do-povo
nginx -t
systemctl enable nginx
systemctl restart nginx


