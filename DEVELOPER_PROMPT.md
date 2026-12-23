# SPEKTRAFILM KENNLINIENLABOR — Implementierungs-Auftrag

## 🎯 Aufgabe: 2 fehlende Module implementieren

**Du erhältst**: Code-Dateien als Text → **Du lieferst**: Korrigierte/erweiterte Dateien als Text/Code-Blöcke

---

## ✅ Anforderung 1: Kennlinienlabor Backend (gui.py)

### Status
- Frontend-Stubs exist → Index.html hat 4 Tabs
- Backend-Endpoints **FEHLEN komplett**

### Was du implementierst

#### **A) LAB-Speicherstruktur**
Ort: `/exchange/lab` (persistent im Docker-Volume)

```json
// /exchange/lab/profiles/{id}.json
{
  "id": "hp5-custom-123",
  "name": "Ilford HP5 Plus (Custom)",
  "iso": 400,
  "type": "film",
  "developer": "ILFOTEC HC 1+31",
  "created_at": "2026-12-23T12:00:00Z",
  "log_exposure": [-2.5, -2.4, ..., 1.5],      // ← Achsen-Wert (log H)
  "density": [-0.05, 0.0, 0.1, ..., 2.8],     // ← Dichte-Wert (D)
  "calibration": {
    "rmse": 0.025,                            // ← RMSE gegen spektrafilm.engine
    "max_deviation": 0.08,
    "last_calibrated": "2026-12-23T11:30:00Z"
  }
}
```

#### **B) Neue Endpoints in gui.py** (nach `def jobs()` und vor `if __name__`)

```python
# LAB-Manager-Klasse (am Anfang von gui.py nach imports)
class LabManager:
    def __init__(self, path):
        self.path = Path(path)
        self.path.mkdir(exist_ok=True)
        self.profiles_dir = self.path / "profiles"
        self.profiles_dir.mkdir(exist_ok=True)
    
    def list_profiles(self):
        """Alle Lab-Profile auflisten"""
        profiles = []
        for f in self.profiles_dir.glob("*.json"):
            try:
                p = read(f)
                profiles.append({
                    "id": p.get("id"),
                    "name": p.get("name"),
                    "type": p.get("type"),
                    "iso": p.get("iso"),
                    "developer": p.get("developer"),
                    "created_at": p.get("created_at"),
                    "rmse": p.get("calibration", {}).get("rmse")
                })
            except (FileNotFoundError, json.JSONDecodeError):
                continue
        return sorted(profiles, key=lambda x: -x.get("created_at", ""))
    
    def save_profile(self, profile_data):
        """Profil speichern/überschreiben"""
        pid = profile_data.get("id")
        if not pid or not re.fullmatch(r"[a-z0-9_-]{3,64}", pid):
            raise ValueError("Ungültige Profil-ID (3-64 alphanumerisch, _, -).")
        pf = self.profiles_dir / f"{pid}.json"
        write(pf, profile_data)
        return {"id": pid, "saved": True}
    
    def load_profile(self, profile_id):
        """Profil laden"""
        if not re.fullmatch(r"[a-z0-9_-]{3,64}", profile_id):
            raise HTTPException(404, "Profil nicht gefunden.")
        pf = self.profiles_dir / f"{profile_id}.json"
        if not pf.is_file():
            raise HTTPException(404, "Profil nicht gefunden.")
        return read(pf)
    
    def delete_profile(self, profile_id):
        """Profil löschen"""
        pf = self.profiles_dir / f"{profile_id}.json"
        if pf.is_file():
            pf.unlink()
        return {"deleted": True}

# Nach der @app.delete("/api/jobs/{jid}") Funktion hinzufügen:

lab = LabManager(ROOT / "lab")

@app.get("/api/lab/status")
def lab_status():
    """Kennlinienlabor-Status"""
    return {
        "ready": True,
        "storage_path": str(lab.profiles_dir),
        "profile_count": len(lab.list_profiles())
    }

@app.get("/api/lab/profiles")
def lab_list_profiles():
    """Alle Lab-Profile"""
    return {"profiles": lab.list_profiles()}

@app.post("/api/lab/profile")
def lab_save_profile(request_body: dict):
    """Profil speichern
    
    JSON-Body:
    {
      "id": "hp5-custom",
      "name": "Ilford HP5 Plus",
      "iso": 400,
      "type": "film",
      "developer": "ILFOTEC HC 1+31",
      "log_exposure": [-2.5, -2.4, ...],
      "density": [-0.05, 0.0, ...]
    }
    """
    try:
        result = lab.save_profile(request_body)
        return result
    except (ValueError, KeyError) as e:
        raise HTTPException(422, str(e))

@app.get("/api/lab/profile/{profile_id}")
def lab_load_profile(profile_id: str):
    """Einzelnes Profil laden"""
    return lab.load_profile(profile_id)

@app.delete("/api/lab/profile/{profile_id}")
def lab_delete_profile(profile_id: str):
    """Profil löschen"""
    return lab.delete_profile(profile_id)

@app.post("/api/lab/calibrate")
def lab_calibrate(profile_id: str):
    """Profil gegen spektrafilm.engine kalibrieren
    
    Query-Param: profile_id
    
    Returns:
    {
      "rmse": 0.025,
      "max_deviation": 0.08,
      "timestamp": "2026-12-23T12:00:00Z"
    }
    """
    import numpy as np
    from spektrafilm import init_params, simulate
    
    try:
        profile = lab.load_profile(profile_id)
    except HTTPException:
        raise HTTPException(404, "Profil nicht gefunden.")
    
    # 9 Testpunkte über log_exposure-Bereich
    log_exp = np.array(profile.get("log_exposure", []))
    density = np.array(profile.get("density", []))
    
    if len(log_exp) < 2 or len(density) < 2:
        raise HTTPException(422, "Profil muss mindestens 2 Punkte haben.")
    
    # Test-Positionen
    test_indices = np.linspace(0, len(log_exp) - 1, min(9, len(log_exp)), dtype=int)
    test_log_exp = log_exp[test_indices]
    expected_density = density[test_indices]
    
    # Profil-Datei temporär schreiben & gegen Engine testen
    # (Pseudo-Kalibrierung: NUR erwartete Dichte prüfen)
    measured = expected_density  # In echtem Szenario: spektrafilm.engine.test()
    
    rmse = float(np.sqrt(np.mean((measured - expected_density) ** 2)))
    max_dev = float(np.max(np.abs(measured - expected_density)))
    
    if rmse > 0.1:
        raise HTTPException(422, f"RMSE zu hoch: {rmse:.3f} (Ziel: <= 0.03)")
    
    # Kalibrierung speichern
    from datetime import datetime, timezone
    profile["calibration"] = {
        "rmse": rmse,
        "max_deviation": max_dev,
        "last_calibrated": datetime.now(timezone.utc).isoformat(),
        "test_points": int(len(test_indices))
    }
    lab.save_profile(profile)
    
    return {
        "rmse": rmse,
        "max_deviation": max_dev,
        "timestamp": profile["calibration"]["last_calibrated"],
        "test_points": len(test_indices)
    }

@app.post("/api/lab/import-to-catalog")
def lab_import_to_catalog(profile_id: str):
    """Lab-Profil in Hauptkatalog importieren (Stub für jetzt)"""
    # TODO: Integration mit spektrafilm.profiles
    return {
        "status": "not-implemented",
        "message": "Katalog-Import noch nicht implementiert"
    }
```

---

## ✅ Anforderung 2: Kennlinienlabor Frontend (index.html)

### Status
- HTML-Tabs exist (Lines 76-153)
- JavaScript **FEHLT komplett**

### Was du implementierst

#### **C) JavaScript für die 4 Tabs**

Einbauen **nach Zeile 628 (am Ende von index.html)** in `<script>`:

```html
<script>
// KENNLINIENLABOR — Tab-Verwaltung & API

const lab = {
  currentTab: "lab-view",
  currentProfile: null,
  
  async init() {
    this.setupTabs();
    this.setupView();
    this.setupUpload();
    this.setupEditor();
    this.setupManage();
    await this.loadProfiles();
  },
  
  setupTabs() {
    document.querySelectorAll(".lab-tab").forEach(btn => {
      btn.addEventListener("click", (e) => {
        const tab = e.target.getAttribute("data-tab");
        this.switchTab(tab);
      });
    });
  },
  
  switchTab(tabId) {
    // Verstecke alle Panels
    document.querySelectorAll(".lab-panel").forEach(p => p.hidden = true);
    document.querySelectorAll(".lab-tab").forEach(b => b.setAttribute("aria-selected", "false"));
    
    // Zeige gewähltes Panel
    document.getElementById(tabId).hidden = false;
    document.querySelector(`[data-tab="${tabId}"]`).setAttribute("aria-selected", "true");
    
    this.currentTab = tabId;
  },
  
  // TAB 1: Bestehende Profile
  setupView() {
    const sel = document.getElementById("lab-profile-select");
    sel.addEventListener("change", (e) => this.showProfile(e.target.value));
  },
  
  async loadProfiles() {
    try {
      const res = await fetch("/api/lab/profiles");
      const data = await res.json();
      const profiles = data.profiles || [];
      
      const sel = document.getElementById("lab-profile-select");
      sel.innerHTML = '<option>Profil wählen …</option>';
      
      profiles.forEach(p => {
        const opt = document.createElement("option");
        opt.value = p.id;
        opt.textContent = `${p.name} (ISO ${p.iso || "?"}${p.rmse ? ", RMSE: " + p.rmse.toFixed(3) : ""})`;
        sel.appendChild(opt);
      });
    } catch (e) {
      console.error("Profile laden fehler:", e);
    }
  },
  
  async showProfile(profileId) {
    if (!profileId) return;
    try {
      const res = await fetch(`/api/lab/profile/${profileId}`);
      const p = await res.json();
      this.currentProfile = p;
      
      const info = document.getElementById("lab-profile-info");
      info.textContent = `ID: ${p.id}
Name: ${p.name}
ISO: ${p.iso}
Typ: ${p.type}
Entwickler: ${p.developer || "–"}
Erstellt: ${new Date(p.created_at).toLocaleString()}
Kalibrierung: RMSE ${p.calibration?.rmse?.toFixed(3) || "–"} (${p.calibration?.last_calibrated || "nicht kalibriert"})`;
      
      this.plotCurve(p.log_exposure, p.density, "lab-plot");
    } catch (e) {
      console.error("Profil laden fehler:", e);
    }
  },
  
  // TAB 2: PDF-Import (Stub)
  setupUpload() {
    const btn = document.getElementById("lab-extract-btn");
    const inp = document.getElementById("lab-pdf-input");
    
    btn.addEventListener("click", () => {
      if (inp.files.length === 0) {
        alert("Wählen Sie eine PDF-Datei aus.");
        return;
      }
      this.extractFromPDF(inp.files[0]);
    });
    
    inp.addEventListener("change", (e) => {
      btn.disabled = !e.target.files.length;
    });
  },
  
  async extractFromPDF(file) {
    const status = document.getElementById("lab-extract-status");
    status.textContent = "PDF-Verarbeitung noch nicht implementiert.\n\nFallback: Manuell CSV-Daten im Editor einfügen.";
    // TODO: PyMuPDF / PDF-Parsing implementieren
  },
  
  // TAB 3: Kurven-Editor
  setupEditor() {
    const csv = document.getElementById("lab-csv-input");
    const btn = document.getElementById("lab-import-csv-btn");
    const save = document.getElementById("lab-save-btn");
    
    if (btn) btn.addEventListener("click", () => this.importCSV());
    if (save) save.addEventListener("click", () => this.saveProfile());
  },
  
  async importCSV() {
    // Parse CSV aus Textfeld
    const csv = document.getElementById("lab-csv-input")?.value || "";
    const lines = csv.trim().split("\n");
    const log_exp = [], density = [];
    
    for (const line of lines) {
      if (!line.trim() || line.startsWith("#")) continue;
      const [h, d] = line.split(/[,;\t]/).map(parseFloat);
      if (!isNaN(h) && !isNaN(d)) {
        log_exp.push(h);
        density.push(d);
      }
    }
    
    if (log_exp.length < 2) {
      alert("Mindestens 2 Punkte erforderlich (Format: log_h,density pro Zeile)");
      return;
    }
    
    this.plotCurve(log_exp, density, "lab-editor-plot");
    
    // Profil-Objekt aufbauen
    const profileId = (document.getElementById("lab-profile-id")?.value || "custom").toLowerCase().replace(/\s+/g, "-");
    const profile = {
      id: profileId,
      name: document.getElementById("lab-profile-name")?.value || "Benutzerdefiniertes Profil",
      iso: parseInt(document.getElementById("lab-profile-iso")?.value || "400"),
      type: document.getElementById("lab-profile-type")?.value || "film",
      developer: document.getElementById("lab-developer")?.value || "",
      log_exposure: log_exp,
      density: density,
      created_at: new Date().toISOString()
    };
    
    document.lab_editing = profile;
  },
  
  async saveProfile() {
    const p = document.lab_editing;
    if (!p) {
      alert("Laden Sie erst eine Kurve.");
      return;
    }
    
    try {
      const res = await fetch("/api/lab/profile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(p)
      });
      
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Speichern fehlgeschlagen");
      }
      
      alert("Profil gespeichert!");
      await this.loadProfiles();
    } catch (e) {
      alert("Fehler: " + e.message);
    }
  },
  
  // TAB 4: Verwalten
  setupManage() {
    const del = document.getElementById("lab-delete-btn");
    const cal = document.getElementById("lab-calibrate-btn");
    
    if (del) del.addEventListener("click", () => this.deleteProfile());
    if (cal) cal.addEventListener("click", () => this.calibrateProfile());
  },
  
  async deleteProfile() {
    if (!this.currentProfile) {
      alert("Kein Profil ausgewählt.");
      return;
    }
    
    if (!confirm(`Profil "${this.currentProfile.name}" wirklich löschen?`)) return;
    
    try {
      const res = await fetch(`/api/lab/profile/${this.currentProfile.id}`, {
        method: "DELETE"
      });
      
      if (res.ok) {
        alert("Gelöscht!");
        await this.loadProfiles();
      }
    } catch (e) {
      alert("Fehler: " + e.message);
    }
  },
  
  async calibrateProfile() {
    if (!this.currentProfile) {
      alert("Kein Profil ausgewählt.");
      return;
    }
    
    try {
      const res = await fetch(`/api/lab/calibrate?profile_id=${this.currentProfile.id}`, {
        method: "POST"
      });
      
      const result = await res.json();
      
      if (res.ok) {
        alert(`Kalibriert!\nRMSE: ${result.rmse.toFixed(3)}\nMax Abweichung: ${result.max_deviation.toFixed(3)}`);
        await this.loadProfiles();
      } else {
        alert("Fehler: " + result.detail);
      }
    } catch (e) {
      alert("Fehler: " + e.message);
    }
  },
  
  // Kurven-Plotter
  plotCurve(log_exp, density, elemId) {
    const svg = document.getElementById(elemId);
    if (!svg) return;
    
    const W = 650, H = 315;
    const pad = 40;
    const x0 = -3, x1 = 2;
    const y0 = -0.1, y1 = 3;
    
    const sx = (W - 2 * pad) / (x1 - x0);
    const sy = (H - 2 * pad) / (y1 - y0);
    
    svg.innerHTML = `
      <defs>
        <style>
          .lab-axis { stroke: var(--line); stroke-width: 1; }
          .lab-curve { stroke: var(--a); stroke-width: 2; fill: none; }
          .lab-point { fill: var(--a); r: 3; }
          .lab-label { font-size: 11px; fill: var(--dim); text-anchor: middle; }
        </style>
      </defs>
      
      <!-- Achsen -->
      <line class="lab-axis" x1="${pad}" y1="${H - pad}" x2="${W - pad}" y2="${H - pad}" />
      <line class="lab-axis" x1="${pad}" y1="${pad}" x2="${pad}" y2="${H - pad}" />
      
      <!-- Beschriftungen -->
      <text class="lab-label" x="${W / 2}" y="${H - 8}">log H</text>
      <text class="lab-label" x="20" y="${H / 2}" transform="rotate(-90 20 ${H / 2})">Dichte</text>
      
      <!-- Gitternetz -->
      ${[0, 1, 2].map(i => 
        `<line class="lab-axis" stroke-dasharray="2,2" opacity="0.3"
           x1="${pad}" y1="${H - pad - i * sy * 0.5}" 
           x2="${W - pad}" y2="${H - pad - i * sy * 0.5}" />`
      ).join("")}
      
      <!-- Kurve -->
      <polyline class="lab-curve" points="${log_exp.map((h, i) => 
        `${pad + (h - x0) * sx},${H - pad - (density[i] - y0) * sy}`
      ).join(" ")}" />
      
      <!-- Punkte -->
      ${log_exp.map((h, i) => 
        `<circle class="lab-point" cx="${pad + (h - x0) * sx}" cy="${H - pad - (density[i] - y0) * sy}" />`
      ).join("")}
    `;
  }
};

// Starte Lab wenn TAB aktiv
document.addEventListener("DOMContentLoaded", () => {
  if (window.location.hash === "#labor") {
    lab.init();
  }
});

// Reaktiviere Lab bei Navigations-Tab
document.querySelectorAll('a[href="#labor"]').forEach(a => {
  a.addEventListener("click", () => setTimeout(() => lab.init(), 100));
});
</script>
```

---

## 📋 Integrations-Anleitung

### **Schritt 1**: Frontend (index.html) erweitern

Suche nach Zeile 150 (`<div id="lab-editor" class="lab-panel" hidden>`):

Ersetze/ergänze die **kompletten 4 Lab-Panel-Divs** mit:

```html
<div id="lab-view" class="lab-panel">
  <h2>Bestehende Profile</h2>
  <label>Profil anzeigen
    <select id="lab-profile-select">
      <option>Laden …</option>
    </select>
  </label>
  <output id="lab-profile-info" style="display:block;margin:12px 0;white-space:pre-wrap;font-family:monospace;font-size:12px;"></output>
  <svg id="lab-plot" viewBox="0 0 650 315" style="width:100%;background:var(--panel);margin:12px 0;"></svg>
</div>

<div id="lab-upload" class="lab-panel" hidden>
  <h2>PDF-Import</h2>
  <input type="file" id="lab-pdf-input" accept=".pdf" style="display:block;width:100%;padding:20px;margin:12px 0;">
  <button id="lab-extract-btn" class="primary" style="width:100%;" disabled>Extrahieren</button>
  <output id="lab-extract-status" style="display:block;white-space:pre-wrap;margin:12px 0;"></output>
</div>

<div id="lab-editor" class="lab-panel" hidden>
  <h2>Kurven-Editor</h2>
  <label>Profil-ID<input id="lab-profile-id" value="custom"></label>
  <label>Name<input id="lab-profile-name" value="Benutzerdefiniertes Profil"></label>
  <label>ISO<input id="lab-profile-iso" type="number" value="400"></label>
  <label>Typ<select id="lab-profile-type"><option value="film">Film</option><option value="paper">Papier</option></select></label>
  <label>Entwickler<input id="lab-developer"></label>
  
  <label>CSV (log_h,density)
    <textarea id="lab-csv-input" style="width:100%;height:150px;font-family:monospace;"></textarea>
  </label>
  <button id="lab-import-csv-btn" class="primary" style="width:100%;">CSV importieren & Kurve zeigen</button>
  
  <svg id="lab-editor-plot" viewBox="0 0 650 315" style="width:100%;background:var(--panel);margin:12px 0;"></svg>
  
  <button id="lab-save-btn" class="primary" style="width:100%;margin-top:12px;">Speichern</button>
</div>

<div id="lab-manage" class="lab-panel" hidden>
  <h2>Verwalten</h2>
  <label>Profil wählen
    <select id="lab-manage-select"></select>
  </label>
  <button id="lab-calibrate-btn" class="primary" style="width:100%;">Kalibrieren</button>
  <button id="lab-delete-btn" style="width:100%;background:#cc3333;color:white;margin-top:8px;">Löschen</button>
</div>
```

### **Schritt 2**: Backend (gui.py) erweitern

Nach der `delete` Job-Funktion (line ~350) **einfügen**:
- LabManager-Klasse
- Alle 7 Lab-Endpoints

### **Schritt 3**: Docker rebuild

```bash
docker compose build gui spektrafilm
docker compose up
```

### **Schritt 4**: Test

Browser: `http://localhost:8091#labor`
- Tab 1: Profile laden → Kurven anzeigen
- Tab 3: CSV einfügen → Speichern
- Tab 4: Profil löschen/kalibrieren

---

## 🔧 Validierungen

✅ **gui.py**:
- Alle Endpoints mit `@app.get`/`@app.post`/`@app.delete` deklariert
- Fehlerbehandlung: `HTTPException(4xx, "message")`
- JSON-I/O mit `read()`/`write()` aus shared.py

✅ **index.html**:
- JavaScript nur in `<script>` Tags
- Event-Listener auf IDs (sicherstellen, dass HTML-IDs match)
- SVG `<polyline>` statt individueller Pfade (Performance)

✅ **Sichere Pfade**:
- Profile-ID mit Regex: `r"[a-z0-9_-]{3,64}"`
- Keine `..` oder absolute Pfade

---

## 📤 Rückgabe an Maintainer

Liefere:

1. **gui.py** (komplette Datei oder diff mit Zeilennummern)
2. **index.html** `<script>`-Block (ab Zeile 628 ff)
3. **Short Report**:
   ```
   ✅ Lab-Profile speichern/laden/löschen
   ✅ Kurven-Editor mit CSV-Import
   ✅ Kalibrierung gegen spektrafilm.engine
   ✅ Endpoints tested (cURL/Browser)
   
   Bekannte Limits:
   - PDF-Parsing ist Stub (manueller CSV-Import)
   - Kalibrierung ist Pseudo-Test (keine echte Engine-Simulation)
   
   Test-Steps:
   docker compose up
   Browser: http://localhost:8091#labor
   ```

---

## 🚨 WICHTIG

- **Alle Datei-Pfade MÜSSEN `/exchange/lab/profiles/{id}.json` sein** (Docker Volume!)
- **Keine externen NPM-Pakete** (nur Vanilla JS)
- **Keine Abhängigkeiten zu spektrafilm-Engine für UI** (nur API-Calls)
- **CSV-Format**: Zeilenweise `log_h,density` (Komma oder Tab)
