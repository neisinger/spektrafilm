#!/bin/bash

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.."

echo "🎬 FILMLAB Docker Stack Starter"
echo "==============================="
echo

# Validierung
if [ ! -f ".env" ]; then
    echo "⚠ .env nicht gefunden, erstelle aus .env.example..."
    cp .env.example .env
    echo "✓ .env erstellt"
    echo
    echo "⚠ WICHTIG: Setze FILMLAB_BIND_IP in .env auf deine Host-IP!"
    echo "   Beispiel: FILMLAB_BIND_IP=192.168.1.100"
    exit 1
fi

# Prüfe FILMLAB_BIND_IP
BIND_IP=$(grep "^FILMLAB_BIND_IP=" .env 2>/dev/null | cut -d= -f2 | xargs)
if [ -z "$BIND_IP" ] || [ "$BIND_IP" = "192.168.1.100" ]; then
    echo "✗ FILMLAB_BIND_IP nicht gesetzt oder ist placeholder!"
    echo
    echo "Setze in .env:"
    echo "  FILMLAB_BIND_IP=<DEINE_HOST_IP>"
    echo
    echo "Deine verfügbaren IPs:"
    hostname -I 2>/dev/null || (echo "  Prüfe mit: ip addr show" && exit 1)
    exit 1
fi

PORT=$(grep "^FILMLAB_PORT=" .env 2>/dev/null | cut -d= -f2 | xargs)
PORT=${PORT:-8091}

echo "✓ Konfiguration:"
echo "  Bind IP: $BIND_IP"
echo "  Port: $PORT"
echo

# Prüfe ob Services laufen
if docker compose ps 2>/dev/null | grep -q "Up"; then
    echo "⚠ Services laufen bereits!"
    echo
    echo "Optionen:"
    echo "  1) Logs anschauen:    docker compose logs -f"
    echo "  2) Status prüfen:     docker compose ps"
    echo "  3) Neustarten:        docker compose restart"
    echo "  4) Stoppen:           docker compose down"
    echo
    exit 0
fi

echo "🚀 Starten..."
docker compose up -d

echo "✓ Services starten..."
echo

# Warte kurz auf erste Log-Zeichen
sleep 2

echo "📋 Logs (Drücke Ctrl+C zum Beenden):"
echo "=====================================__"
docker compose logs -f --tail=50

