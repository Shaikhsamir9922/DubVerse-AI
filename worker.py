
import subprocess
from pathlib import Path
from faster_whisper import WhisperModel
import argostranslate.package
import argostranslate.translate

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


def translate_to_hindi(text):
    installed = argostranslate.translate.get_installed_languages()

    english = next(
        (lang for lang in installed if lang.code == "en"),
        None
    )

    hindi = next(
        (lang for lang in installed if lang.code == "hi"),
        None
    )

    if english is None or hindi is None:
        argostranslate.package.update_package_index()
        packages = argostranslate.package.get_available_packages()

        package = next(
            (
                p for p in packages
                if p.from_code == "en" and p.to_code == "hi"
            ),
            None
        )

        if package is None:
            raise RuntimeError("English-to-Hindi model unavailable.")

        package_path = package.download()
        argostranslate.package.install_from_path(package_path)

        installed = argostranslate.translate.get_installed_languages()

        english = next(lang for lang in installed if lang.code == "en")
        hindi = next(lang for lang in installed if lang.code == "hi")

    return english.get_translation(hindi).translate(text)


def process_job(job):
    job_id = job["job_id"]
    video = UPLOADS / job["input_file"]

    if not video.exists():
        raise FileNotFoundError(str(video))

    audio = OUTPUTS / f"{job_id}_audio.wav"

    result = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-y",
            "-i", str(video),
            "-map", "0:a:0",
            "-vn", "-ac", "1",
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

    if info.language != "en":
        raise RuntimeError(
            "Current translation stage supports English input only. "
            f"Detected: {info.language}"
        )

    job["progress"] = 45
    job["message"] = "Translating speech into Hindi."

    translated = []

    for segment in transcript:
        translated.append({
            "start": segment["start"],
            "end": segment["end"],
            "original_text": segment["text"],
            "translated_text": translate_to_hindi(segment["text"])
        })

    translated_path = OUTPUTS / f"{job_id}_hindi.txt"

    with translated_path.open("w", encoding="utf-8") as file:
        for segment in translated:
            file.write(
                f'{segment["start"]} - {segment["end"]}: '
                f'{segment["translated_text"]}\n'
            )

    return {
        "job_id": job_id,
        "status": "translated",
        "audio_file": str(audio),
        "transcript_file": str(transcript_path),
        "translated_file": str(translated_path),
        "detected_language": info.language,
        "segments": transcript,
        "translated_segments": translated
    }
