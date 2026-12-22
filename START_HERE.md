# 🎬 START HERE - FILMLAB Docker Setup

**Willkommen!** Du hast gerade FILMLAB erhalten - ein web-basiertes Film-Simulationstool mit Spektrafilm-Rendering-Engine.

---

## ⚡ 3 Minuten bis zum Laufen

```bash
# 1. Config
cp .env.example .env
# → Editiere .env, setze FILMLAB_BIND_IP zu deiner IP

# 2. Start
docker/validate.sh && docker/start.sh

# 3. Browser
# http://<DEINE_IP>:8091
```

---

## 📖 Wähle deinen Pfad

### 🔰 Ich bin ein Anfänger und möchte schnell starten
1. Lese: [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md) (5 min)
2. Folge: Schritten oben
3. Viel Spaß! 🎉

### 👥 Ich möchte FILMLAB über Portainer deployen
1. Lese: [PORTAINER_QUICK.md](PORTAINER_QUICK.md) (3 min, copy-paste)
2. Öffne dein Portainer Admin-Panel
3. Folge: Der Anleitung
4. Fertig! 🚀

### 🛠️ Ich bin Administrator und brauche Produktion
1. Lese: [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) (15 min)
2. Prüfe: Sicherheit & Performance Sections
3. Configure: .env für deine Umgebung
4. Deploy: Mit Production-Hardening

### 👨‍💻 Ich bin Entwickler und will den Code anpassen
1. Lese: [docker/README.md](docker/README.md) → Entwicklung
2. Editiere: `docker/*.py` oder `docker/*.html`
3. Test: `docker compose build && docker compose up -d`
4. Debug: `docker compose logs -f`

---

## 🎯 Kurz-Übersicht

**Was ist FILMLAB?**
- Virtuelle Dunkelkammer
- Simuliert Negativ-Film, Papier, Scanner
- Web-Interface mit Dark Mode
- Basiert auf Spektrafilm Engine
- Batch-Verarbeitung (bis 12 Bilder)

**Features:**
- 🎬 Film-Profile (Kodak Portra, etc.)
- 📄 Papier-Profile
- 🔍 Scanner-Simulation
- 💾 Job-Queue mit Progress
- 🎨 Belichtungskorrektur (-6 bis +6 EV)

**Tech Stack:**
- FastAPI (Python)
- Docker Compose
- Spektrafilm Engine
- HTML5/CSS3/JavaScript

---

## ⚙️ Anforderungen

**Minimum:**
- 4 GB RAM
- 2 CPU Kerne
- Docker installiert
- 10 GB freier Speicher

**Empfohlen:**
- 16 GB RAM
- 4-8 CPU Kerne
- SSD für schnellere I/O

---

## 🔧 Kritische Konfiguration

Öffne `.env` nach dem Kopieren von `.env.example`:

```env
# Diese IP MUSS gesetzt sein!
# Prüfe mit: hostname -I
FILMLAB_BIND_IP=192.168.1.100

# Optionale Performance-Tuning:
FILMLAB_CPU_THREADS=4         # Mehr = schneller
FILMLAB_RENDER_MEM=12g        # Mehr = schneller für große Bilder
```

---

## 📚 Komplette Dokumentation

| Datei | Größe | Zielgruppe | Lesedauer |
|-------|-------|-----------|-----------|
| **START_HERE.md** | Diese Datei | Alle | 2 min |
| [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md) | 6 KB | Anfänger | 5 min |
| [FILMLAB_README.md](FILMLAB_README.md) | 6.5 KB | Alle | 10 min |
| [PORTAINER_QUICK.md](PORTAINER_QUICK.md) | 5 KB | Portainer-User | 3 min |
| [PORTAINER_SETUP.md](PORTAINER_SETUP.md) | 7.2 KB | Portainer Admin | 20 min |
| [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) | 10 KB | Ops/Admin | 20 min |
| [SETUP_CHECKLIST.md](SETUP_CHECKLIST.md) | 3 KB | Alle | 5 min |
| [docker/README.md](docker/README.md) | 6.3 KB | Entwickler | 15 min |
| [FILES_OVERVIEW.md](FILES_OVERVIEW.md) | 8 KB | Technisch | 10 min |

---

## 🚀 Los geht's!

### Schritt 1: Vorbereitung (1 Min)
```bash
cp .env.example .env
# Öffne .env und ändere FILMLAB_BIND_IP
```

### Schritt 2: IP prüfen (1 Min)
```bash
# Finde deine IP:
hostname -I

# Output sollte etwas wie das sein:
# 192.168.1.100 10.0.0.5

# Nutze die relevante IP und setze in .env
# (Typischerweise die 192.168.x.x oder 10.x.x.x)
```

### Schritt 3: Validierung (1 Min)
```bash
docker/validate.sh
```

### Schritt 4: Starten (Automatisch)
```bash
docker/start.sh
# Oder manuell:
# docker compose up -d
```

### Schritt 5: Öffnen (Sofort)
```
Browser: http://<DEINE_IP>:8091
```

---

## 🧪 Teste dein Setup

Nach dem Start:

1. **Browser öffnen**: `http://<DEINE_IP>:8091`
2. **Reiter**: "Modell" (rechts in der Navigation)
3. **Button**: "Systemtest einreihen"
4. **Warten**: 1-2 Minuten
5. **Resultat**: Ein Graukeil-Bild sollte erscheinen ✓

Wenn Graukeil sichtbar → Alles funktioniert! 🎉

---

## 🛠️ Erste Schritte nach Installation

### Image hochladen
1. Reiter: "Entwickeln"
2. Klick: "Bild öffnen" oder Drag & Drop
3. Unterstützte Formate: .jpg, .png, .tif, .arw, .dng, .webp

### Film auswählen
1. Links: Verschiedene Film-Profile
2. Standard: Kodak Portra 400
3. Belichtung: EV Slider (-6 bis +6)

### Rendering starten
1. Setze Film + Papier
2. Klick: "Entwickeln"
3. Warte: Progress wird angezeigt
4. Resultat: PNG Vorschau nach ~10-30 Sekunden

---

## ❓ Häufige Fragen

**Q: Welche IP soll ich in FILMLAB_BIND_IP setzen?**
A: Deine lokale Netzwerk-IP (192.168.x.x oder 10.x.x.x), nicht localhost!

**Q: Wie lange lädt es beim ersten Start?**
A: 1-2 Minuten (Docker-Build, Spektrafilm-Kompile)

**Q: Kann ich es über das Internet nutzen?**
A: Ja, aber setze TLS/HTTPS voraus (nginx/caddy). Siehe Docs.

**Q: Wo speichern sich die Ergebnisse?**
A: Im Docker Volume `/exchange`, wird gelöscht wenn Container neu startet

**Q: Kann ich Portainer nutzen?**
A: Ja! Siehe [PORTAINER_QUICK.md](PORTAINER_QUICK.md)

**Q: Performance zu langsam?**
A: Erhöhe `FILMLAB_CPU_THREADS` und `FILMLAB_RENDER_MEM` in `.env`

---

## 🆘 Wenn es nicht funktioniert

```bash
# 1. Validierung
docker/validate.sh

# 2. Logs prüfen
docker compose logs -f

# 3. Container neustarten
docker compose restart

# 4. Alles neu starten
docker compose down && docker compose up -d

# 5. Weitere Hilfe
# Lese: PORTAINER_SETUP.md → Troubleshooting
```

---

## ✨ Nächste Level

Nach erfolgreichem Start:

**Exploration:**
- Probiere verschiedene Film-Profile
- Experimentiere mit Belichtungskorrekturen
- Schau im "Kennlinienlabor" die Dichtekurven an

**Production-Einsatz:**
- Siehe [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) für Sicherheit
- Addiere TLS/HTTPS
- Setze externe Speicherung auf

**Automatisierung:**
- Nutz die REST API (`/api/jobs`, `/api/catalog`, etc.)
- Batch-Verarbeitung mit `curl`
- Integration in deine Workflows

---

## 📞 Support

**Lokale Probleme:**
```bash
docker/validate.sh
```

**Ausführliche Docs:**
- Für Features: [FILMLAB_README.md](FILMLAB_README.md)
- Für Docker: [docker/README.md](docker/README.md)
- Für Portainer: [PORTAINER_SETUP.md](PORTAINER_SETUP.md)
- Für Admin: [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)

**Externe Ressourcen:**
- Spektrafilm Issues: https://github.com/andreavolpato/spektrafilm
- Docker Docs: https://docs.docker.com/
- Portainer Docs: https://docs.portainer.io/

---

## 🎉 Du bist bereit!

```
✅ Setup-Datei vorbereitet
✅ Dokumentation gelesen
✅ IP konfiguriert
✅ Validierung bestanden
✅ Docker läuft
✅ FILMLAB erreichbar

Ready for Action! 🚀
```

**Nächster Schritt:**
Folge den Schritten oben und starte FILMLAB!

---

**Viel Spaß mit FILMLAB!** 🎬✨

Fragen? → Siehe relevante Dokumentation oben
Problem? → Laufe `docker/validate.sh`

