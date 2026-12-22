import json, os, time
from pathlib import Path
from uuid import uuid4

ROOT = Path("/exchange")
JOBS = ROOT / "jobs"
CATALOG = ROOT / "catalog.json"
PULSE = ROOT / "renderer.pulse"
ACTIVE = {"wartet", "läuft"}
MIB = 1024 * 1024
DEFAULT_FILM = "kodak_portra_400"
DEFAULT_PAPER = "kodak_portra_endura"

def read(p):
    return json.loads(p.read_bytes())

def write(p, data):
    tmp = p.with_name("." + p.name + "." + uuid4().hex)
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False), encoding="utf-8")
        os.replace(tmp, p)
    finally:
        tmp.unlink(missing_ok=True)

def online():
    try:
        return time.time() - PULSE.stat().st_mtime < 20 and CATALOG.is_file()
    except FileNotFoundError:
        return False

def records():
    for p in JOBS.glob("[0-9a-f]*/status.json"):
        try:
            yield p.parent, read(p)
        except FileNotFoundError:
            continue
