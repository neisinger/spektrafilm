import fcntl, io, os, resource, shutil, subprocess, sys, time, warnings
from importlib.metadata import version
from pathlib import Path
from shared import *

def publish_catalog():
    import numpy as np
    from spektrafilm.profiles.io import list_profiles, load_profile
    films, papers = [], []
    for slug in list_profiles():
        p = load_profile(slug)
        if p.is_film and p.is_filming and p.is_negative:
            dest = films
        elif p.is_paper and p.is_printing:
            dest = papers
        else:
            continue
        indices = np.unique(np.linspace(0, len(p.data.log_exposure)-1, 220, dtype=int))
        rows = np.column_stack((p.data.log_exposure, p.data.density_curves))[indices]
        dest.append({
            "id":slug, "name":p.info.name or slug, "density":p.info.densitometer,
            "channel":p.info.channel_model, "target":p.info.target_print,
            "curve":[[float(x) if np.isfinite(x) else None for x in row] for row in rows],
        })
    assert DEFAULT_FILM in {p["id"] for p in films}
    assert DEFAULT_PAPER in {p["id"] for p in papers}
    write(CATALOG, {"engine":os.environ["ENGINE_REF"],"version":version("spektrafilm"),
                    "films":films,"papers":papers,
                    "defaults":{"film":DEFAULT_FILM,"paper":DEFAULT_PAPER}})

def clean(p, keep=False):
    shutil.rmtree(p / "partial", ignore_errors=True)
    if not keep:
        shutil.rmtree(p / "out", ignore_errors=True)
        (p / "result.json").unlink(missing_ok=True)
    for f in p.iterdir():
        if f.name.split(".")[0].isdigit() and f.is_file():
            f.unlink()

def serve():
    for d in (JOBS, ROOT / "numba"):
        d.mkdir(exist_ok=True)
    with (ROOT / "worker.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        PULSE.unlink(missing_ok=True)
        publish_catalog()
        for p, s in records():
            if s["state"] == "läuft":
                clean(p)
                write(p / "status.json", {**s,"state":"unterbrochen",
                      "detail":"Renderer wurde neu gestartet."})
        print("Spektrafilm-Katalog bereit; Arbeitsverzeichnis:", JOBS, flush=True)
        while True:
            PULSE.touch()
            pending = sorted(((p,s) for p,s in records() if s["state"]=="wartet"),
                             key=lambda x:x[1]["at"])
            if not pending:
                time.sleep(.5)
                continue
            p,s = pending[0]
            started = time.monotonic()
            if (p / "cancel").exists():
                clean(p)
                write(p / "status.json", {**s,"state":"abgebrochen"})
                continue
            write(p / "status.json", {**s,"state":"läuft"})
            detail = None
            try:
                with (p / "worker.log").open("wb") as log:
                    proc = subprocess.Popen([sys.executable, __file__, str(p)],
                                            stdout=log, stderr=log)
                    while proc.poll() is None:
                        PULSE.touch()
                        if (p / "cancel").exists():
                            proc.terminate()
                            try:
                                proc.wait(5)
                            except subprocess.TimeoutExpired:
                                proc.kill()
                                proc.wait()
                            break
                        time.sleep(.3)
                if (p / "cancel").exists():
                    state = "abgebrochen"
                elif proc.returncode == 0 and (p / "result.json").is_file():
                    state = "fertig"
                else:
                    state = "fehler"
                    with (p / "worker.log").open("rb") as log:
                        log.seek(-min(log.seek(0, 2), 3000), 2)
                        lines = log.read().decode(errors="replace").splitlines()
                    detail = lines[-1][:450] if lines else "Renderprozess ohne Ergebnis beendet."
                    if proc.returncode == -9:
                        detail = "Renderprozess mit SIGKILL beendet; RAM-Limit prüfen."
                    print(p.name, detail, flush=True)
            except OSError as e:
                state, detail = "fehler", str(e)[:450]
            clean(p, keep=state=="fertig")
            write(p / "status.json", {**s,"state":state,"detail":detail,
                  "seconds":round(time.monotonic()-started, 2)})

def render(p):
    import numpy as np
    import rawpy
    import tifffile
    from PIL import Image, ImageCms, ImageOps
    from spektrafilm import init_params, simulate

    q = read(p / "request.json")
    if q["engine"] != os.environ["ENGINE_REF"]:
        raise ValueError("Auftrag gehört zu einer anderen Renderer-Revision.")
    out = p / "partial"
    out.mkdir()
    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
    icc_bytes = icc.tobytes()
    max_pixels = 40_000_000
    Image.MAX_IMAGE_PIXELS = max_pixels
    warnings.simplefilter("error", Image.DecompressionBombWarning)

    def size(w,h):
        if not 0 < w*h <= max_pixels or max(w,h) > 16000:
            raise ValueError("Bildgröße außerhalb des Limits (40 MP, Kante höchstens 16000 px).")

    def linear(a):
        return np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4).astype("f4", copy=False)

    def load(path):
        ext = path.suffix.lower()
        if ext in (".arw",".dng"):
            with rawpy.imread(str(path)) as r:
                size(r.sizes.width, r.sizes.height)
                a = r.postprocess(use_camera_wb=True, no_auto_bright=True, gamma=(1,1),
                                    output_color=rawpy.ColorSpace.sRGB, output_bps=16)
            size(a.shape[1], a.shape[0])
            return a.astype("f4") / 65535, "RAW · linear · Kamera-WB"
        if ext in (".tif",".tiff"):
            with tifffile.TiffFile(path) as tf:
                pg = tf.pages[0]
                size(pg.imagewidth, pg.imagelength)
                photo = pg.photometric.name
                if (pg.axes not in ("YX","YXS","SYX") or pg.samplesperpixel > 4 or
                    photo not in ("RGB","MINISBLACK","MINISWHITE") or
                    pg.dtype.kind != "u" or pg.dtype.itemsize not in (1,2)):
                    raise ValueError("TIFF: RGB oder Grau, 8/16-Bit-Integer erwartet.")
                try:
                    a = pg.asarray(maxworkers=1)
                except (ValueError, NotImplementedError) as e:
                    raise ValueError("TIFF nicht dekodierbar. Bitte unkomprimiert exportieren.") from e
                if pg.axes == "SYX":
                    a = a.transpose(1,2,0)
                tag = pg.tags.get(274)
                ori = int(tag.value) if tag else 1
            if ori == 2: a = a[:,::-1]
            if ori == 3: a = a[::-1,::-1]
            if ori == 4: a = a[::-1]
            if ori == 5: a = a.swapaxes(0,1)
            if ori == 6: a = np.rot90(a,3)
            if ori == 7: a = a.swapaxes(0,1)[::-1,::-1]
            if ori == 8: a = np.rot90(a,1)
            a = a.astype("f4") / np.float32(np.iinfo(a.dtype).max)
            if photo != "RGB":
                if a.ndim == 3:
                    a = a[...,0]
                if photo == "MINISWHITE":
                    a = 1-a
                a = np.repeat(a[...,None], 3, axis=2)
            return linear(a[...,:3]), "Display · TIFF als sRGB · Eingabe-ICC nicht ausgewertet"
        with Image.open(path) as im:
            if im.format not in ("JPEG","PNG","WEBP"):
                raise ValueError("JPEG, PNG oder WebP erwartet.")
            size(*im.size)
            im = ImageOps.exif_transpose(im)
            profile = im.info.get("icc_profile")
            if profile:
                if im.mode not in ("RGB","L","CMYK","LAB"):
                    im = im.convert("RGB")
                im = ImageCms.profileToProfile(im, io.BytesIO(profile), icc, outputMode="RGB")
            elif im.mode == "CMYK":
                raise ValueError("CMYK-Eingang ohne ICC-Profil.")
            else:
                im = im.convert("RGB")
            a = np.asarray(im, dtype="f4") / 255
        return linear(a), "Display · " + ("ICC nach sRGB" if profile else "sRGB angenommen")

    def shrink(a, edge):
        h,w = a.shape[:2]
        if max(h,w) <= edge:
            return a
        k = edge / max(h,w)
        dims = (max(1,round(w*k)), max(1,round(h*k)))
        return np.stack([np.asarray(Image.fromarray(a[...,c]).resize(
            dims, Image.Resampling.BOX)) for c in range(3)], axis=-1)

    result = []
    n = len(q["items"])
    for i, item in enumerate(q["items"]):
        t0 = time.monotonic()
        def prog(stage, fraction):
            write(p / "progress.json", {"stage":stage,"fraction":(i+fraction)/n})
        if shutil.disk_usage(ROOT).free < 512*MIB:
            raise OSError("Zu wenig freier Speicher für die nächste Ausgabe.")
        prog("Eingang · lineares RGB", .04)
        if q["test"]:
            a = np.broadcast_to(np.geomspace(.008,.85,128,dtype="f4")[None,:,None],
                                (96,128,3)).copy()
            source = "Synthetischer Systemtest"
        else:
            a,source = load(p / (str(i)+item["ext"]))
        original = [a.shape[1],a.shape[0]]
        if q["mode"] == "vorschau":
            a = shrink(a,1200)
        params = init_params(film_profile=q["film"], print_profile=q["paper"])
        params.io.input_color_space = "sRGB"
        params.io.input_cctf_decoding = False
        params.io.output_color_space = "sRGB"
        params.io.output_cctf_encoding = True
        params.camera.auto_exposure = False
        params.camera.exposure_compensation_ev = q["ev"]
        params.enlarger.print_exposure_compensation = False
        params.settings.use_enlarger_lut = params.settings.use_scanner_lut = True
        prog("Spektrafilm · Negativ, Papier und Scan", .16)
        b = np.asarray(simulate(np.ascontiguousarray(a), params))
        if b.shape != a.shape or b.dtype.kind != "f" or not np.isfinite(b).all():
            raise ValueError("Renderer-Ausgabe hat ungültiges Format oder nichtfinite Werte.")
        if q["test"] and np.ptp(b) < .05:
            raise ValueError("Systemtest: kein ausreichender Graukeilkontrast.")
        del a
        prog("Ausgabe · sRGB", .9)
        rgba = np.array(b, dtype="f4", copy=True)
        del b
        np.clip(rgba,0,1,out=rgba)
        rgba *= 65535
        np.rint(rgba, out=rgba)
        a16 = rgba.astype("<u2")
        del rgba
        if q["mode"] == "voll":
            file = out / f"{i}.tiff"
            tifffile.imwrite(file, a16, photometric="rgb", byteorder="<",
                             compression=None, metadata=None, datetime=False,
                             software="AURELIS / spektrafilm", iccprofile=icc_bytes)
            with tifffile.TiffFile(file) as tf:
                page = tf.pages[0]
                if page.dtype != np.dtype("uint16") or page.shape != a16.shape or not page.iccprofile:
                    raise ValueError("TIFF-Prüfung fehlgeschlagen.")
        im = Image.fromarray((a16 >> 8).astype("u1"))
        im.thumbnail((1500,1500),Image.Resampling.LANCZOS)
        im.save(out / f"{i}.png", icc_profile=icc_bytes)
        result.append({"name":item["name"],"source":source,"input":original,
                       "width":a16.shape[1],"height":a16.shape[0],
                       "seconds":round(time.monotonic()-t0,2),
                       "peak_mib":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),
                       "tiff":q["mode"]=="voll"})
        del a16,im
        prog("Bild fertig", 1)
    out.rename(p / "out")
    write(p / "result.json", {"images":result,"film":q["film"],"paper":q["paper"],
                             "engine":q["engine"],"mode":q["mode"],"ev":q["ev"]})

if __name__ == "__main__":
    if len(sys.argv) == 2:
        render(Path(sys.argv[1]))
    else:
        serve()
