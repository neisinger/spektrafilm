# FILMLAB Docker Setup

Produktionsreife Docker-Compose-Konfiguration für AURELIS / FILMLAB mit Spektrafilm-Rendering.

## 📁 Dateistruktur

```
docker/
├── Dockerfile.gui           # GUI Container (FastAPI)
├── Dockerfile.renderer      # Renderer Container (Spektrafilm)
├── shared.py               # Gemeinsame Utilities (IPC)
├── gui.py                  # FastAPI Anwendung
├── renderer.py             # Rendering-Service
└── index.html              # Web-Frontend

.env.example                # Konfigurationsvorlage
docker-compose.yml          # Docker Compose Manifest
docker-compose.portainer.yml # Alternative Portainer-Version

PORTAINER_SETUP.md          # Vollständige Portainer-Anleitung
PORTAINER_QUICK.md          # Schnellstart für Portainer
```

## 🚀 Schnellstart

### 1. Konfiguration
```bash
cp .env.example .env
# Editiere .env und setze FILMLAB_BIND_IP zu deiner Host-IP
```

### 2. Starten
```bash
docker compose up -d
```

### 3. Zugriff
```
http://<FILMLAB_BIND_IP>:8091
```

## 🏗️ Architektur

### Services

**gui** - Web-Interface
- FastAPI REST API
- HTML/JS Frontend
- Port: 8000 (intern) → 8091 (extern)
- RAM: 512 MB
- Security: CAP_DROP ALL, read-only

**spektrafilm** - Render-Engine
- Spektrafilm Simulator
- Film-Negativ Simulation
- Papier & Scanner Simulation
- Offline (network_mode: none)
- RAM: Konfigurierbar (default: 12 GB)
- Security: CAP_DROP ALL, read-only

### Volumes

**exchange**
- Shared Storage für IPC
- Job Queue
- Profile Catalog
- tmpfs (flüchtig, aber schnell)

## ⚙️ Konfiguration

Siehe `.env.example` für alle Optionen:

```bash
# Netzwerk (erforderlich!)
FILMLAB_BIND_IP=192.168.1.100

# Web-Server
FILMLAB_PORT=8091
FILMLAB_ALLOWED_HOSTS=

# Performance
FILMLAB_CPU_THREADS=4        # CPU-Kerne
FILMLAB_RENDER_MEM=12g       # RAM für Renderer

# Engine
ENGINE_REF=500bc429b7e93450ef228305c319dc03d8e185d1
```

## 🔍 Monitoring

```bash
# Status aller Services
docker compose ps

# Logs anschauen
docker compose logs -f gui
docker compose logs -f spektrafilm

# Einzelnen Service neustarten
docker compose restart gui
```

## 🛠️ Entwicklung

### Änderungen an den Docker-Modulen

```bash
# Nach Änderungen an Dockerfile oder Code:
docker compose build --no-cache

# Services neu starten
docker compose up -d
```

### Lokale Module editieren

Die Python-Module werden von `./docker/` geladen:
- `docker/shared.py` → `/app/shared.py`
- `docker/gui.py` → `/app/gui.py`
- `docker/renderer.py` → `/app/renderer.py`
- `docker/index.html` → `/app/index.html`

Änderungen werden sofort sichtbar (Falls nicht: Container neu starten)

## 🐛 Debugging

### GUI-Fehler
```bash
docker exec filmlab-gui python -c "from gui import app; print(app)"
```

### Renderer-Fehler
```bash
docker exec filmlab-spektrafilm python /app/renderer.py
```

### Volume-Inhalt prüfen
```bash
docker compose exec gui ls -la /exchange/
```

## 📊 Performance-Tipps

### Für schwache Hardware (< 8 GB RAM)
```env
FILMLAB_CPU_THREADS=2
FILMLAB_RENDER_MEM=4g
```

### Für starke Hardware (> 16 GB RAM)
```env
FILMLAB_CPU_THREADS=8
FILMLAB_RENDER_MEM=28g
```

### Speicher-Optimierung
- Exchange Volume ist tmpfs (RAM-basiert)
- Für Persistenz: NFS/External Storage nutzen
- Siehe `docker-compose.yml` Kommentare für NFS-Beispiel

## 🔒 Sicherheit

✅ Container-Sicherheitsmaßnahmen:
- CAP_DROP: ALL (beide Container)
- read-only: true (read-only filesystem)
- no-new-privileges: true
- Non-root user (10001:10001)
- Network isolation (Spektrafilm: network_mode=none)

⚠️ Bei Produktion zusätzlich:
- TLS/HTTPS vorlagern (nginx/caddy)
- Authentifizierung hinzufügen
- Externe Speicherung nutzen
- Logs centralisieren

## 🚢 Portainer Integration

Für Deployment via Portainer:
1. Siehe `PORTAINER_QUICK.md` für Schritt-für-Schritt
2. Oder `PORTAINER_SETUP.md` für ausführliche Doku

**Kurzversion:**
- Stack name: `filmlab`
- Compose file: Diese docker-compose.yml
- Env vars: FILMLAB_BIND_IP, FILMLAB_PORT, etc.

## 📚 API

### Health Check
```bash
curl http://localhost:8091/healthz
```

### Job erstellen
```bash
curl -X POST http://localhost:8091/api/jobs \
  -F "images=@photo.jpg" \
  -F "film=kodak_portra_400" \
  -F "paper=kodak_portra_endura" \
  -F "ev=0" \
  -F "mode=vorschau"
```

### Job Status
```bash
curl http://localhost:8091/api/jobs/<id>
```

Siehe `gui.py` für vollständige API-Dokumentation.

## 🐳 Dockerfile-Details

### Dockerfile.gui
- Python 3.13 slim
- FastAPI + Uvicorn
- 343 Bytes base image

### Dockerfile.renderer
- Python 3.13 slim
- Spektrafilm Engine
- Dependencies für numerische Berechnungen
- ~1.5 KB nach Layer-Optimization

## ⚡ Build-Performance

Beim ersten Build:
1. Base Python Image: ~200 MB
2. GUI Dependencies: ~50 MB
3. Spektrafilm Engine: Download + Kompile (2-5 Min)
4. Total: ~300-400 MB

Nachfolgende Builds:
- Layer-Caching: ~30 Sekunden

## 🔄 Updates

### Spektrafilm Engine
```bash
# Neue Engine-Version in .env
ENGINE_REF=NEUE_SHA

# Neu bauen
docker compose build --no-cache spektrafilm
docker compose up -d spektrafilm
```

### Python-Dependencies
```bash
# In Dockerfile.renderer/Dockerfile.gui ändern
# Neu bauen
docker compose build --no-cache
docker compose up -d
```

## 📝 Logs

Standard Docker Logs:
```bash
# Alle Services
docker compose logs

# Tail -f (Follow)
docker compose logs -f

# Nur GUI
docker compose logs gui

# Letzter 100 Zeilen
docker compose logs --tail=100
```

## 🌐 Netzwerk

```
Host Browser
     ↓
FILMLAB_BIND_IP:FILMLAB_PORT (8091)
     ↓
gui:8000 (FastAPI)
     ↓
/exchange (tmpfs, shared)
     ↓
spektrafilm (offline, network_mode: none)
```

Externe Services: Keine (beide Container isoliert)

## ♻️ Cleanup

```bash
# Services stoppen
docker compose down

# Volumes löschen (vorsicht!)
docker compose down -v

# Images entfernen
docker compose down --rmi all

# Komplettes Cleanup
docker system prune -a
```

## 🤝 Contributing

Änderungen an den Docker-Modulen:
1. Editiere `docker/*.py` oder `docker/*.html`
2. Test: `docker compose build && docker compose up -d`
3. Commit und Push

## 📞 Support

- **Portainer Issues**: PORTAINER_SETUP.md → Troubleshooting
- **Spektrafilm Issues**: https://github.com/andreavolpato/spektrafilm
- **Docker Issues**: https://docs.docker.com/

## 📄 Lizenz

Siehe SPEKTRAFILM_LICENSE.txt

---

**Version**: 1.0
**Last Updated**: 2024
**Maintainer**: AURELIS / FILMLAB
