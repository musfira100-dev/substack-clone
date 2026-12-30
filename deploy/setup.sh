#!/bin/bash
# Ubuntu 24.04 server. Run from /var/www/substack:  sudo bash deploy/setup.sh YOUR_DOMAIN_OR_IP
set -euo pipefail
HOST="${1:?Usage: sudo bash deploy/setup.sh YOUR_DOMAIN_OR_IP}"
cd /var/www/substack

apt-get update
apt-get install -y python3-venv nginx
python3 -m venv venv
venv/bin/pip install -r requirements.txt

if [ ! -f .env ]; then
  KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(50))")
  printf 'DJANGO_SECRET_KEY=%s\nDJANGO_ALLOWED_HOSTS=%s\n' "$KEY" "$HOST" > .env
  chmod 600 .env
fi

set -a; . ./.env; set +a
venv/bin/python manage.py migrate --noinput
venv/bin/python manage.py collectstatic --noinput
chgrp www-data . db.sqlite3
chmod 775 .
chmod 664 db.sqlite3
chown -R www-data:www-data media

cp deploy/substack.service /etc/systemd/system/
sed "s/YOUR_DOMAIN_OR_IP/$HOST/" deploy/nginx.conf > /etc/nginx/sites-available/substack
ln -sf /etc/nginx/sites-available/substack /etc/nginx/sites-enabled/substack
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl daemon-reload
systemctl enable substack
systemctl restart substack nginx
echo "Done: http://$HOST/"
