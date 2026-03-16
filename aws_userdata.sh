#!/bin/bash
# EC2 User Data script for ITC Utility Portal
# Paste in: EC2 Console -> Launch Instance -> Advanced Details -> User Data
#
# Handles first boot (full install) and restarts after Spot eviction.
# Set Spot interruption to STOP (not Terminate) so EBS data survives.

set -euo pipefail
exec > >(tee /var/log/itc_userdata.log) 2>&1

REPO_URL="https://github.com/PRATGAR/ITC-UTILITY-PORTAL.git"
APP_DIR="/home/ec2-user/itc_utility_portal"
DATA_DIR="/home/ec2-user/itc_data"
FIRST_BOOT_FLAG="/home/ec2-user/.itc_first_boot_done"

echo "===== ITC Utility Portal startup $(date) ====="

# IMDSv2 metadata helper
get_metadata() {
    local path="$1"
    local token
    token=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" \
        -H "X-aws-ec2-metadata-token-ttl-seconds: 300" \
        --connect-timeout 2 --max-time 3 2>/dev/null) || true
    curl -s -H "X-aws-ec2-metadata-token: $token" \
        "http://169.254.169.254/latest/meta-data/${path}" \
        --connect-timeout 2 --max-time 3 2>/dev/null || echo ""
}

install_interruption_handler() {
    echo ">>> Installing Spot interruption handler..."

    cat > /usr/local/bin/spot-interruption-handler.sh << 'HANDLER'
#!/bin/bash
# Polls for Spot interruption notice, gracefully stops containers on eviction.
APP_DIR="/home/ec2-user/itc_utility_portal"
while true; do
    TOKEN=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" \
        -H "X-aws-ec2-metadata-token-ttl-seconds: 300" \
        --connect-timeout 2 --max-time 3 2>/dev/null) || true

    HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" \
        -H "X-aws-ec2-metadata-token: $TOKEN" \
        --connect-timeout 2 --max-time 3 \
        http://169.254.169.254/latest/meta-data/spot/instance-action)

    if [ "$HTTP_CODE" = "200" ]; then
        echo "$(date) SPOT INTERRUPTION – stopping containers..."
        docker compose -f "${APP_DIR}/docker-compose.prod.yml" stop --timeout 90
        sync
        exit 0
    fi
    sleep 5
done
HANDLER
    chmod +x /usr/local/bin/spot-interruption-handler.sh

    cat > /etc/systemd/system/spot-interruption-handler.service << 'SERVICE'
[Unit]
Description=Spot Interruption Handler
After=docker.service
Requires=docker.service

[Service]
Type=simple
ExecStart=/usr/local/bin/spot-interruption-handler.sh
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
SERVICE

    systemctl daemon-reload
    systemctl enable spot-interruption-handler.service
    systemctl start spot-interruption-handler.service
}

if [ ! -f "$FIRST_BOOT_FLAG" ]; then
    echo ">>> First boot – full install..."

    yum update -y
    yum install -y docker git python3
    systemctl start docker
    systemctl enable docker
    usermod -aG docker ec2-user

    # Docker Compose
    mkdir -p /usr/local/lib/docker/cli-plugins
    curl -SL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)" \
        -o /usr/local/lib/docker/cli-plugins/docker-compose
    chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
    ln -sf /usr/local/lib/docker/cli-plugins/docker-compose /usr/local/bin/docker-compose

    # Buildx
    curl -SL "https://github.com/docker/buildx/releases/download/v0.19.3/buildx-v0.19.3.linux-$(uname -m)" \
        -o /usr/local/lib/docker/cli-plugins/docker-buildx
    chmod +x /usr/local/lib/docker/cli-plugins/docker-buildx

    git clone "$REPO_URL" "$APP_DIR"
    chown -R ec2-user:ec2-user "$APP_DIR"

    # Persistent data dir (survives container rebuilds and Spot evictions)
    mkdir -p "$DATA_DIR/media"
    touch "$DATA_DIR/db.sqlite3"
    chown -R ec2-user:ec2-user "$DATA_DIR"

    # Generate .env once so SECRET_KEY stays stable across restarts
    PUBLIC_IP=$(get_metadata "public-ipv4")
    PUBLIC_IP=${PUBLIC_IP:-localhost}
    SECRET_KEY=$(python3 -c "
import secrets, string
chars = string.ascii_letters + string.digits + '!@\$%^&*(-_=+)'
print(''.join(secrets.choice(chars) for _ in range(60)))
")

    cat > "$DATA_DIR/.env" << EOF
DJANGO_SECRET_KEY=${SECRET_KEY}
DJANGO_DEBUG=False
ALLOWED_HOSTS=${PUBLIC_IP} localhost 127.0.0.1
EOF
    chmod 600 "$DATA_DIR/.env"
    chown ec2-user:ec2-user "$DATA_DIR/.env"

    install_interruption_handler

    touch "$FIRST_BOOT_FLAG"
    echo ">>> First boot complete."

else
    echo ">>> Restart after stop – skipping install."

    systemctl start docker || true

    if [ -d "$APP_DIR" ]; then
        cd "$APP_DIR"
        git pull origin main || echo "WARNING: git pull failed"
    fi

    systemctl start spot-interruption-handler.service || true
fi

# Start the app (runs on every boot)
echo ">>> Starting application..."
cd "$APP_DIR"

docker-compose -f docker-compose.prod.yml up -d --build

echo ">>> Waiting for health check..."
for i in $(seq 1 24); do
    sleep 5
    STATUS=$(docker inspect --format='{{.State.Health.Status}}' itc_portal_web 2>/dev/null || echo "starting")
    echo "    [$i/24] $STATUS"
    if [ "$STATUS" = "healthy" ]; then
        echo ">>> Healthy!"
        break
    fi
done

PUBLIC_IP=$(get_metadata "public-ipv4")
PUBLIC_IP=${PUBLIC_IP:-check-your-elastic-ip}
echo ""
echo "================================"
echo " ITC Utility Portal is running"
echo " http://${PUBLIC_IP}"
echo " admin / admin123"
echo " tech1 / tech123"
echo "================================"
