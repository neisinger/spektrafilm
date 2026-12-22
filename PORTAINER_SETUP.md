# AURELIS / FILMLAB - Spektrafilm über Portainer deployen

Vollständiges Setup für eine sichere, skalierbare Film-Simulationsplattform.

## Quickstart

### 1. Voraussetzungen
- **Docker & Docker Compose** installiert
- **Portainer** läuft (optional, aber empfohlen)
- **Netzwerk-IP bekannt**: Die konkrete LAN-IP des Docker-Hosts (nicht `localhost`)

### 2. Konfiguration (.env)

Kopiere `.env.example` zu `.env` und passe an:

```bash
cp .env.example .env
```

**Kritische Variablen:**
- `FILMLAB_BIND_IP`: **MUSS gesetzt sein!** Beispiel: `192.168.1.100`
- `FILMLAB_PORT`: Web-Port (default: 8091)
- `FILMLAB_CPU_THREADS`: CPU-Kerne für Rendering (default: 4)
- `FILMLAB_RENDER_MEM`: RAM für Renderer (default: 12g)

**Beispiel .env:**
```
FILMLAB_BIND_IP=192.168.1.100
FILMLAB_PORT=8091
FILMLAB_CPU_THREADS=8
FILMLAB_RENDER_MEM=16g
FILMLAB_ALLOWED_HOSTS=
ENGINE_REF=500bc429b7e93450ef228305c319dc03d8e185d1
```

### 3. Stack starten

#### Option A: Docker Compose (lokal)
```bash
docker compose up -d
docker compose logs -f gui
```

#### Option B: Portainer (GUI)
1. In Portainer: **Stacks** → **+ Add Stack**
2. **Stack name**: `filmlab`
3. **Build method**: `Upload`
4. **Compose file**: Wähle `/docker-compose.yml` (diese Datei)
5. **Environment variables**: Setze folgende:
   - `FILMLAB_BIND_IP`: deine LAN-IP
   - `FILMLAB_PORT`: 8091 (oder dein Port)
   - `FILMLAB_CPU_THREADS`: deine CPU-Kerne
   - `FILMLAB_RENDER_MEM`: verfügbarer RAM
6. **Deploy**

### 4. Zugriff

Nach ~1-2 Minuten Startup:
```
http://<FILMLAB_BIND_IP>:8091
```

Beispiel: `http://192.168.1.100:8091`

## Architektur

```
┌─────────────────────────────────────┐
│   Web Browser                       │
│   http://HOST:8091                  │
└────────────────┬────────────────────┘
                 │
        ┌────────▼─────────┐
        │      GUI         │
        │   FastAPI        │
        │  Port: 8000      │
        └────────┬─────────┘
                 │ (IPC via /exchange)
        ┌────────▼──────────────┐
        │    Spektrafilm       │
        │   Renderer Engine    │
        │  (network: none)     │
        └──────────────────────┘
```

**Komponenten:**

1. **GUI** (`gui` service)
   - FastAPI Web-Server
   - REST API: `/api/jobs`, `/api/catalog`, `/healthz`
   - HTML/JS Frontend mit Dark Mode
   - Datei-Upload (max. 12 pro Auftrag)
   - Security: CAP_DROP ALL, read-only fs

2. **Spektrafilm** (`spektrafilm` service)
   - Film-Simulationsengine
   - Negativ → Papier → Scan
   - Spektrale Farbberechnung
   - Offline (network_mode: none)
   - CPU/RAM begrenzt

3. **Exchange Volume** (`/exchange`)
   - Shared Storage zwischen GUI und Renderer
   - Job Queue: `/exchange/jobs/<id>/`
   - Katalog: `/exchange/catalog.json`
   - Pulse-Datei: `/exchange/renderer.pulse`

## Ressourcen & Performance

### CPU
- **MIN**: 2 Threads
- **RECOMMENDED**: 4-8 Threads
- **Performance**: Linear mit FILMLAB_CPU_THREADS

```bash
# Prüfe verfügbare Cores
nproc

# Setze in .env
FILMLAB_CPU_THREADS=8
```

### RAM
- **GUI**: 512 MB (fest)
- **Renderer**: FILMLAB_RENDER_MEM (default: 12 GB)
- **System**: +2-3 GB für OS

```bash
# Beispiele
4 GB   total → FILMLAB_RENDER_MEM=1g
8 GB   total → FILMLAB_RENDER_MEM=4g
16 GB  total → FILMLAB_RENDER_MEM=12g
32 GB  total → FILMLAB_RENDER_MEM=28g
```

### Storage
- **Exchange Volume**: tmpfs 20 GB (im RAM)
  - Schnell, aber ephemeral
- **Build Cache**: ~2-3 GB (Docker images)
- **Outputs**: PNG (vorschau) + TIFF (voll)

## Features

### 🎬 Entwickeln (Reiter 1)
- Bilderarchiv mit Filmprofile
- Drag & Drop / Datei-Öffner
- Belichtungskorrektur (-6 bis +6 EV)
- Ausgabemodi: Vorschau (1200px) oder Vollauflösung (16-Bit TIFF)
- Job-Queue mit Fortschrittsanzeige

**Unterstützte Formate:**
- Input: .arw, .dng, .jpg, .png, .tif, .webp
- Output: .png (Vorschau), .tiff (16-Bit RGB)

### 🔬 Kennlinienlabor (Reiter 2)
- Read-only Ansicht der Filmprofile
- Dichtekurven: Positiv (D) über log-Belichtung
- Profile aus spektrafilm-Paket

### 📐 Modell (Reiter 3)
- Dokumentation der Simulationslogik
- Systemtest: Graukeil-Synthese mit Kontrast-Validierung

## Sicherheit

✓ CAP_DROP: ALL (beide Container)
✓ read-only: true (kein Schreiben außer /tmp)
✓ no-new-privileges: true
✓ Spektrafilm: network_mode=none (offline)
✓ User: 10001:10001 (non-root)
✓ Healthcheck: HTTP Polling

**Ports:**
- Nur GUI lauscht: `FILMLAB_BIND_IP:FILMLAB_PORT:8000`
- Spektrafilm: offline (network_mode: none)
- Interne Kommunikation: Shared Volume

## Troubleshooting

### "Konkrete LAN-IP des Docker-Hosts setzen"
```bash
# Prüfe deine IP
ip addr show
# oder
hostname -I

# Setze in .env:
FILMLAB_BIND_IP=192.168.1.100
```

### Renderer startet nicht
```bash
docker compose logs spektrafilm
# → Prüfe spektrafilm-spezifische Fehler
```

### "Warte auf Renderer"
- Renderer braucht 1-2 Min. zum Kompilieren
- `docker compose logs spektrafilm` prüfen
- Profil-Download kann langsam sein

### Out of Memory
```bash
# Erhöhe RAM-Limit oder reduziere Cores
FILMLAB_RENDER_MEM=8g
FILMLAB_CPU_THREADS=4
```

### Browser kann nicht zugreifen
```bash
# Teste Konnektivität
ping 192.168.1.100
curl http://192.168.1.100:8091/healthz

# Prüfe Firewall
# Öffne FILMLAB_PORT wenn nötig
```

## Wartung

### Status prüfen
```bash
docker compose ps
docker compose logs gui
docker compose logs spektrafilm
```

### Neustart
```bash
docker compose restart
```

### Volume aufräumen
```bash
# Job-Verzeichnis leeren (braucht GUI-Zugriff)
docker compose down
docker volume rm spektrafilm_exchange  # Vorsicht: löscht alle Jobs
docker compose up -d
```

### Update Spektrafilm-Version
Ändern in `.env`:
```bash
ENGINE_REF=NEUE_GITHUB_SHA
```

Neu bauen:
```bash
docker compose build --no-cache spektrafilm
docker compose up -d spektrafilm
```

## Produktion (Persistent Storage)

Für persistente Job-Speicherung (z.B. NFS):

```yaml
volumes:
  exchange:
    driver: local
    driver_opts:
      type: nfs
      o: addr=192.168.1.1,vers=4,soft,timeo=180,bg,tcp,rw
      device: ":/export/filmlab"
```

## API-Referenz

### REST Endpoints (von GUI)

**Gesundheitsprüfung:**
```
GET /healthz
→ {"renderer": true/false, "version": "...", "engine": "..."}
```

**Jobs erstellen:**
```
POST /api/jobs
Content-Type: multipart/form-data
- images: file[] (max 12)
- film: string (film_id)
- paper: string (paper_id)
- ev: number (-6 to +6)
- mode: "vorschau" | "voll"

→ {"id": "uuid", "created": "iso8601"}
```

**Job Status:**
```
GET /api/jobs/<id>
→ {
  "id": "...",
  "state": "wartet" | "läuft" | "fertig" | "fehler",
  "progress": {"stage": "...", "fraction": 0.5},
  "result": {
    "images": [
      {
        "name": "...",
        "width": 3840,
        "height": 2560,
        "seconds": 12.5,
        "peak_mib": 2048,
        "tiff": true
      }
    ],
    "film": "kodak_portra_400",
    "paper": "kodak_portra_endura"
  }
}
```

**Ausgang (Asset):**
```
GET /api/jobs/<id>/asset/<index>.png
GET /api/jobs/<id>/asset/<index>.tiff
```

## Links

- **Spektrafilm GitHub**: https://github.com/andreavolpato/spektrafilm
- **Docker Docs**: https://docs.docker.com/
- **Portainer Docs**: https://docs.portainer.io/

---

**Autor**: AURELIS / FILMLAB
**Version**: 1.0
**Lizenz**: Siehe SPEKTRAFILM_LICENSE.txt
