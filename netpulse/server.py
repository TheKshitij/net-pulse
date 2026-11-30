"""Dashboard API. Run: uvicorn netpulse.server:app --port 8000"""
import time
from pathlib import Path
from typing import Optional
from fastapi import FastAPI
from fastapi.responses import FileResponse
from . import diagnose, storage

app = FastAPI(title="NetPulse")
INDEX = Path(__file__).resolve().parent.parent / "static" / "index.html"


@app.get("/")
def index():
    return FileResponse(INDEX)


@app.get("/api/locations")
def locations():
    return storage.locations()


@app.get("/api/series")
def series(metric: str, hours: float = 6, location: Optional[str] = None):
    out = {}
    for r in storage.query(metric, time.time() - hours * 3600, location or None):
        out.setdefault(r["target"], []).append([r["ts"] * 1000, r["value"]])
    return out


@app.get("/api/diagnosis")
def diagnosis(minutes: int = 15, location: Optional[str] = None):
    return diagnose.diagnose(storage.recent(time.time() - minutes * 60, location or None))


@app.get("/api/anomalies")
def anomalies(hours: float = 6, location: Optional[str] = None):
    since, hits = time.time() - hours * 3600, []
    for target in ("gateway", "internet"):
        pts = [(r["ts"], r["value"]) for r in storage.query("ping_rtt", since, location or None) if r["target"] == target]
        hits += [{"ts": t * 1000, "target": target} for t in diagnose.anomalies(pts)]
    return hits


@app.get("/api/hourly")
def hourly(metric: str = "dns_ms", hours: float = 72, location: Optional[str] = None):
    out = {}
    for r in storage.hourly(metric, time.time() - hours * 3600, location or None):
        out.setdefault(r["target"], {})[r["h"]] = r["v"]
    return out
