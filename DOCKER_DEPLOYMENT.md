# 🎬 FILMLAB - Docker & Portainer Deployment

Vollständiges Setup für AURELIS / FILMLAB - eine virtuelle Dunkelkammer mit Spektrafilm-Film-Simulator.

## ⚡ 2-Minuten Quickstart

```bash
# 1. Konfiguration
cp .env.example .env
# Editiere .env → setze FILMLAB_BIND_IP zu deiner IP

# 2. Validierung & Start
docker/validate.sh
docker/start.sh

# 3. Öffne Browser
# http://<DEINE_IP>:8091
```

**Fertig!** Web-Interface sollte in 2-3 Minuten verfügbar sein.

---

## 📚 Dokumentation (Nach Anforderung wählen)

### 👶 Ich bin neu hier - Wo fange ich an?

**Lesekarte:**
1. **[FILMLAB_README.md](FILMLAB_README.md)** (5 min)
   - Was ist FILMLAB? Features? Requirements?
   - **→ Dann weiter zu Step 2**

2. **Lokales Setup?** → Gehe zu "🐳 Lokales Docker" unten
   
   **Oder Portainer?** → Siehe [PORTAINER_QUICK.md](PORTAINER_QUICK.md) (3 min, copy-paste Anleitung)

---

### 🐳 Lokales Docker Deployment

**Für Linux/Mac mit Docker Desktop installiert:**

```bash
# Schritt 1: Vorbereitung
cp .env.example .env

# Schritt 2: IP setzen (Muss angepasst werden!)
# Öffne .env und ändere:
#   FILMLAB_BIND_IP=192.168.1.100
# (Ersetze mit deiner tatsächlichen Host-IP)

# Schritt 3: Validierung
docker/validate.sh

# Schritt 4: Starten
docker/start.sh
# (Oder: docker compose up -d)

# Schritt 5: Browser
# http://<DEINE_IP>:8091
```

**Logs überwachen:**
```bash
docker compose logs -f gui
docker compose logs -f spektrafilm
```

**Status prüfen:**
```bash
docker compose ps
```

---

### 🌐 Portainer GUI Deployment

**Für Web-basiertes Management:**

1. Öffne Portainer Admin-Panel
2. **Stacks** (linkes Menü) → **+ Add Stack**
3. **Name**: `filmlab`
4. **Compose File**: Siehe [PORTAINER_QUICK.md](PORTAINER_QUICK.md)
5. **Environment Variables**:
   ```
   FILMLAB_BIND_IP=192.168.1.100
   FILMLAB_PORT=8091
   FILMLAB_CPU_THREADS=4
   FILMLAB_RENDER_MEM=12g
   ```
6. **Deploy**
7. Warte 2 Min → Browser: `http://BIND_IP:8091`

**Siehe: [PORTAINER_QUICK.md](PORTAINER_QUICK.md)** für detaillierte Copy-Paste Anleitung mit Screenshots.

---

### ⚙️ Konfiguration

Wichtigste Einstellungen in `.env`:

```env
# IP, unter der FILMLAB erreichbar sein soll (erforderlich!)
FILMLAB_BIND_IP=192.168.1.100

# Web Port
FILMLAB_PORT=8091

# CPU Cores für Rendering
FILMLAB_CPU_THREADS=4

# RAM für Renderer  
FILMLAB_RENDER_MEM=12g
```

**Deine IP finden:**
```bash
# Linux/Mac
hostname -I

# Oder prüfe Netzwerk-Interface:
ip addr show
```

---

### 🧪 Testing & Validation

**Setup validieren:**
```bash
docker/validate.sh
```

Prüft:
- ✅ Docker installiert?
- ✅ Alle Dateien vorhanden?
- ✅ .env konfiguriert?
- ✅ Ports verfügbar?
- ✅ Python-Syntax OK?

**Erste Test durchführen:**
1. Browser: `http://BIND_IP:8091`
2. Reiter: **Modell**
3. Button: **Systemtest einreihen**
4. Warte ~1-2 Min auf Ergebnis
5. Sollte Graukeil-Bild zeigen

---

### 🛠️ Troubleshooting

**"FILMLAB_BIND_IP erforderlich"**
```bash
# Prüfe deine IP:
hostname -I

# Setze in .env:
FILMLAB_BIND_IP=192.168.1.100  # Ersetze mit deiner IP
```

**"Renderer startet nicht"**
```bash
# Logs prüfen (Renderer braucht 1-2 Min zum Kompilieren):
docker compose logs spektrafilm

# Warte ab oder starte neu:
docker compose restart spektrafilm
```

**"Kann nicht auf http://localhost:8091 zugreifen"**
- Localhost funktioniert nur wenn IP=127.0.0.1
- Für Remote-Zugriff: Nutze echte IP statt localhost
- Firewall-Port 8091 offen?

**"Port bereits in Verwendung"**
```bash
# Ändere FILMLAB_PORT in .env
FILMLAB_PORT=8092

# Restart
docker compose down && docker compose up -d
```

**Weitere Probleme?** → [PORTAINER_SETUP.md](PORTAINER_SETUP.md) → Troubleshooting-Kapitel

---

### 📊 Monitoring

**Container Status:**
```bash
docker compose ps
```

**Live Logs:**
```bash
# Alle Services
docker compose logs -f

# Nur GUI
docker compose logs -f gui

# Nur Spektrafilm
docker compose logs -f spektrafilm
```

**Health Check:**
```bash
curl http://localhost:8091/healthz
```

---

### 🔄 Befehle

```bash
# Starten
docker compose up -d

# Stoppen
docker compose stop

# Neustart
docker compose restart

# Löschen
docker compose down

# Logs
docker compose logs -f

# Status
docker compose ps

# In Container
docker compose exec gui bash
docker compose exec spektrafilm bash
```

---

## 📁 Dateistruktur

```
docker/
├── Dockerfile.gui           # GUI Container
├── Dockerfile.renderer      # Spektrafilm Renderer
├── gui.py                   # FastAPI Server
├── renderer.py              # Rendering Service
├── shared.py                # Shared Utilities
├── index.html               # Web Frontend
├── validate.sh              # Setup Validation
├── start.sh                 # Auto Startup
└── README.md                # Docker Details

Dokumentation/
├── FILMLAB_README.md        # Feature Overview
├── PORTAINER_QUICK.md       # Portainer Quickstart
├── PORTAINER_SETUP.md       # Portainer Detailed
├── DEPLOYMENT_GUIDE.md      # Admin Guide
├── SETUP_CHECKLIST.md       # Checkliste
├── FILES_OVERVIEW.md        # Dateien Details
└── DOCKER_DEPLOYMENT.md     # Diese Datei

Konfiguration/
├── docker-compose.yml       # Main Stack
├── .env.example             # Konfig Template
└── .env                     # (Deine Konfiguration)
```

---

## 🎯 Nächste Schritte nach Installation

### 1. Erste Verwendung
- Öffne http://BIND_IP:8091
- Wähle Film-Profil (links)
- Teste: Reiter **Modell** → **Systemtest einreihen**

### 2. Bildverarbeitung
- Reiter: **Entwickeln**
- Klick: **Bild öffnen** oder Drag & Drop
- Wähle Film + Papier
- Klick: **Entwickeln**
- Warte auf Ergebnis

### 3. Production Hardening
- Siehe: [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) → Sicherheit
- TLS/HTTPS vorlagern
- Authentifizierung hinzufügen
- Externe Speicherung konfigurieren

---

## 📞 Support & Ressourcen

**Lokale Probleme:**
```bash
docker/validate.sh
```

**Dokumentation:**
- 🐳 Docker Details: [docker/README.md](docker/README.md)
- 🌐 Portainer: [PORTAINER_SETUP.md](PORTAINER_SETUP.md)
- 📋 Admin: [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)
- ✅ Checkliste: [SETUP_CHECKLIST.md](SETUP_CHECKLIST.md)

**Externe Links:**
- Spektrafilm GitHub: https://github.com/andreavolpato/spektrafilm
- Docker Docs: https://docs.docker.com/
- Portainer Docs: https://docs.portainer.io/

---

## 📄 Lizenz

Spektrafilm: Siehe [SPEKTRAFILM_LICENSE.txt](SPEKTRAFILM_LICENSE.txt)

---

**Version**: 1.0
**Status**: Production Ready ✅
**Last Updated**: 2024-12-22

**🚀 Viel Spaß mit FILMLAB!** 🎬

