
import os
import subprocess
from pathlib import Path

UPLOADS = Path("uploads")
OUTPUTS = Path("outputs")

UPLOADS.mkdir(exist_ok=True)
OUTPUTS.mkdir(exist_ok=True)

def extract_audio(video_path, job_id):
    audio_path = OUTPUTS / f"{job_id}_audio.wav"

    subprocess.run([
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        str(audio_path)
    ], check=True)

    return audio_path

def process_job(job):
    job_id = job["job_id"]
    video = UPLOADS / job["input_file"]

    if not video.exists():
        raise FileNotFoundError(video)

    audio = extract_audio(video, job_id)

    return {
        "job_id": job_id,
        "status": "audio_extracted",
        "audio_file": str(audio),
        "message": "Audio extracted. Speech recognition and translation are next."
    }
