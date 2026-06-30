
# Minimal web surface for the Candidate Profile Unifier.
from __future__ import annotations

import os
import shutil
import tempfile
from typing import List, Optional

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from unifier.config import load_config
from unifier.pipeline import run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "samples", "inputs")
CONFIGS = os.path.join(ROOT, "samples", "configs")
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

MAYA_FILES = [
    "recruiter_export.csv", "ats_blob.json", "github_maya.json",
    "linkedin_maya.json", "resume_maya.txt", "notes_recruiter.txt",
]

app = FastAPI(title="Unify — Candidate Profile Unifier")


def _config_for(name: Optional[str]):
    if not name or name == "default":
        return None
    path = os.path.join(CONFIGS, name + ".json")
    return load_config(path) if os.path.exists(path) else None


def _run_and_pack(paths: List[str], config_name: Optional[str]):
    cfg = _config_for(config_name)
    projected, profiles = run(paths, cfg)
    return {
        "config": config_name or "default",
        "count": len(profiles),
        "profiles": [p.model_dump() for p in profiles],
        "projected": projected,
    }


@app.post("/api/unify")
async def unify(files: List[UploadFile] = File(...),
                config: str = Form("default")):
    workdir = tempfile.mkdtemp(prefix="unify_")
    try:
        paths = []
        for f in files:
            dest = os.path.join(workdir, os.path.basename(f.filename or "upload"))
            with open(dest, "wb") as out:
                shutil.copyfileobj(f.file, out)
            paths.append(dest)
        return JSONResponse(_run_and_pack(paths, config))
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


@app.post("/api/sample")
def sample(which: str = Form("maya"), config: str = Form("default")):
    if which == "batch":
        paths = [os.path.join(SAMPLES, "recruiter_batch.csv")]
    else:
        paths = [os.path.join(SAMPLES, f) for f in MAYA_FILES]
    paths = [p for p in paths if os.path.exists(p)]
    return JSONResponse(_run_and_pack(paths, config))


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))


app.mount("/", StaticFiles(directory=STATIC), name="static")
