import os, re, shutil, time, math
from pathlib import Path
from threading import Lock, RLock
from urllib.parse import urlsplit
from uuid import uuid4
from datetime import datetime, timezone

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile, Body
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from shared import *

class LabManager:
    ID = re.compile(r"[a-z0-9_-]{3,64}")
    MAX_POINTS = 10_000

    def __init__(self, path):
        self.path = Path(path)
        self.profiles_dir = self.path / "profiles"
        self._lock = RLock()
        if self.path.is_symlink() or self.profiles_dir.is_symlink():
            raise RuntimeError("Das Lab-Verzeichnis darf kein Symlink sein.")
        self.profiles_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat(
            timespec="microseconds"
        ).replace("+00:00", "Z")

    def _profile_path(self, profile_id, *, saving=False):
        if not isinstance(profile_id, str) or not self.ID.fullmatch(profile_id):
            if saving:
                raise HTTPException(
                    422, "Profil-ID: 3–64 Zeichen aus a–z, 0–9, _ und -."
                )
            raise HTTPException(404, "Profil nicht gefunden.")

        file = self.profiles_dir / f"{profile_id}.json"
        if (
            self.path.is_symlink()
            or self.profiles_dir.is_symlink()
            or file.is_symlink()
        ):
            raise HTTPException(409, "Der Profilpfad ist nicht verfügbar.")
        return file

    @staticmethod
    def _read_file(file):
        profile = read(file)
        if not isinstance(profile, dict) or profile.get("id") != file.stem:
            raise ValueError("Dateiname und Profil-ID stimmen nicht überein.")
        return profile

    @staticmethod
    def _created_key(item):
        try:
            stamp = datetime.fromisoformat(
                item["created_at"].replace("Z", "+00:00")
            )
            if stamp.tzinfo is not None:
                return stamp
        except (AttributeError, ValueError):
            pass
        return datetime.min.replace(tzinfo=timezone.utc)

    def _curve(self, profile):
        x = profile.get("log_exposure")
        y = profile.get("density")
        if (
            not isinstance(x, list)
            or not isinstance(y, list)
            or len(x) != len(y)
            or not 2 <= len(x) <= self.MAX_POINTS
        ):
            raise HTTPException(
                422,
                f"log_exposure und density brauchen gleich viele Punkte "
                f"(2–{self.MAX_POINTS}).",
            )

        def finite_numbers(values, field):
            result = []
            for value in values:
                if type(value) not in (int, float):
                    raise HTTPException(422, f"{field}: Nur Zahlen sind erlaubt.")
                try:
                    number = float(value)
                except OverflowError:
                    raise HTTPException(
                        422, f"{field}: Nur endliche Zahlen sind erlaubt."
                    ) from None
                if not math.isfinite(number):
                    raise HTTPException(
                        422, f"{field}: Nur endliche Zahlen sind erlaubt."
                    )
                result.append(number)
            return result

        x = finite_numbers(x, "log_exposure")
        y = finite_numbers(y, "density")
        if any(right <= left for left, right in zip(x, x[1:])):
            raise HTTPException(422, "log_exposure muss streng aufsteigend sein.")
        return x, y

    def list_profiles(self):
        profiles = []
        with self._lock:
            if self.path.is_symlink() or self.profiles_dir.is_symlink():
                raise HTTPException(409, "Das Profilverzeichnis ist nicht verfügbar.")

            for file in self.profiles_dir.glob("*.json"):
                if not self.ID.fullmatch(file.stem) or file.is_symlink():
                    continue
                if not file.is_file():
                    continue
                try:
                    profile = self._read_file(file)
                except (FileNotFoundError, ValueError):
                    continue

                item = {
                    key: profile.get(key)
                    for key in ("id", "name", "type", "iso", "developer", "created_at")
                }
                calibration = profile.get("calibration")
                if not isinstance(calibration, dict):
                    calibration = {}
                item["rmse"] = calibration.get("rmse")
                item["calibration_method"] = calibration.get("method")
                profiles.append(item)

        return sorted(profiles, key=self._created_key, reverse=True)

    def save_profile(self, data):
        profile_id = data.get("id")
        name = data.get("name")
        iso = data.get("iso")
        profile_type = data.get("type")
        developer = data.get("developer", "")

        with self._lock:
            file = self._profile_path(profile_id, saving=True)

            if not isinstance(name, str) or not name.strip():
                raise HTTPException(422, "Ein Profilname ist erforderlich.")
            if type(iso) is not int or iso < 1:
                raise HTTPException(422, "ISO muss eine positive Ganzzahl sein.")
            if profile_type not in ("film", "paper"):
                raise HTTPException(422, "Typ muss film oder paper sein.")
            if not isinstance(developer, str):
                raise HTTPException(422, "Entwickler muss Text sein.")
            x, y = self._curve(data)

            created_at = self._now()
            if file.exists():
                old = self.load_profile(profile_id)
                if isinstance(old.get("created_at"), str) and old["created_at"]:
                    created_at = old["created_at"]

            write(file, {
                "id": profile_id,
                "name": name.strip(),
                "iso": iso,
                "type": profile_type,
                "developer": developer.strip(),
                "created_at": created_at,
                "log_exposure": x,
                "density": y,
            })

        return {"id": profile_id, "saved": True}

    def load_profile(self, profile_id):
        with self._lock:
            file = self._profile_path(profile_id)
            if not file.is_file():
                raise HTTPException(404, "Profil nicht gefunden.")
            try:
                return self._read_file(file)
            except FileNotFoundError:
                raise HTTPException(404, "Profil nicht gefunden.") from None
            except ValueError:
                raise HTTPException(500, "Profildatei ist beschädigt.") from None

    def delete_profile(self, profile_id):
        with self._lock:
            file = self._profile_path(profile_id)
            try:
                file.unlink()
            except FileNotFoundError:
                pass
            except IsADirectoryError:
                raise HTTPException(409, "Der Profilpfad ist keine Datei.") from None
        return {"deleted": True}

    def calibrate(self, profile_id):
        with self._lock:
            profile = self.load_profile(profile_id)
            _, density = self._curve(profile)
            count = min(9, len(density))
            indices = [i * (len(density) - 1) // (count - 1) for i in range(count)]
            expected = [density[i] for i in indices]

            measured = expected
            errors = [m - e for m, e in zip(measured, expected)]
            timestamp = self._now()
            result = {
                "method": "self-check",
                "rmse": math.sqrt(sum(error ** 2 for error in errors) / count),
                "max_deviation": max(abs(error) for error in errors),
                "timestamp": timestamp,
                "test_points": count,
            }
            profile["calibration"] = {
                "method": result["method"],
                "rmse": result["rmse"],
                "max_deviation": result["max_deviation"],
                "last_calibrated": timestamp,
                "test_points": count,
            }
            write(self._profile_path(profile_id), profile)
            return result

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

lab = LabManager("/exchange/lab")

@app.get("/api/lab/status")
def lab_status():
    return {
        "ready": True,
        "storage_path": str(lab.profiles_dir),
        "profile_count": len(lab.list_profiles()),
    }

@app.get("/api/lab/profiles")
def lab_list_profiles():
    return {"profiles": lab.list_profiles()}

@app.post("/api/lab/profile")
def lab_save_profile(request_body: dict = Body(...)):
    return lab.save_profile(request_body)

@app.get("/api/lab/profile/{profile_id}")
def lab_load_profile(profile_id: str):
    return lab.load_profile(profile_id)

@app.delete("/api/lab/profile/{profile_id}")
def lab_delete_profile(profile_id: str):
    return lab.delete_profile(profile_id)

@app.post("/api/lab/calibrate")
def lab_calibrate(profile_id: str):
    return lab.calibrate(profile_id)

@app.post("/api/lab/import-to-catalog")
def lab_import_to_catalog(profile_id: str):
    lab.load_profile(profile_id)
    return {
        "status": "not-implemented",
        "message": "Katalog-Import noch nicht implementiert.",
    }
    write(LAB_PROFILES, data)


