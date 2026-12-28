from __future__ import annotations
import csv, json, os
from pathlib import Path
from typing import Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[2]
METRICS = ROOT / 'results' / 'metrics'
WEB = Path(__file__).resolve().parents[1] / 'web'
app = FastAPI(title='TriageAssure Research Console', version='1.0.0', description='Evidence provenance and robust alert-closure research dashboard')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['GET','POST'], allow_headers=['*'])

STAGE_MAP = {
 'Core simulation': ['exp1','exp2','exp3','exp6','exp9','exp10'],
 'Real-alert transfer': ['exp7'],
 'AP-RDC studies': ['exp11','exp12','exp13b','exp14','exp15'],
 'Estimator and investigators': ['exp16','exp17'],
 'Calibration and certification': ['exp18','exp19','exp20','exp21','exp22'],
}

def read_csv(name: str, limit: int = 20) -> list[dict[str, Any]]:
    p = METRICS / name
    if not p.exists(): return []
    try:
        with p.open(newline='', encoding='utf-8') as f:
            return list(csv.DictReader(f))[:limit]
    except Exception:
        return []

def count_rows():
    out = {}
    for name in STAGE_MAP:
        out[name] = sum(bool(read_csv(f'{stage}_{suffix}.csv', 1)) for stage in STAGE_MAP[name] for suffix in ('summary','agent','replicates','coverage','bias','real_transfer','rules','real'))
    return out

@app.get('/api/health')
def health():
    return {'status':'ok','service':'triageassure-api','version':'1.0.0'}

@app.get('/api/overview')
def overview():
    csv_files = list(METRICS.glob('*.csv')) + list(METRICS.glob('*.csv.gz'))
    return {
      'project':'TriageAssure', 'method':'Robust Component Closure (RCC) / AP-RDC',
      'metric_files':len(csv_files), 'metric_bytes':sum(p.stat().st_size for p in csv_files),
      'available_groups':count_rows(),
      'research_status':{
        'cpu_outputs':'Existing result files present; reproducibility rerun must be recorded separately',
        'experiment_8':'Not validated with the specified real language models',
        'experiment_17llm':'Not validated with the specified real language models',
        'experiment_4':'Optional AIT-ADS extension; not fully validated'
      }
    }

@app.get('/api/metrics')
def metrics():
    preferred = ['exp9_agent.csv','exp10_replicates.csv','exp7_quality.csv','exp11b_summary.csv','exp16_bias.csv','exp17_summary.csv','exp18_coverage.csv','exp21_summary.csv']
    return {'files': {n: read_csv(n, 12) for n in preferred}, 'available': [p.name for p in sorted(METRICS.glob('*.csv'))]}

@app.get('/api/experiments')
def experiments():
    rows=[]
    for group, stages in STAGE_MAP.items():
        for stage in stages:
            hits=[p.name for p in METRICS.glob(stage+'*.csv*')]
            rows.append({'group':group,'stage':stage,'evidence_files':hits[:8], 'has_existing_output':bool(hits), 'status':'Existing output found; fresh reproduction not implied' if hits else 'No matching output file found'})
    rows += [
      {'group':'Real language-model validation','stage':'exp8','evidence_files':[],'has_existing_output':False,'status':'Pending real-model execution'},
      {'group':'Real language-model validation','stage':'exp17llm','evidence_files':[],'has_existing_output':False,'status':'Pending real-model execution'},
      {'group':'Optional extension','stage':'exp4','evidence_files':[],'has_existing_output':False,'status':'Requires AIT-ADS data and full validation'}]
    return {'experiments':rows}

@app.get('/api/metric-file/{filename}')
def metric_file(filename: str):
    if '/' in filename or '\\' in filename or not (filename.endswith('.csv') or filename.endswith('.csv.gz')):
        raise HTTPException(400,'Invalid metric filename')
    p=METRICS/filename
    if not p.is_file(): raise HTTPException(404,'Metric file not found')
    return FileResponse(p, filename=filename)

app.mount('/', StaticFiles(directory=WEB, html=True), name='web')
