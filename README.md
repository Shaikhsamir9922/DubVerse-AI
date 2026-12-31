# DubVerse AI — free-first online dubbing website

This repository is a responsive web interface and FastAPI upload service. It is a **starter**, not a falsely advertised finished AI dubbing engine: uploads work, but translation, speaker-voice preservation, speech synthesis and lip-sync require a GPU worker.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload
```

Open http://127.0.0.1:8000

Or use Docker:

```bash
docker build -t dubverse-ai .
docker run --rm -p 8000:8000 dubverse-ai
```

## What must be connected for real dubbing

A production job worker needs to:
1. Extract audio and separate speech/background audio.
2. Transcribe speech with timestamps and identify speakers.
3. Translate each segment to the selected language.
4. Create a target-language voice matching the original speaker (voice cloning requires explicit consent).
5. Fit speech timing to the original segments.
6. Run a licensed lip-sync model, then mux the generated video with preserved background audio.
7. Store the MP4 in `outputs/` and expose job status/download endpoints.

The `/api/dub` endpoint currently validates and stores uploads, then returns `needs_ai_worker`. It deliberately does **not** return a fake dubbed file.

## Free hosting reality

A static/free web host can serve the interface, but sustained AI video generation and lip-sync generally need a GPU. A practical free-first setup is:
- Deploy this FastAPI app on a host that supports containers.
- Run the AI worker on a computer you control or an eligible free GPU notebook/runtime.
- Connect the worker to the app through an authenticated job queue/API.
- Add upload limits, automatic file deletion, private storage and rate limits before public launch.

Free tiers and GPU availability change. Unlimited public dubbing at no cost cannot be guaranteed.

## Privacy and voice rights

Only upload videos you own or have permission to process. Only clone a person's voice with their informed permission. Add a clear consent step, retention policy and deletion control before opening the service to the public.
