#!/bin/bash

set -e

echo "🔍 FILMLAB Docker Setup Validierung"
echo "=================================="
echo

# 1. Prüfe Docker
echo "✓ Docker verfügbar?"
if ! command -v docker &> /dev/null; then
    echo "✗ Docker nicht gefunden. Installiere Docker zuerst."
    exit 1
fi
docker --version

# 2. Prüfe Docker Compose
echo
echo "✓ Docker Compose verfügbar?"
if ! docker compose version &> /dev/null; then
    echo "✗ Docker Compose nicht gefunden."
    exit 1
fi
docker compose version

# 3. Prüfe notwendige Dateien
echo
echo "✓ Notwendige Dateien vorhanden?"
files=(
    "docker-compose.yml"
    "docker/Dockerfile.gui"
    "docker/Dockerfile.renderer"
    "docker/shared.py"
    "docker/gui.py"
    "docker/renderer.py"
    "docker/index.html"
    ".env.example"
)

for file in "${files[@]}"; do
    if [ ! -f "$file" ]; then
        echo "✗ Fehlend: $file"
        exit 1
    fi
    echo "  ✓ $file"
done

# 4. Prüfe .env
echo
echo "✓ .env Konfiguration?"
if [ ! -f ".env" ]; then
    echo "⚠ .env nicht gefunden. Kopiere von .env.example:"
    cp .env.example .env
    echo "  → .env erstellt"
    echo
    echo "⚠ WICHTIG: Setze FILMLAB_BIND_IP in .env!"
    echo "  Beispiel:"
    echo "    FILMLAB_BIND_IP=192.168.1.100"
    exit 1
fi

# Validiere FILMLAB_BIND_IP
if ! grep -q "FILMLAB_BIND_IP=" .env; then
    echo "✗ FILMLAB_BIND_IP nicht in .env definiert!"
    exit 1
fi

BIND_IP=$(grep "^FILMLAB_BIND_IP=" .env | cut -d= -f2)
if [ -z "$BIND_IP" ] || [ "$BIND_IP" = "192.168.1.100" ]; then
    echo "⚠ FILMLAB_BIND_IP ist nicht gesetzt oder default!"
    echo "  Aktuelle Netzwerk-IPs:"
    hostname -I || ifconfig 2>/dev/null || ip addr show 2>/dev/null | grep "inet "
    echo
    echo "  Setze FILMLAB_BIND_IP in .env auf deine Host-IP"
    exit 1
fi

echo "  ✓ FILMLAB_BIND_IP = $BIND_IP"

# 5. Prüfe Python-Syntax
echo
echo "✓ Python-Dateien valide?"
for pyfile in docker/shared.py docker/gui.py docker/renderer.py; do
    if ! python3 -m py_compile "$pyfile" 2>/dev/null; then
        echo "✗ Syntax-Fehler in $pyfile"
        python3 -m py_compile "$pyfile"
        exit 1
    fi
    echo "  ✓ $pyfile"
done

# 6. Prüfe HTML
echo
echo "✓ HTML-Datei valide?"
if ! grep -q "<!doctype html>" docker/index.html; then
    echo "✗ index.html ist keine valide HTML-Datei"
    exit 1
fi
echo "  ✓ docker/index.html"

# 7. Prüfe YAML Syntax
echo
echo "✓ docker-compose.yml Syntax?"
if ! docker compose config > /dev/null 2>&1; then
    echo "✗ YAML Syntax-Fehler in docker-compose.yml"
    docker compose config
    exit 1
fi
echo "  ✓ docker-compose.yml"

# 8. Prüfe RAM/CPU Konfiguration
echo
echo "✓ Performance-Konfiguration?"
CPU=$(grep "FILMLAB_CPU_THREADS" .env | cut -d= -f2)
MEM=$(grep "FILMLAB_RENDER_MEM" .env | cut -d= -f2)
PORT=$(grep "FILMLAB_PORT" .env | cut -d= -f2)

echo "  CPU Threads: ${CPU:-default (4)}"
echo "  Renderer RAM: ${MEM:-default (12g)}"
echo "  Web Port: ${PORT:-default (8091)}"

# 9. Prüfe Verfügbarkeit der Ports
echo
echo "✓ Ports verfügbar?"
PORT=${PORT:-8091}
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "⚠ Port $PORT ist bereits in Verwendung!"
    echo "  Setze anderen Port in .env: FILMLAB_PORT=8092"
    echo "  Oder stoppe den Service:"
    echo "    lsof -ti:$PORT | xargs kill -9"
else
    echo "  ✓ Port $PORT verfügbar"
fi

# 10. Prüfe Docker Daemon
echo
echo "✓ Docker Daemon läuft?"
if ! docker info > /dev/null 2>&1; then
    echo "✗ Docker Daemon nicht erreichbar"
    exit 1
fi
echo "  ✓ Docker erreichbar"

# Summary
echo
echo "=================================="
echo "✅ Alle Checks erfolgreich!"
echo "=================================="
echo
echo "🚀 Nächste Schritte:"
echo
echo "1. Starte die Services:"
echo "   docker compose up -d"
echo
echo "2. Warte auf Startup (1-2 Minuten):"
echo "   docker compose logs -f"
echo
echo "3. Öffne im Browser:"
echo "   http://$BIND_IP:${PORT:-8091}"
echo
echo "4. Prüfe Status:"
echo "   docker compose ps"
echo
