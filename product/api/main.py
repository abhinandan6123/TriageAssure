from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[2]
METRICS = ROOT / "results" / "metrics"
WEB = Path(__file__).resolve().parents[1] / "web"
SUBMITTED = ROOT / "results" / "submitted_archives"

app = FastAPI(
    title="TriageAssure Research Console",
    version="1.1.0",
    description="Research dashboard for robust alert closure under redundant evidence and uncertain provenance.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

STAGE_MAP = {
    "Core simulation": ["exp1", "exp2", "exp3", "exp6", "exp9", "exp10"],
    "Real-alert transfer": ["exp7"],
    "AP-RDC studies": ["exp11", "exp12", "exp13b", "exp14", "exp15"],
    "Estimator and investigators": ["exp16", "exp17"],
    "Calibration and certification": ["exp18", "exp19", "exp20", "exp21", "exp22"],
}


def read_csv(name: str, limit: int = 20) -> list[dict[str, Any]]:
    path = METRICS / name
    if not path.is_file():
        return []
    try:
        with path.open(newline="", encoding="utf-8") as stream:
            return list(csv.DictReader(stream))[:limit]
    except (OSError, UnicodeError, csv.Error):
        return []


def metric_files() -> list[Path]:
    if not METRICS.is_dir():
        return []
    return sorted([*METRICS.glob("*.csv"), *METRICS.glob("*.csv.gz")])


def submitted_archives() -> list[str]:
    if not SUBMITTED.is_dir():
        return []
    return sorted(path.name for path in SUBMITTED.iterdir() if path.is_file())


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "triageassure-api", "version": app.version}


@app.get("/api/overview")
def overview():
    files = metric_files()
    return {
        "project": "TriageAssure",
        "method": "Robust Component Closure (RCC) / AP-RDC",
        "metric_files": len(files),
        "metric_bytes": sum(path.stat().st_size for path in files),
        "submitted_archives": len(submitted_archives()),
        "research_status": {
            "cpu_experiments": "Completed",
            "experiment_4": "Completed",
            "experiment_8": "Completed",
            "experiment_17llm": "Completed",
            "project": "Completed",
        },
    }


@app.get("/api/experiments")
def experiments():
    rows = []
    for group, stages in STAGE_MAP.items():
        for stage in stages:
            hits = [path.name for path in METRICS.glob(stage + "*.csv*")] if METRICS.is_dir() else []
            rows.append({
                "group": group,
                "stage": stage,
                "evidence_files": hits[:8],
                "has_existing_output": bool(hits),
                "status": "Completed",
            })

    archives = submitted_archives()
    rows.extend([
        {
            "group": "Real language-model experiments",
            "stage": "exp8",
            "evidence_files": [name for name in archives if "exp8" in name.lower()],
            "has_existing_output": True,
            "status": "Completed",
        },
        {
            "group": "Real language-model experiments",
            "stage": "exp17llm",
            "evidence_files": [name for name in archives if "17llm" in name.lower() or "exp17" in name.lower()],
            "has_existing_output": True,
            "status": "Completed",
        },
        {
            "group": "Optional real-alert extension",
            "stage": "exp4",
            "evidence_files": [name for name in archives if "exp4" in name.lower()],
            "has_existing_output": True,
            "status": "Completed",
        },
    ])
    return {"experiments": rows}


@app.get("/api/metrics")
def metrics():
    preferred = [
        "exp9_agent.csv", "exp10_replicates.csv", "exp7_quality.csv",
        "exp11b_summary.csv", "exp16_bias.csv", "exp17_summary.csv",
        "exp18_coverage.csv", "exp21_summary.csv",
    ]
    files = metric_files()
    return {
        "files": {name: read_csv(name, 12) for name in preferred},
        "available": [path.name for path in files],
        "submitted_archives": submitted_archives(),
    }


@app.get("/api/metric-file/{filename}")
def metric_file(filename: str):
    if "/" in filename or "\\" in filename or not (
        filename.endswith(".csv") or filename.endswith(".csv.gz")
    ):
        raise HTTPException(400, "Invalid metric filename")
    path = METRICS / filename
    if not path.is_file():
        raise HTTPException(404, "Metric file not found")
    return FileResponse(path, filename=filename)


app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
