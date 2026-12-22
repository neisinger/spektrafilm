# FILMLAB - Deployment-Guide

Vollständiger Guide zum Deployen von FILMLAB mit Spektrafilm via Docker & Portainer.

## 📦 Was wird deployed?

```
AURELIS / FILMLAB
├── GUI Service (FastAPI)
│   ├── REST API
│   ├── HTML/JS Web-Interface
│   └── Port: 8091 (extern)
│
├── Spektrafilm Renderer
│   ├── Film-Simulator
│   ├── Offline (kein Internet)
│   └── CPU/RAM begrenzt
│
└── Shared Storage
    └── Job Queue & Profile Catalog
```

## 🎯 Deployment-Optionen

### Option 1: Lokales Docker Compose (Einfach)

**Voraussetzungen:**
- Docker Desktop oder Docker Engine + Docker Compose
- 10 GB freier Speicher
- 16+ GB RAM empfohlen

**Steps:**

```bash
# 1. Repository clone
git clone https://github.com/neisinger/spektrafilm.git
cd spektrafilm

# 2. .env vorbereiten
cp .env.example .env

# 3. FILMLAB_BIND_IP setzen (deine Host-IP!)
# Prüfe: hostname -I
# Dann editiere .env

# 4. Validierung
docker/validate.sh

# 5. Starten
docker compose up -d

# 6. Zugriff
# Browser: http://<DEINE_IP>:8091
```

**Logs überwachen:**
```bash
docker compose logs -f gui
docker compose logs -f spektrafilm
```

### Option 2: Portainer (GUI Management)

**Voraussetzungen:**
- Portainer CE läuft (auf Docker Host)
- Zugriff auf Portainer Admin-Panel
- 10 GB freier Speicher

**Steps:**

1. **Stack vorbereiten**
   ```bash
   cd spektrafilm
   cp .env.example .env
   # Editiere .env → FILMLAB_BIND_IP setzen
   ```

2. **In Portainer öffnen**
   - Login zu Portainer
   - Navigate: **Environments** → Dein Docker Host
   - **Stacks** (linkes Menü)
   - **+ Add Stack**

3. **Stack konfigurieren**
   - **Name**: `filmlab`
   - **Build Method**: `Docker Compose`
   - **Copy**: `docker-compose.yml` Inhalt in Editor
   - **Scroll down** → Environment Variables

4. **Environment Variables setzen**
   
   ```
   FILMLAB_BIND_IP=192.168.1.100
   FILMLAB_PORT=8091
   FILMLAB_CPU_THREADS=4
   FILMLAB_RENDER_MEM=12g
   ENGINE_REF=500bc429b7e93450ef228305c319dc03d8e185d1
   ```

5. **Deploy**
   - Klick: **Deploy the stack**
   - Warte: ~2 Minuten
   - Status: Alle Container → "Running"

6. **Zugriff**
   - Browser: `http://<FILMLAB_BIND_IP>:8091`

**Im Portainer Monitoring:**
- **Stacks** → `filmlab` → Live logs
- **Containers** → `gui`/`spektrafilm` → Logs/Stats

### Option 3: Docker Swarm (Cluster)

**Für Multi-Node Deployment:**

```bash
# 1. Swarm initialisieren (Manager)
docker swarm init

# 2. Stack deployen
docker stack deploy -c docker-compose.yml filmlab

# 3. Status
docker stack ps filmlab
docker service logs filmlab_gui
```

## 🔧 Konfiguration

### Essenzielle Einstellungen

**FILMLAB_BIND_IP** (erforderlich!)
```
Die IP-Adresse, unter der FILMLAB erreichbar sein soll.
Beispiele:
  127.0.0.1    - Nur lokal
  192.168.1.100 - Lokales Netzwerk
  0.0.0.0       - Alle Interfaces (nicht empfohlen)
```

**FILMLAB_PORT** (optional)
```
HTTP Port (default: 8091)
Kann geändert werden, wenn Port bereits belegt ist.
```

**FILMLAB_CPU_THREADS** (optional)
```
CPU-Kerne für Rendering (default: 4)
  Regeln:
  - Schwache Hardware (2 Cores): 1-2
  - Standard (4 Cores): 2-3
  - Stark (8 Cores): 4-6
  - Sehr stark (16+ Cores): 8+
```

**FILMLAB_RENDER_MEM** (optional)
```
RAM für Renderer (default: 12g)
  Regeln:
  - 8 GB total RAM   → 4g
  - 16 GB total RAM  → 12g
  - 32 GB total RAM  → 28g
```

### Advanced Optionen

```env
# Spektrafilm Engine Version
ENGINE_REF=500bc429b7e93450ef228305c319dc03d8e185d1

# CORS Hosts (für externe APIs)
FILMLAB_ALLOWED_HOSTS=example.com,api.example.com

# Standard Film-Profil
DEFAULT_FILM=kodak_portra_400

# Standard Papier-Profil
DEFAULT_PAPER=kodak_portra_endura
```

## 🚀 Post-Deployment

### 1. Status-Checks

```bash
# Container laufen?
docker compose ps
# oder Portainer: Stacks → filmlab → Containers

# Healthcheck OK?
curl http://localhost:8091/healthz
# Response: {"renderer": true, "version": "...", "engine": "..."}

# Logs sauber?
docker compose logs gui | grep -i error
```

### 2. Erste Tests

1. Browser öffnen: `http://<FILMLAB_BIND_IP>:8091`
2. Reiter: **Modell** → Button: **Systemtest einreihen**
3. Warte auf Ergebnis (1-2 Minuten)
4. Ergebnis-Bild sollte ein Graukeil sein

### 3. Upload-Test

1. Reiter: **Entwickeln**
2. Klick: **Bild öffnen** oder Drag & Drop
3. Wähle Film-Profil
4. Klick: **Entwickeln**
5. Progress-Bar sollte sichtbar sein
6. Nach ~10-30 Sek: Resultat-PNG

## 📊 Monitoring

### Docker Compose

```bash
# Real-time Logs
docker compose logs -f

# Nur GUI
docker compose logs -f gui

# Nur Spektrafilm
docker compose logs -f spektrafilm

# Letzte 100 Zeilen
docker compose logs --tail=100

# Mit Timestamps
docker compose logs --timestamps
```

### Portainer

1. **Stack Logs**
   - Stacks → `filmlab` → **Live logs**

2. **Container Stats**
   - Containers → `gui` → **Stats**
   - Containers → `spektrafilm` → **Stats**

3. **Volume Usage**
   - Volumes → `exchange` → Size/Usage

4. **Network**
   - Networks → `filmlab-network` → Connected containers

## 🛠️ Wartung

### Regelmäßige Tasks

**Täglich:**
- Logs prüfen auf Fehler
- Performance überwachen

**Wöchentlich:**
- Alte Jobs aufräumen
- Speichernutzung prüfen

**Monatlich:**
- Dependencies updaten (Spektrafilm)
- Security Updates prüfen

### Updates

**Neue Spektrafilm Version:**

```bash
# In .env:
ENGINE_REF=NEUE_SHA_HIER

# Rebuild & Restart:
docker compose build --no-cache spektrafilm
docker compose up -d spektrafilm
```

**Python Dependencies:**

```bash
# In Dockerfile.renderer/gui ändern
# Dann:
docker compose build --no-cache
docker compose up -d
```

### Problembehebung

| Problem | Lösung |
|---------|--------|
| Services starten nicht | `docker compose logs` prüfen |
| "Warte auf Renderer" | Warte 2-3 Min, Logs prüfen |
| Out of Memory | RAM in .env erhöhen |
| Port bereits belegt | FILMLAB_PORT in .env ändern |
| Langsames Rendering | FILMLAB_CPU_THREADS reduzieren oder Speicher |

**Debug-Commands:**

```bash
# Container neustarten
docker compose restart

# Komplettes Neustart
docker compose down
docker compose up -d

# Logs mit full details
docker compose logs --no-log-prefix

# In Container gehen
docker compose exec gui /bin/bash
docker compose exec spektrafilm /bin/bash

# Volume-Inhalt prüfen
docker compose exec gui ls -la /exchange/
```

## 🔒 Sicherheit

### Deployment-Sicherung

✅ **Bereits implementiert:**
- CAP_DROP: ALL (beide Container)
- read-only: true (read-only filesystem)
- no-new-privileges: true
- Non-root user (10001:10001)
- Spektrafilm: Offline (network_mode: none)
- Healthcheck mit HTTP-Polling

✍️ **Für Production zusätzlich empfohlen:**

```yaml
# TLS/HTTPS vorlagern (nginx/caddy)
# Authentifizierung hinzufügen
# Rate limiting
# Logs zentralisieren
# Regelmäßige Backups
# Monitoring/Alerting
```

### Netzwerk-Sicherung

```bash
# Firewall: Nur Port 8091 offen
ufw allow 8091

# Falls nicht nötig, noch restriktiver:
ufw allow from 192.168.1.0/24 to any port 8091
```

### Volumes sichern

Für Persistenz der Jobs:

```yaml
# In docker-compose.yml: NFS
volumes:
  exchange:
    driver: local
    driver_opts:
      type: nfs
      o: addr=192.168.1.1,vers=4,soft,timeo=180,bg,tcp,rw
      device: ":/export/filmlab"
```

## 📈 Performance-Tuning

### CPU-Optimierung

```bash
# Prüfe verfügbare Cores
nproc

# Setze in .env
FILMLAB_CPU_THREADS=$(($(nproc) - 2))  # Alle Cores außer 2 für OS
```

### RAM-Optimierung

```bash
# Prüfe verfügbaren RAM
free -h

# Berechnung für .env
FILMLAB_RENDER_MEM=$(($(free -h | grep Mem | awk '{print $2}' | sed 's/G//') - 4))g
```

### Storage-Optimierung

```bash
# Prüfe Speicher
df -h

# Exchange Volume Größe anpassen in docker-compose.yml:
tmpfs:
  - /tmp:size=20g,mode=1777  # oder 50g, 100g, etc.
```

## 📚 Weitere Ressourcen

- **FILMLAB_README.md** - Feature Overview
- **PORTAINER_SETUP.md** - Ausführliche Portainer-Doku
- **PORTAINER_QUICK.md** - Schnellstart
- **SETUP_CHECKLIST.md** - Checkliste
- **docker/README.md** - Docker Details
- **docker/validate.sh** - Setup-Validierung

## 🤝 Support

**Lokale Probleme:**
```bash
docker/validate.sh
```

**Spektrafilm Issues:**
https://github.com/andreavolpato/spektrafilm/issues

**Docker Docs:**
https://docs.docker.com/

---

**Version**: 1.0
**Last Updated**: 2024-12-22
**Status**: Production Ready

