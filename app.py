import os, uuid, shutil, subprocess
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).parent
UPLOADS = BASE / "uploads"
OUTPUTS = BASE / "outputs"
UPLOADS.mkdir(exist_ok=True)
OUTPUTS.mkdir(exist_ok=True)

app = FastAPI(title="DubVerse AI")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

@app.get("/", response_class=HTMLResponse)
def home():
    return (BASE / "static" / "index.html").read_text(encoding="utf-8")

@app.post("/api/dub")
async def create_dub(
    video: UploadFile = File(...),
    target_language: str = Form(...),
    voice_mode: str = Form("preserve"),
    lip_sync: bool = Form(True),
):
    allowed = {".mp4", ".mov", ".mkv", ".webm"}
    suffix = Path(video.filename or "").suffix.lower()
    if suffix not in allowed:
        raise HTTPException(400, "Please upload an MP4, MOV, MKV, or WebM video.")
    job_id = uuid.uuid4().hex[:12]
    input_path = UPLOADS / f"{job_id}{suffix}"
    with input_path.open("wb") as out:
        shutil.copyfileobj(video.file, out)

    # This is an honest starter endpoint: the AI pipeline is intentionally not
    # faked. Connect a GPU worker (see README) before enabling production jobs.
    return {
        "job_id": job_id,
        "status": "needs_ai_worker",
        "message": "Upload received. Connect the open-source AI worker described in README.md to generate the dubbed video.",
        "settings": {
            "target_language": target_language,
            "voice_mode": voice_mode,
            "lip_sync": lip_sync
        }
    }

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "DubVerse AI"}

@app.get("/api/download/{filename}")
def download(filename: str):
    path = OUTPUTS / Path(filename).name
    if not path.is_file():
        raise HTTPException(404, "Output not found.")
    return FileResponse(path, filename=path.name, media_type="video/mp4")
