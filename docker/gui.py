import os, re, shutil, time
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from shared import *

for d in (JOBS, ROOT / "upload-tmp"):
    d.mkdir(exist_ok=True)
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
hosts = ["localhost", "127.0.0.1", os.environ["FILMLAB_BIND_IP"]]
hosts += [x.strip() for x in os.getenv("FILMLAB_ALLOWED_HOSTS", "").split(",") if x.strip()]
app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
EXT = {".arw", ".dng", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}
gate = Lock()
upload_running = False

@app.middleware("http")
async def guard(req: Request, call_next):
    global upload_running
    upload = req.method == "POST" and req.url.path == "/api/jobs"
    if req.method in ("POST", "DELETE"):
        origin = req.headers.get("origin")
        if origin and (urlsplit(origin).scheme not in ("http", "https") or
                       urlsplit(origin).netloc.lower() != req.headers.get("host", "").lower()):
            return JSONResponse({"detail":"Fremder Ursprung abgelehnt."}, 403)
    if upload:
        n = req.headers.get("content-length", "")
        if not re.fullmatch(r"[0-9]{1,10}", n) or not 0 < int(n) <= 385*MIB:
            return JSONResponse({"detail":"Upload zu groß oder Länge fehlt."}, 413)
        if upload_running:
            return JSONResponse({"detail":"Ein Upload läuft bereits."}, 429)
        if shutil.disk_usage(ROOT).free < 2*1024*MIB + int(n)*2:
            return JSONResponse({"detail":"Zu wenig Platz für Upload und Ausgabe."}, 507)
        upload_running = True
    try:
        resp = await call_next(req)
    finally:
        if upload:
            upload_running = False
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    return resp

@app.get("/")
def home():
    return FileResponse("/app/index.html", headers={"Content-Security-Policy":
        "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' blob:; base-uri 'none'; frame-ancestors 'none'; object-src 'none'"})

@app.get("/healthz")
def health():
    return {"gui":True, "renderer":online()}

@app.get("/api/catalog")
def catalog():
    return {**(read(CATALOG) if CATALOG.is_file() else {"films":[], "papers":[]}), "online":online()}

def entry(jid):
    if not re.fullmatch(r"[0-9a-f]{32}", jid):
        raise HTTPException(404, "Auftrag nicht gefunden.")
    p = JOBS / jid
    try:
        return p, read(p / "status.json")
    except FileNotFoundError:
        raise HTTPException(404, "Auftrag nicht gefunden.")

def enqueue(film, paper, ev, mode, files, test=False):
    with gate:
        if not online():
            raise HTTPException(503, "Renderer startet oder ist nicht erreichbar.")
        c = read(CATALOG)
        if (film not in {x["id"] for x in c["films"]} or
            paper not in {x["id"] for x in c["papers"]} or
            mode not in ("vorschau","voll") or not -6 <= ev <= 6):
            raise HTTPException(422, "Film, Papier, Modus oder EV ungültig.")
        if sum(s["state"] in ACTIVE for _, s in records()) >= 4:
            raise HTTPException(429, "Warteschlange voll.")
        if not test and not 1 <= len(files) <= 12:
            raise HTTPException(422, "1 bis 12 Bilder erforderlich.")
        if shutil.disk_usage(ROOT).free < 2*1024*MIB:
            raise HTTPException(507, "Auftragsvolume fast voll.")
        jid = uuid4().hex
        stage = JOBS / ("." + jid)
        stage.mkdir()
        try:
            items = []
            for i, f in enumerate(files):
                name = Path((f.filename or "Bild").replace(chr(92), "/")).name
                ext = Path(name).suffix.lower()
                if ext not in EXT:
                    raise HTTPException(415, "Nicht unterstütztes Dateiformat.")
                if not 0 < (f.size or 0) <= 128*MIB:
                    raise HTTPException(413, "Maximal 128 MiB je Datei.")
                with (stage / (str(i) + ext)).open("wb") as out:
                    shutil.copyfileobj(f.file, out, MIB)
                items.append({"name":name[:160], "ext":ext})
            if test:
                items = [{"name":"Systemtest · Graukeil", "ext":""}]
            write(stage / "request.json", {"film":film,"paper":paper,"ev":ev,
                  "mode":mode,"items":items,"engine":c["engine"],"test":test})
            write(stage / "status.json", {"id":jid,"state":"wartet","at":time.time(),
                  "label":"Systemtest" if test else items[0]["name"],"count":len(items)})
            stage.rename(JOBS / jid)
        finally:
            if stage.exists():
                shutil.rmtree(stage)
    return {"id":jid}

@app.post("/api/jobs", status_code=202)
def submit(images: list[UploadFile] = File(...), film: str = Form(...),
           paper: str = Form(...), mode: str = Form(...), ev: float = Form(0)):
    return enqueue(film, paper, ev, mode, images)

@app.post("/api/test", status_code=202)
def test():
    return enqueue(DEFAULT_FILM, DEFAULT_PAPER, 0, "voll", [], test=True)

@app.get("/api/jobs")
def jobs():
    return sorted((s for _, s in records()), key=lambda s:-s["at"])[:60]

@app.get("/api/jobs/{jid}")
def job(jid: str):
    p, s = entry(jid)
    for k in ("progress", "result"):
        if k == "result" and s["state"] != "fertig":
            continue
        try:
            s[k] = read(p / (k + ".json"))
        except FileNotFoundError:
            pass
    return s

@app.post("/api/jobs/{jid}/cancel")
def cancel(jid: str):
    with gate:
        p, s = entry(jid)
        if s["state"] in ACTIVE:
            (p / "cancel").touch()
    return {"ok":True}

@app.delete("/api/jobs/{jid}")
def delete(jid: str):
    with gate:
        p, s = entry(jid)
        if s["state"] in ACTIVE:
            raise HTTPException(409, "Auftrag läuft oder wartet noch.")
        shutil.rmtree(p)
    return {"ok":True}

@app.get("/api/jobs/{jid}/asset/{name}")
def asset(jid: str, name: str):
    p, s = entry(jid)
    if s["state"] != "fertig" or not re.fullmatch(r"[0-9]{1,2}\.(png|tiff)", name):
        raise HTTPException(404, "Keine fertige Ausgabe.")
    path = p / "out" / name
    if not path.is_file():
        raise HTTPException(404, "Datei nicht vorhanden.")
    if name.endswith(".tiff"):
        return FileResponse(path, media_type="image/tiff", filename="aurelis-" + jid[:8] + "-" + name)
    return FileResponse(path, media_type="image/png")


# ============================================================================
# Kennlinienlabor (Characteristic Curve Laboratory) API Endpoints
# ============================================================================

LAB_DIR = ROOT / "lab"
LAB_PROFILES = LAB_DIR / "profiles.json"
LAB_UPLOADS = LAB_DIR / "uploads"

for d in (LAB_DIR, LAB_UPLOADS):
    d.mkdir(exist_ok=True)


def _init_lab_profiles():
    """Initialize lab profiles catalog if not exists."""
    if not LAB_PROFILES.is_file():
        write(LAB_PROFILES, {"profiles": [], "last_updated": time.time()})


def _load_lab_profiles():
    """Load lab profiles from storage."""
    _init_lab_profiles()
    return read(LAB_PROFILES)


def _save_lab_profiles(data):
    """Save lab profiles to storage."""
    data["last_updated"] = time.time()
    write(LAB_PROFILES, data)


@app.get("/api/lab/status")
def lab_status():
    """Check lab availability and status."""
    try:
        profiles = _load_lab_profiles()
        return {
            "ready": True,
            "profile_count": len(profiles.get("profiles", [])),
            "storage_path": str(LAB_DIR),
        }
    except Exception as e:
        return {"ready": False, "error": str(e)}


@app.get("/api/lab/profiles")
def lab_list_profiles():
    """List all stored profiles."""
    profiles_data = _load_lab_profiles()
    return {"profiles": profiles_data.get("profiles", [])}


@app.post("/api/lab/extract")
async def lab_extract_curves(pdf: UploadFile = File(...)):
    """Upload PDF and extract characteristic curves.
    
    Returns:
    {
        "success": bool,
        "message": str,
        "curves": [
            {
                "channel": "bw" or "R"/"G"/"B",
                "metadata": {...},
                "points": [[log_h, density], ...],
            }
        ],
        "upload_id": str (for reference)
    }
    """
    if pdf.content_type != "application/pdf":
        raise HTTPException(400, "Nur PDF-Dateien erlaubt.")
    
    upload_id = uuid4().hex
    upload_path = LAB_UPLOADS / upload_id / pdf.filename
    upload_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        # Save uploaded PDF
        with upload_path.open("wb") as f:
            shutil.copyfileobj(pdf.file, f, MIB)
        
        # Try to extract curves (will fail gracefully if PDF parser not ready)
        try:
            from spektrafilm_lab.pdf_parser import extract_curves_from_pdf
            curves = extract_curves_from_pdf(str(upload_path))
            curve_data = []
            for curve in curves:
                curve_data.append({
                    "channel": curve.channel or "bw",
                    "metadata": curve.metadata.dict(),
                    "points": [[pt.log_h, pt.density] for pt in curve.points],
                })
            return {
                "success": True,
                "message": f"Extracted {len(curves)} curve(s) from PDF",
                "curves": curve_data,
                "upload_id": upload_id,
            }
        except (ImportError, NotImplementedError) as e:
            # PDF parser not ready, return manual import instructions
            return {
                "success": False,
                "message": "Automatic extraction not ready; please import curves manually",
                "details": str(e),
                "upload_id": upload_id,
                "manual_import": {
                    "instructions": "1. View the PDF, 2. Create curve manually with points, 3. Save profile"
                }
            }
    except Exception as e:
        logger.exception(f"PDF upload failed: {e}")
        raise HTTPException(500, f"Upload failed: {str(e)}")


@app.post("/api/lab/calibrate")
def lab_calibrate_profile(profile_data: dict):
    """Calibrate a characteristic curve against the engine.
    
    Input:
    {
        "film_name": str,
        "iso": int,
        "film_type": "bw" | "color_negative" | ...,
        "points": [[log_h, density], ...],
        "metadata": {...}
    }
    
    Returns:
    {
        "success": bool,
        "profile": {...},
        "calibration_report": {...}
    }
    """
    try:
        from spektrafilm_lab.calibrator import calibrate_profile
        
        points = [(float(h), float(d)) for h, d in profile_data.get("points", [])]
        profile, report = calibrate_profile(
            curve_points=points,
            film_name=profile_data.get("film_name", "Unknown"),
            iso=int(profile_data.get("iso", 100)),
            film_type=profile_data.get("film_type", "bw"),
        )
        
        return {
            "success": report.success,
            "profile": profile.to_json(),
            "calibration_report": report.dict(),
        }
    except Exception as e:
        logger.exception(f"Calibration failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "calibration_report": {"success": False, "suggestions": [str(e)]},
        }


@app.post("/api/lab/save-profile")
def lab_save_profile(profile_json: dict):
    """Save a calibrated profile to the lab catalog and film catalog.
    
    Input: Profile JSON from calibration
    
    Returns:
    {
        "success": bool,
        "profile_id": str,
        "message": str
    }
    """
    try:
        profile_id = profile_json.get("id", uuid4().hex)
        profile_name = profile_json.get("name", "Unnamed Profile")
        
        # Save to lab profiles
        lab_data = _load_lab_profiles()
        existing = [p for p in lab_data["profiles"] if p.get("id") == profile_id]
        if existing:
            lab_data["profiles"].remove(existing[0])
        lab_data["profiles"].append(profile_json)
        _save_lab_profiles(lab_data)
        
        # Also add to main catalog if renderer is online
        if online():
            catalog = read(CATALOG)
            catalog["films"] = [f for f in catalog.get("films", []) if f.get("id") != profile_id]
            catalog["films"].append({
                "id": profile_id,
                "name": profile_name,
                "source": "lab",
                **profile_json,
            })
            write(CATALOG, catalog)
        
        return {
            "success": True,
            "profile_id": profile_id,
            "message": f"Profile '{profile_name}' saved"
        }
    except Exception as e:
        logger.exception(f"Save profile failed: {e}")
        return {"success": False, "error": str(e)}


# Import logger for lab endpoints
import logging
logger = logging.getLogger(__name__)
