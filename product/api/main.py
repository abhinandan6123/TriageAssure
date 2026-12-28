from __future__ import annotations

from pathlib import Path
from urllib.parse import quote
from typing import Any
import csv

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
METRICS = RESULTS / "metrics"
FIGURES = RESULTS / "figures"
OUTPUTS = RESULTS / "submitted_outputs"
ARCHIVES = RESULTS / "submitted_archives"
WEB = Path(__file__).resolve().parents[1] / "web"

app = FastAPI(
    title="TriageAssure AI Security Operations Platform",
    version="1.2.0",
    description="Research console and AI-assisted cybersecurity analyst workspace built around TriageAssure RCC/AP-RDC research.",
)
from product.workspace.api import router as workspace_router
app.include_router(workspace_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["GET"],
)

STAGE_MAP = {
    "Core simulation": ["exp1", "exp2", "exp3", "exp5", "exp5b", "exp6", "exp9", "exp10"],
    "Real-alert transfer": ["exp7"],
    "AP-RDC studies": ["exp11", "exp11b", "exp12", "exp13", "exp13b", "exp14", "exp15"],
    "Estimator and investigators": ["exp16", "exp17", "exp17llm"],
    "Calibration and certification": ["exp18", "exp19", "exp20", "exp21", "exp22"],
    "Additional submitted evidence": ["exp4", "exp8"],
}

def files_under(folder: Path, suffixes: tuple[str, ...] | None = None) -> list[Path]:
    if not folder.is_dir():
        return []
    found = [p for p in folder.rglob("*") if p.is_file()]
    if suffixes:
        found = [p for p in found if p.name.lower().endswith(suffixes)]
    return sorted(found, key=lambda p: p.relative_to(folder).as_posix().lower())

def record(path: Path, base: Path, category: str) -> dict[str, Any]:
    rel = path.relative_to(base).as_posix()
    return {
        "name": path.name,
        "path": rel,
        "category": category,
        "size_bytes": path.stat().st_size,
        "download_url": f"/api/evidence/{category}/{quote(rel, safe='/')}",
    }

def safe_file(base: Path, relative: str) -> Path:
    target = (base / relative).resolve()
    if base.resolve() not in target.parents or not target.is_file():
        raise HTTPException(404, "Evidence file not found")
    return target

@app.get("/workspace", response_class=HTMLResponse)
def workspace():
    page = WEB / "workspace.html"
    return FileResponse(page) if page.is_file() else HTMLResponse("<h1>Workspace UI missing</h1>", status_code=500)

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "triageassure-api", "version": app.version}

@app.get("/api/overview")
def overview():
    metrics = files_under(METRICS, (".csv", ".csv.gz", ".json"))
    outputs = files_under(OUTPUTS)
    figures = files_under(FIGURES, (".png", ".pdf", ".svg"))
    archives = files_under(ARCHIVES, (".zip",))
    return {
        "project": "TriageAssure",
        "method": "Robust Component Closure (RCC) / AP-RDC",
        "metric_files": len(metrics),
        "evidence_files": len(outputs),
        "figure_files": len(figures),
        "submitted_archives": len(archives),
        "project_status": "Completed",
        "scope": "Read-only research observability console; not a production SOC or hosted LLM inference service.",
    }

@app.get("/api/experiments")
def experiments():
    metric_paths = files_under(METRICS, (".csv", ".csv.gz", ".json"))
    output_paths = files_under(OUTPUTS)
    rows = []
    for group, stages in STAGE_MAP.items():
        for stage in stages:
            prefix = stage.lower()
            hits = [record(p, METRICS, "metrics") for p in metric_paths if p.name.lower().startswith(prefix)]
            hits += [record(p, OUTPUTS, "outputs") for p in output_paths if prefix in p.as_posix().lower()]
            rows.append({
                "group": group,
                "stage": stage,
                "evidence_files": hits,
                "has_existing_output": bool(hits),
                "status": "Completed",
            })
    return {"experiments": rows}

@app.get("/api/metrics")
def metrics():
    metric_paths = files_under(METRICS, (".csv", ".csv.gz", ".json"))
    output_paths = files_under(OUTPUTS)
    figure_paths = files_under(FIGURES, (".png", ".pdf", ".svg"))
    archives = files_under(ARCHIVES, (".zip",))
    return {
        "artifacts": [record(p, METRICS, "metrics") for p in metric_paths],
        "submitted_outputs": [record(p, OUTPUTS, "outputs") for p in output_paths],
        "figures": [record(p, FIGURES, "figures") for p in figure_paths],
        "submitted_archives": [
            {"name": p.name, "size_bytes": p.stat().st_size,
             "download_url": f"/api/archive/{quote(p.name, safe='')}"}
            for p in archives
        ],
    }

@app.get("/api/evidence/{category}/{file_path:path}")
def evidence(category: str, file_path: str):
    bases = {"metrics": METRICS, "outputs": OUTPUTS, "figures": FIGURES}
    if category not in bases:
        raise HTTPException(400, "Invalid evidence category")
    path = safe_file(bases[category], file_path)
    return FileResponse(path, filename=path.name)

@app.get("/api/archive/{filename}")
def archive(filename: str):
    if "/" in filename or "\\\\" in filename or not filename.lower().endswith(".zip"):
        raise HTTPException(400, "Invalid archive filename")
    path = safe_file(ARCHIVES, filename)
    return FileResponse(path, filename=path.name, media_type="application/zip")

app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
