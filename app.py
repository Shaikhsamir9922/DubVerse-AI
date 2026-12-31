
import uuid
import shutil
from pathlib import Path
from datetime import datetime, timezone

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException,
    BackgroundTasks
)
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from worker import process_job


BASE = Path(__file__).parent
UPLOADS = BASE / "uploads"
OUTPUTS = BASE / "outputs"

UPLOADS.mkdir(exist_ok=True)
OUTPUTS.mkdir(exist_ok=True)

app = FastAPI(title="DubVerse AI")

app.mount(
    "/static",
    StaticFiles(directory=BASE / "static"),
    name="static"
)

JOBS = {}

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm"}
MAX_FILE_SIZE = 500 * 1024 * 1024


def run_job(job_id):
    job = JOBS[job_id]

    try:
        job["status"] = "processing"
        job["progress"] = 10
        job["message"] = "Extracting audio and recognising speech."

        result = process_job(job)

        job["audio_file"] = result["audio_file"]
        job["transcript_file"] = result["transcript_file"]
        job["translated_file"] = result["translated_file"]
        job["detected_language"] = result["detected_language"]
        job["segments"] = result["segments"]
        job["translated_segments"] = result["translated_segments"]

        job["status"] = "translated"
        job["progress"] = 60
        job["message"] = "Hindi translation completed successfully."

    except Exception as error:
        job["status"] = "failed"
        job["message"] = str(error)


@app.get("/", response_class=HTMLResponse)
def home():
    return (
        BASE / "static" / "index.html"
    ).read_text(encoding="utf-8")


@app.post("/api/dub")
async def create_dub(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...),
    target_language: str = Form(...),
    voice_mode: str = Form("preserve"),
    lip_sync: bool = Form(True),
):
    suffix = Path(video.filename or "").suffix.lower()

    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            400,
            "Unsupported video format."
        )

    if not target_language.strip():
        raise HTTPException(
            400,
            "Select a target language."
        )

    job_id = uuid.uuid4().hex[:12]
    input_path = UPLOADS / f"{job_id}{suffix}"
    size = 0

    try:
        with input_path.open("wb") as output:
            while True:
                chunk = await video.read(1024 * 1024)

                if not chunk:
                    break

                size += len(chunk)

                if size > MAX_FILE_SIZE:
                    raise HTTPException(
                        413,
                        "Video exceeds 500 MB."
                    )

                output.write(chunk)

    except Exception:
        input_path.unlink(missing_ok=True)
        raise

    finally:
        await video.close()

    job = {
        "job_id": job_id,
        "status": "queued",
        "progress": 0,
        "message": "Video uploaded. Audio extraction queued.",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "settings": {
            "target_language": target_language,
            "voice_mode": voice_mode,
            "lip_sync": lip_sync
        },
        "input_file": input_path.name,
        "output_file": None
    }

    JOBS[job_id] = job

    background_tasks.add_task(
        run_job,
        job_id
    )

    return {
        "success": True,
        "job": job
    }


@app.get("/api/job/{job_id}")
def get_job(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(
            404,
            "Job not found."
        )

    return JOBS[job_id]


@app.get("/api/jobs")
def list_jobs():
    return {
        "total": len(JOBS),
        "jobs": list(JOBS.values())
    }


@app.get("/api/download/{job_id}")
def download(job_id: str):
    job = JOBS.get(job_id)

    if not job:
        raise HTTPException(
            404,
            "Job not found."
        )

    if job["status"] != "completed" or not job["output_file"]:
        raise HTTPException(
            409,
            "Dubbed video is not ready."
        )

    path = OUTPUTS / Path(job["output_file"]).name

    if not path.is_file():
        raise HTTPException(
            404,
            "Output video not found."
        )

    return FileResponse(
        path,
        filename=path.name,
        media_type="video/mp4"
    )


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "DubVerse AI",
        "ffmpeg_available": shutil.which("ffmpeg") is not None,
        "active_jobs": len(JOBS)
    }
