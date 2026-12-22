# FILMLAB - Spektrafilm Web-Tool mit Docker & Portainer

✨ Ein modernes, web-basiertes Tool zur Simulation von Filmfotografie mit professioneller Spektrafilm-Rendering-Engine.

## 🎯 Was ist FILMLAB?

FILMLAB ist eine virtuelle Dunkelkammer, die fotografische Prozesse simuliert:

- 🎬 **Film-Negativ-Simulation**: Virtuelles Negativfilm-Verhalten
- 📄 **Papier-Simulation**: Verschiedene Papierprofile (Kodak Portra, etc.)
- 🔍 **Scanner-Simulation**: Digitalisierung mit spektralen Eigenschaften
- 💾 **Batch-Verarbeitung**: Bis zu 12 Bilder gleichzeitig
- 🎨 **Interaktive Steuerung**: Belichtungskorrektur, Film/Papier-Profile

**Basiert auf**: [Spektrafilm](https://github.com/andreavolpato/spektrafilm) von Andrea Volpato

## 📦 Lieferumfang

```
✓ docker-compose.yml       - Komplette Stack-Definition
✓ Dockerfile.gui           - FastAPI Web-Interface
✓ Dockerfile.renderer      - Spektrafilm Render-Engine
✓ gui.py                   - REST API & Server
✓ renderer.py              - Rendering-Service
✓ index.html               - Modernes Web-Frontend
✓ shared.py                - IPC & Utilities
✓ .env.example             - Konfigurationsvorlage
✓ PORTAINER_SETUP.md       - Portainer-Anleitung
✓ PORTAINER_QUICK.md       - Schnellstart
✓ docker/validate.sh       - Setup-Validierung
✓ docker/start.sh          - Automated Startup
```

## 🚀 Schnellstart (5 Minuten)

### Option 1: Lokale Docker Compose (Linux/Mac)

```bash
# 1. Konfiguration
cp .env.example .env
# Editiere .env, setze FILMLAB_BIND_IP zu deiner IP

# 2. Validierung
docker/validate.sh

# 3. Starten
docker compose up -d

# 4. Öffne im Browser
# http://<DEINE_IP>:8091
```

### Option 2: Portainer Web-UI

1. Öffne Portainer → **Stacks** → **+ Add Stack**
2. Name: `filmlab`
3. Kopiere Inhalt von `docker-compose.yml` in Editor
4. Environment Variables setzen:
   - `FILMLAB_BIND_IP` = deine Host-IP
   - `FILMLAB_PORT` = 8091
5. **Deploy**

Siehe `PORTAINER_QUICK.md` für Screenshots & Details.

## 🏗️ Architektur

```
┌────────────────────────────────────────┐
│         Web Browser                    │
│    http://HOST:8091                    │
└──────────────┬─────────────────────────┘
               │ HTTP/REST
        ┌──────▼─────────┐
        │      GUI       │
        │   FastAPI      │
        │  Port 8000     │
        └──────┬─────────┘
               │ /exchange (tmpfs)
        ┌──────▼──────────────────┐
        │   Spektrafilm Renderer  │
        │    Film-Simulator       │
        │  (network: none)        │
        └───────────────────────────┘
```

## 📊 Konfiguration

Wichtigste Einstellungen in `.env`:

```bash
# Bindung an Host-IP (erforderlich!)
FILMLAB_BIND_IP=192.168.1.100

# Web-Port
FILMLAB_PORT=8091

# CPU-Kerne für Rendering
FILMLAB_CPU_THREADS=4

# RAM für Render-Engine
FILMLAB_RENDER_MEM=12g

# Spektrafilm GitHub-Referenz
ENGINE_REF=500bc429b7e93450ef228305c319dc03d8e185d1
```

## 🎨 Web-Interface Features

### 📸 Entwickeln (Reiter 1)
- **Film-Archiv**: Wähle aus verfügbaren Filmprofile
- **Bildupload**: Drag & Drop oder Datei-Öffner
- **Papier-Auswahl**: Verschiedene Papierprofile
- **Belichtung**: -6 bis +6 EV Korrektur
- **Ausgabemode**: 
  - Vorschau (1200px PNG)
  - Vollauflösung (16-Bit TIFF)
- **Job-Queue**: Warteschlange mit Fortschrittsanzeige

**Unterstützte Eingaben**: .arw, .dng, .jpg, .png, .tif, .webp

### 🔬 Kennlinienlabor (Reiter 2)
- Read-only Dichtekurven
- Profil-Eigenschaften
- Interaktive Visualisierung

### 📐 Modell (Reiter 3)
- Simulationslogik-Dokumentation
- Systemtest (Graukeil-Synthese)
- Performance-Metriken

## 💻 Ressourcen

**Minimum**:
- CPU: 2 Cores
- RAM: 6 GB (3 GUI + 3 Renderer)
- Storage: 2 GB (Images)

**Empfohlen**:
- CPU: 4-8 Cores
- RAM: 16+ GB
- Storage: 10 GB

**Performance-Tipps**:
- Mehr CPU Threads = schnelleres Rendering
- Größere RAM = schnellere Verarbeitung großer Bilder
- SSD empfohlen für schnellere Datei-I/O

## 🔒 Sicherheit

✅ **Standard-Sicherung:**
- CAP_DROP: ALL (beide Container)
- read-only: true (read-only filesystem)
- no-new-privileges: true
- Non-root user (10001:10001)
- Spektrafilm läuft offline (network_mode: none)
- Healthcheck mit HTTP-Polling

⚠️ **Für Produktion zusätzlich:**
- TLS/HTTPS vorlagern (nginx/caddy)
- Authentifizierung hinzufügen
- Externe Speicherung (NFS/S3)
- Logs centralisieren
- Regelmäßige Backups

## 🐳 Docker

**Images:**
- `python:3.13-slim-bookworm` (Base)
- Größe: ~300-400 MB total

**Volumes:**
- `exchange` (tmpfs, 20 GB): Shared Job Storage

**Netzwerk:**
- `filmlab-network` (Bridge)
- GUI: Extern erreichbar
- Renderer: Isoliert (network_mode: none)

## 📚 Dokumentation

- **PORTAINER_SETUP.md** - Ausführliche Portainer-Anleitung (7 KB)
- **PORTAINER_QUICK.md** - Schnellstart mit Schritt-für-Schritt (5 KB)
- **docker/README.md** - Docker-Referenz & Entwicklung
- **docker/validate.sh** - Setup-Validierung
- **docker/start.sh** - Automated Startup

## 🛠️ Commands

```bash
# Status
docker compose ps
docker compose logs -f

# Starten
docker compose up -d

# Stoppen
docker compose stop

# Neustart
docker compose restart

# Löschen
docker compose down

# Volume aufräumen
docker compose down -v

# Rebuild
docker compose build --no-cache
docker compose up -d
```

## 🐛 Häufige Probleme

| Problem | Lösung |
|---------|--------|
| `FILMLAB_BIND_IP` nicht gesetzt | `cp .env.example .env` und IP setzen |
| Renderer startet nicht | Warte 2 Min (Kompile), Logs prüfen |
| "Warte auf Renderer" | Renderer braucht Zeit zum Starten |
| Port bereits verwendet | Setze anderen `FILMLAB_PORT` in .env |
| Browser kann nicht zugreifen | Prüfe Firewall, Ping IP testen |
| Out of Memory | Reduziere `FILMLAB_RENDER_MEM` oder Cores |

Siehe `PORTAINER_SETUP.md` → Troubleshooting für ausführliche Lösungen.

## 🌐 API-Referenz

```bash
# Health Check
curl http://localhost:8091/healthz

# Jobs erstellen
curl -X POST http://localhost:8091/api/jobs \
  -F "images=@photo.jpg" \
  -F "film=kodak_portra_400" \
  -F "paper=kodak_portra_endura" \
  -F "ev=0" \
  -F "mode=vorschau"

# Job Status
curl http://localhost:8091/api/jobs/<id>

# Job Katalog
curl http://localhost:8091/api/catalog
```

## 📄 Lizenz

Spektrafilm: Siehe `SPEKTRAFILM_LICENSE.txt`
FILMLAB Docker Stack: MIT-kompatibel

## 🤝 Beitragen

Verbesserungsvorschläge, Bug Reports, PRs willkommen!

**Kontakt:**
- Spektrafilm Issues: https://github.com/andreavolpato/spektrafilm
- Docker Docs: https://docs.docker.com/

---

**Version**: 1.0
**Last Updated**: 2024-12-22
**Maintainer**: AURELIS / FILMLAB
