#!/bin/bash
set -e

# This script is intended for Debian/Ubuntu/WSL environments.
# It installs nginx (if missing), creates a self-signed cert and enables the gov-app site.

if [ "$EUID" -ne 0 ]; then
  echo "Please run as root: sudo ./scripts/setup_nginx.sh"
  exit 1
fi

apt update
apt install -y nginx openssl

mkdir -p /etc/nginx/ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/nginx/ssl/app.key \
  -out /etc/nginx/ssl/app.crt \
  -subj "/C=US/ST=State/L=City/O=Org/OU=IT/CN=localhost"

# Copy site config from project if present, else write fallback
PROJECT_SITE="/mnt/c/Users/ADMIN PC/Documents/gov_app1/deploy/nginx/gov-app"
if [ -f "$PROJECT_SITE" ]; then
  cp "$PROJECT_SITE" /etc/nginx/sites-available/gov-app
else
  cat > /etc/nginx/sites-available/gov-app <<'EOF'
server {
    listen 443 ssl;
    server_name localhost;

    ssl_certificate     /etc/nginx/ssl/app.crt;
    ssl_certificate_key /etc/nginx/ssl/app.key;

    ssl_protocols TLSv1.2 TLSv1.3;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
    }
}
EOF
fi

ln -sf /etc/nginx/sites-available/gov-app /etc/nginx/sites-enabled/gov-app
nginx -t
systemctl restart nginx

echo "Nginx configured. HTTPS available on https://localhost (self-signed)."
