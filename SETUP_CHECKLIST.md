# FILMLAB Docker Setup - Checkliste

## ✅ Installation & Setup

- [ ] Docker installiert
  ```bash
  docker --version
  ```

- [ ] Docker Compose installiert
  ```bash
  docker compose version
  ```

- [ ] Repository geclont
  ```bash
  git clone <repo>
  cd spektrafilm
  ```

- [ ] `.env` erstellt
  ```bash
  cp .env.example .env
  ```

- [ ] `FILMLAB_BIND_IP` in `.env` gesetzt
  ```bash
  # Finde deine IP:
  hostname -I
  # Oder im .env setzen:
  FILMLAB_BIND_IP=192.168.1.100
  ```

## 🔍 Validierung

- [ ] Setup validieren
  ```bash
  docker/validate.sh
  ```

- [ ] Docker-Images prüfen
  ```bash
  docker images | grep python:3.13
  ```

## 🚀 Starten

- [ ] Services starten
  ```bash
  docker compose up -d
  # Oder:
  docker/start.sh
  ```

- [ ] Startup-Logs prüfen (1-2 Min Geduld)
  ```bash
  docker compose logs -f spektrafilm
  # Schau nach: "Profil-Katalog", "Renderer bereit"
  ```

- [ ] GUI verfügbar?
  ```bash
  curl http://localhost:8091/healthz
  ```

## 🌐 Zugriff

- [ ] Browser öffnen
  ```
  http://<FILMLAB_BIND_IP>:8091
  ```

- [ ] Film-Profil auswählen (linke Seite)

- [ ] Test durchführen
  - Klick: "Modell" Reiter
  - Klick: "Systemtest einreihen"
  - Warte auf Ergebnis

## 📊 Statusprüfung

- [ ] Container laufen?
  ```bash
  docker compose ps
  # Status: Up
  ```

- [ ] Healthcheck OK?
  ```bash
  docker compose ps
  # GUI & Spektrafilm: healthy
  ```

- [ ] Logs sauber?
  ```bash
  docker compose logs gui | grep -i error
  docker compose logs spektrafilm | grep -i error
  ```

## ⚙️ Konfiguration prüfen

**Wenn Performance-Probleme:**

- [ ] CPU-Kerne anpassen
  ```bash
  # In .env:
  FILMLAB_CPU_THREADS=8
  
  # Neustart:
  docker compose restart spektrafilm
  ```

- [ ] RAM erhöhen
  ```bash
  # In .env:
  FILMLAB_RENDER_MEM=16g
  
  # Neustart:
  docker compose down
  docker compose up -d
  ```

## 🧪 Teste Funktionen

- [ ] Bildupload
  - Ziehe Bild rein oder klick "Bild öffnen"
  - Format: .jpg, .png, .tif, .webp, .arw, .dng

- [ ] Film-Auswahl funktioniert
  - Verschiedene Profile testen

- [ ] Belichtung funktioniert
  - EV slider bewegen

- [ ] Rendering startet
  - "Entwickeln" Button klicken
  - Progress-Bar sichtbar?

- [ ] Ergebnis anschauen
  - PNG-Vorschau erscheint?
  - Metriken angezeigt?

## 🐛 Problembehebung

**Falls Fehler auftreten:**

- [ ] Logs prüfen
  ```bash
  docker compose logs gui
  docker compose logs spektrafilm
  ```

- [ ] Container neustarten
  ```bash
  docker compose restart
  ```

- [ ] Komplettes Neustart
  ```bash
  docker compose down
  docker compose up -d
  ```

- [ ] Image rebuild (wenn Code geändert)
  ```bash
  docker compose build --no-cache
  docker compose up -d
  ```

- [ ] Siehe: `PORTAINER_SETUP.md` → Troubleshooting

## 📝 Für Portainer User

- [ ] Stack in Portainer erstellt

- [ ] Environment Variables gesetzt
  - `FILMLAB_BIND_IP`
  - `FILMLAB_PORT` (optional)
  - `FILMLAB_CPU_THREADS` (optional)
  - `FILMLAB_RENDER_MEM` (optional)

- [ ] Deploy erfolgreich?

- [ ] Live Logs prüfen
  - Stack → Live logs

- [ ] Container Logs prüfen
  - Containers → gui/spektrafilm

## 🎉 Fertig!

Wenn alle Häkchen gesetzt:

```
✅ FILMLAB läuft!
✅ Browser erreichbar
✅ Rendering funktioniert
✅ Ready for Production
```

---

**Nächste Schritte:**
- Lies `FILMLAB_README.md` für Features
- Lies `PORTAINER_SETUP.md` für Admin-Aufgaben
- Lies `docker/README.md` für Entwicklung

**Support:**
- Lokale Probleme? → `docker/validate.sh` laufen
- Portainer Probleme? → `PORTAINER_SETUP.md` → Troubleshooting
- Spektrafilm Bugs? → https://github.com/andreavolpato/spektrafilm/issues

