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
