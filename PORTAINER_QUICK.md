# FILMLAB - Portainer Stack Quick Deploy

Diese Datei enthält alles, was du in Portainer copy-pastern brauchst.

## Schritt 1: Stack erstellen in Portainer

1. Öffne Portainer → **Stacks** (links Menü)
2. Klick auf **+ Add Stack**
3. Name: `filmlab`
4. Build Method: **Docker Compose**

## Schritt 2: Compose-Datei einfügen

Kopiere folgenden Text in das **Editor**-Feld:

```yaml
version: "3.8"

services:
  gui:
    build:
      context: .
      dockerfile: ./docker/Dockerfile.gui
    init: true
    restart: unless-stopped
    cap_drop:
      - ALL
    security_opt:
      - "no-new-privileges:true"
    read_only: true
    tmpfs:
      - /tmp:size=32m,mode=1777
    mem_limit: 512m
    ports:
      - "${FILMLAB_BIND_IP}:${FILMLAB_PORT:-8091}:8000"
    environment:
      PYTHONDONTWRITEBYTECODE: "1"
      PYTHONUNBUFFERED: "1"
      FILMLAB_ALLOWED_HOSTS: "${FILMLAB_ALLOWED_HOSTS:-}"
      TMPDIR: /exchange/upload-tmp
    command:
      - python
      - "-m"
      - "uvicorn"
      - "gui:app"
      - "--host"
      - "0.0.0.0"
      - "--port"
      - "8000"
      - "--no-proxy-headers"
      - "--limit-concurrency"
      - "24"
    volumes:
      - exchange:/exchange
      - ./docker/shared.py:/app/shared.py:ro
      - ./docker/gui.py:/app/gui.py:ro
      - ./docker/index.html:/app/index.html:ro
    healthcheck:
      test:
        - CMD
        - python
        - "-c"
        - "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/healthz',timeout=3).close()"
      interval: 20s
      timeout: 5s
      retries: 3
    depends_on:
      spektrafilm:
        condition: service_started

  spektrafilm:
    build:
      context: .
      dockerfile: ./docker/Dockerfile.renderer
    init: true
    restart: unless-stopped
    network_mode: none
    cap_drop:
      - ALL
    security_opt:
      - "no-new-privileges:true"
    read_only: true
    tmpfs:
      - /tmp:size=128m,mode=1777
    mem_limit: "${FILMLAB_RENDER_MEM:-12g}"
    environment:
      NUMBA_NUM_THREADS: "${FILMLAB_CPU_THREADS:-4}"
      OMP_NUM_THREADS: "${FILMLAB_CPU_THREADS:-4}"
      OPENBLAS_NUM_THREADS: "1"
      NUMBA_CACHE_DIR: /exchange/numba
      MPLCONFIGDIR: /tmp/matplotlib
      XDG_CACHE_HOME: /tmp
      ENGINE_REF: "${ENGINE_REF:-500bc429b7e93450ef228305c319dc03d8e185d1}"
    command:
      - python
      - /app/renderer.py
    volumes:
      - exchange:/exchange
      - ./docker/shared.py:/app/shared.py:ro
      - ./docker/renderer.py:/app/renderer.py:ro

volumes:
  exchange:
    driver: local

networks:
  default:
    name: filmlab-network
    driver: bridge
```

## Schritt 3: Environment Variables setzen

Klick auf **Scroll down** (oder suche nach Environment variables section) und setze:

| Variable | Wert | Beispiel | Nötig |
|---|---|---|---|
| `FILMLAB_BIND_IP` | Deine Docker-Host LAN-IP | `192.168.1.100` | ⭐ JA |
| `FILMLAB_PORT` | Web-Access Port | `8091` | Optional |
| `FILMLAB_CPU_THREADS` | CPU-Kerne | `4` oder `8` | Optional |
| `FILMLAB_RENDER_MEM` | RAM für Renderer | `12g` oder `16g` | Optional |
| `FILMLAB_ALLOWED_HOSTS` | CORS-Hosts (leer=local) | (leer lassen) | Optional |

## Schritt 4: Deploy

1. Klick **Deploy the stack**
2. Warte 1-2 Minuten für Build & Startup
3. Status prüfen: **Containers** tab

## Schritt 5: Zugriff

Öffne Browser:
```
http://<FILMLAB_BIND_IP>:8091
```

Beispiel: `http://192.168.1.100:8091`

## Meine IP finden

### Windows (PowerShell):
```powershell
ipconfig
# Suche "IPv4 Address" unter deinem aktiven Netzwerk
```

### Linux/Mac:
```bash
hostname -I
# oder
ifconfig | grep "inet "
```

### In Docker Container:
```bash
docker exec filmlab-gui hostname -I
```

## Fehlerbehebung in Portainer

### "Build Error: lstat /data/compose/*/docker: no such file or directory"
**Root Cause:** Dockerfile-Pfade waren nicht explizit relativ zum Build-Kontext.

**Lösung:** 
- Stelle sicher, dass deine `docker-compose.yml` folgende Einträge hat:
  ```yaml
  gui:
    build:
      context: .
      dockerfile: ./docker/Dockerfile.gui
  
  spektrafilm:
    build:
      context: .
      dockerfile: ./docker/Dockerfile.renderer
  ```
- Wichtig: `./docker/` statt `docker/` als Präfix verwenden
- Stack **neu deployen** (alte Version löschen und neu erstellen)

### "Port bereits in Verwendung"
1. Stack → filmlab → Logs
2. Wenn Port-Fehler: Ändere `FILMLAB_PORT` zu `8092` oder höher
3. Redeploy

### "Renderer startet nicht"
1. Containers → spektrafilm → Logs
2. Typisch: 1-2 Minuten beim ersten Mal (Download & Kompile)
3. Warte ab oder starte Container neu

### "Cannot connect to host"
1. Prüfe `FILMLAB_BIND_IP` ist korrekt
2. Teste: `ping <FILMLAB_BIND_IP>`
3. Prüfe Firewall (Port 8091 offen?)

## Tipps & Tricks

**Logs live beobachten:**
- Stack → filmlab → Live logs
- Oder: Container → gui/spektrafilm → Logs

**Container neustarten:**
- Containers → gui/spektrafilm → Restart-Knopf

**RAM/CPU begrenzen (Low-Power Systeme):**
- Stack → filmlab → Edit
- Variables: 
  - `FILMLAB_CPU_THREADS=2`
  - `FILMLAB_RENDER_MEM=4g`

**Volumes prüfen:**
- Volumes → exchange
- Shows Größe und Nutzung

## Status-Prüfung

Healthcheck in Portainer:
- **Status: Healthy** ✓ → Alles OK
- **Status: Unhealthy** → GUI-Problem, Logs prüfen
- **Status: Restarting** → Crashed, Logs prüfen

## Nächste Schritte

1. ✓ Stack deployed
2. ✓ Öffne http://<IP>:8091
3. ✓ Wähle Film-Profil (links)
4. ✓ Ziehe Bild rein oder klick "Bild öffnen"
5. ✓ Klick "Entwickeln"
6. ✓ Warte auf Ergebnis (Progress-Bar oben)

---

**Probleme?** Siehe: `PORTAINER_SETUP.md` im Repo für ausführliche Doku

