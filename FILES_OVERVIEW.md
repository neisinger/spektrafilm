# FILMLAB - Dateistruktur & Übersicht

## 📁 Neue Dateien für Docker & Portainer

```
spektrafilm/
│
├── 📋 Konfiguration
│   ├── .env.example              ← Kopiere zu .env und editiere!
│   ├── docker-compose.yml        ← Main Docker Stack
│   └── docker-compose.portainer.yml (Alternative)
│
├── 🐳 Docker Module
│   └── docker/
│       ├── Dockerfile.gui        ← GUI Container-Image
│       ├── Dockerfile.renderer   ← Spektrafilm Renderer
│       ├── gui.py                ← FastAPI Web-Server
│       ├── renderer.py           ← Rendering-Service
│       ├── shared.py             ← IPC & Utilities
│       ├── index.html            ← Web Frontend
│       ├── README.md             ← Docker Details
│       ├── validate.sh           ← Setup-Validierung
│       ├── start.sh              ← Automated Startup
│       └── [Größe: ~40 KB insgesamt]
│
├── 📚 Dokumentation
│   ├── FILMLAB_README.md         ← Feature-Übersicht (6 KB)
│   ├── PORTAINER_SETUP.md        ← Ausführliche Anleitung (7 KB)
│   ├── PORTAINER_QUICK.md        ← Schnellstart (5 KB)
│   ├── DEPLOYMENT_GUIDE.md       ← Admin-Guide (10 KB)
│   ├── SETUP_CHECKLIST.md        ← Checkliste
│   └── FILES_OVERVIEW.md         ← Diese Datei
│
└── [Bestehende Dateien unverändert]
    ├── src/
    ├── tests/
    ├── pyproject.toml
    ├── README.md (original)
    └── ...
```

## 📖 Dokumentations-Leitfaden

### Für Anfänger: Schnellstart
```
1. Lies: FILMLAB_README.md
   → Was ist FILMLAB? Features? Quickstart?

2. Liest .env.example
   → Welche Konfigurationen sind wichtig?

3. Liest SETUP_CHECKLIST.md
   → Schritt-für-Schritt durcharbeiten

4. Starten mit:
   docker/validate.sh
   docker/start.sh
```

### Für Portainer-User
```
1. Lies: PORTAINER_QUICK.md
   → Copy-Paste Anleitung für Portainer UI

2. Falls Probleme:
   PORTAINER_SETUP.md → Troubleshooting-Section

3. Für Admin-Tasks:
   DEPLOYMENT_GUIDE.md → Monitoring/Wartung
```

### Für Administratoren
```
1. Lies: DEPLOYMENT_GUIDE.md
   → Deployment-Optionen & Konfiguration

2. Lies: docker/README.md
   → Docker-Technical Details

3. Für Updates/Maintenance:
   DEPLOYMENT_GUIDE.md → Maintenance-Section
```

### Für Entwickler
```
1. Lies: docker/README.md → Entwicklung
   → Wie bearbeite ich die Module?

2. Editiere:
   - docker/gui.py
   - docker/renderer.py
   - docker/index.html
   - docker/*.py

3. Test:
   docker compose build
   docker compose up -d
   docker compose logs -f
```

## 📄 Datei-Details

### 🎯 `.env.example`
- **Zweck**: Konfigurationsvorlage
- **Aktion**: `cp .env.example .env` und editieren
- **Wichtig**: `FILMLAB_BIND_IP` setzen!
- **Größe**: ~1.3 KB

### 🐳 `docker-compose.yml`
- **Zweck**: Main Stack Definition
- **Format**: YAML Docker Compose v3.8
- **Services**: gui, spektrafilm
- **Volumes**: exchange (tmpfs, 20 GB)
- **Größe**: ~2.9 KB

### 📦 `docker/Dockerfile.gui`
- **Base**: python:3.13-slim-bookworm
- **Dependencies**: FastAPI, Uvicorn, Python-Multipart
- **Port**: 8000 (intern)
- **User**: 10001:10001 (non-root)
- **Größe**: ~343 Bytes

### 📦 `docker/Dockerfile.renderer`
- **Base**: python:3.13-slim-bookworm
- **Engine**: Spektrafilm (von GitHub)
- **Dependencies**: scipy, numpy, scikit-image, etc.
- **Network**: none (isoliert)
- **Größe**: ~1.4 KB

### 🐍 `docker/gui.py`
- **Framework**: FastAPI
- **Endpoints**: /api/jobs, /api/catalog, /healthz
- **Features**: File upload, Job queue, Job status
- **Language**: Python
- **Größe**: ~6.7 KB

### 🐍 `docker/renderer.py`
- **Function**: Background renderer service
- **Input**: Job queue in /exchange
- **Output**: PNG (preview) + TIFF (full)
- **Engine**: Spektrafilm simulator
- **Größe**: ~12 KB

### 🐍 `docker/shared.py`
- **Purpose**: IPC utilities
- **Functions**: read/write JSON, online check, job records
- **Storage**: /exchange (shared volume)
- **Größe**: ~933 Bytes

### 🌐 `docker/index.html`
- **Frontend**: Dark mode HTML/CSS/JavaScript
- **Features**: Image gallery, Film/Paper select, EV slider
- **API Integration**: Fetch to /api/
- **Größe**: ~14 KB

### 📚 Dokumentation

| Datei | Größe | Zielgruppe | Lesedauer |
|-------|-------|-----------|-----------|
| FILMLAB_README.md | 6.5 KB | Alle | 5-10 min |
| PORTAINER_QUICK.md | 5 KB | Anfänger | 3-5 min |
| PORTAINER_SETUP.md | 7.2 KB | Portainer-User | 15-20 min |
| DEPLOYMENT_GUIDE.md | 10 KB | Admin/DevOps | 15-20 min |
| docker/README.md | 6.3 KB | Dev/Admin | 10-15 min |
| SETUP_CHECKLIST.md | 3 KB | Anfänger | 5 min |

## 🔄 Workflow nach Install

### Für lokales Deployment

```bash
# 1. Vorbereitung (5 Min)
cp .env.example .env
# Editiere .env → FILMLAB_BIND_IP setzen
# Editiere .env → FILMLAB_CPU_THREADS / RAM anpassen

# 2. Validierung (1 Min)
docker/validate.sh

# 3. Starten (1-2 Min)
docker compose up -d

# 4. Warten (2-3 Min für Build/Startup)
docker compose logs -f spektrafilm

# 5. Zugriff (Sofort)
# Browser: http://<FILMLAB_BIND_IP>:8091
```

### Für Portainer

```
1. Öffne Portainer Admin-Panel
2. Stacks → + Add Stack
3. Name: filmlab
4. Kopiere docker-compose.yml Inhalt
5. Setze Environment Variables
6. Deploy
7. Warte 2-3 Min
8. Öffne http://<FILMLAB_BIND_IP>:8091
```

## 🔗 Verweise zwischen Dokumenten

### FILMLAB_README.md referenziert:
- PORTAINER_SETUP.md (für Portainer)
- PORTAINER_QUICK.md (Schnellstart)
- docker/README.md (Technical)

### PORTAINER_QUICK.md referenziert:
- PORTAINER_SETUP.md (Troubleshooting)
- .env.example (Konfiguration)

### PORTAINER_SETUP.md referenziert:
- .env.example (Konfiguration)
- docker/README.md (Technical)

### DEPLOYMENT_GUIDE.md referenziert:
- .env.example (Konfiguration)
- docker-compose.yml (Stack)
- docker/README.md (Technical)

### docker/README.md referenziert:
- docker/validate.sh (Validation)
- Alle *.py Dateien (Code-Details)

## 🗂️ Gitignore-Updates

Folgende Einträge hinzugefügt:
```
.env                    # Sensible Konfiguration
docker-compose.override.yml
.dockerignore.local
portainer-stack-*.json
docker-volumes/
```

## 📊 Statistik

**Neue Dateien**: ~18 Dateien
**Neue Größe**: ~65 KB insgesamt
  - Docker Module: ~40 KB
  - Dokumentation: ~25 KB
  - Konfiguration: Minimal

**Bestehende Dateien**: Unverändert
**Breaking Changes**: Keine

## ✨ Features der Implementierung

✅ **Production-Ready**
- Sicherheit: CAP_DROP, non-root, read-only
- Health checks implementiert
- Proper exit handling

✅ **Dokumentation**
- Anfänger: 3-4 Dokumente für Quickstart
- Profis: Technical Guides für Admin/Dev
- Checklisten für Validation

✅ **Flexibilität**
- Lokales Docker Compose
- Portainer GUI Management
- Docker Swarm Support

✅ **Performance**
- CPU/RAM konfigurierbar
- Layer Caching optimiert
- Shared Storage für IPC

✅ **Wartung**
- Validierungs-Script
- Start-Script
- Update-Guides

## 🚀 Nächste Schritte

1. **Lese**: FILMLAB_README.md oder PORTAINER_QUICK.md (je nach Setup)
2. **Kopiere**: `.env.example` zu `.env`
3. **Setze**: `FILMLAB_BIND_IP` in `.env`
4. **Starte**: `docker/start.sh` oder Portainer
5. **Teste**: Öffne http://HOST:8091 im Browser

---

**Fertig!** Alle Dateien sind bereit zum Deployment. 🎉

