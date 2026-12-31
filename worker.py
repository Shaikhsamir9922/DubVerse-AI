
import subprocess
from pathlib import Path
from faster_whisper import WhisperModel

UPLOADS = Path("uploads")
OUTPUTS = Path("outputs")

UPLOADS.mkdir(exist_ok=True)
OUTPUTS.mkdir(exist_ok=True)

model = None


def get_model():
    global model

    if model is None:
        model = WhisperModel(
            "tiny",
            device="cpu",
            compute_type="int8"
        )

    return model


def process_job(job):
    job_id = job["job_id"]
    video = UPLOADS / job["input_file"]

    if not video.exists():
        raise FileNotFoundError(str(video))

    audio = OUTPUTS / f"{job_id}_audio.wav"

    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-y",
            "-i", str(video),
            "-map", "0:a:0",
            "-vn",
            "-ac", "1",
            "-ar", "16000",
            "-c:a", "pcm_s16le",
            str(audio)
        ],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Audio extraction failed: " + result.stderr[-2000:]
        )

    job["progress"] = 35
    job["message"] = "Recognising speech with Whisper."

    whisper = get_model()

    segments, info = whisper.transcribe(
        str(audio),
        beam_size=1
    )

    transcript = []

    for segment in segments:
        transcript.append({
            "start": round(segment.start, 2),
            "end": round(segment.end, 2),
            "text": segment.text.strip()
        })

    transcript_path = OUTPUTS / f"{job_id}_transcript.txt"

    with transcript_path.open("w", encoding="utf-8") as file:
        for segment in transcript:
            file.write(
                f'{segment["start"]} - {segment["end"]}: '
                f'{segment["text"]}\n'
            )

    return {
        "job_id": job_id,
        "status": "transcribed",
        "audio_file": str(audio),
        "transcript_file": str(transcript_path),
        "detected_language": info.language,
        "segments": transcript
    }
