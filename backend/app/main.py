from __future__ import annotations

import shutil
import subprocess
import uuid
from pathlib import Path

import cv2
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from PIL import Image

from .effects import apply_effect

BASE = Path(__file__).resolve().parent
UPLOADS = BASE / "uploads"
OUTPUTS = BASE / "outputs"
UPLOADS.mkdir(exist_ok=True)
OUTPUTS.mkdir(exist_ok=True)
MAX_BYTES = 100 * 1024 * 1024
MAX_VIDEO_SECONDS = 60
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTS = {".mp4", ".mov", ".avi", ".m4v"}
EFFECTS = {"ascii", "pixel", "color", "dither"}

app = FastAPI(title="PIXORA API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.mount("/outputs", StaticFiles(directory=str(OUTPUTS)), name="outputs")


@app.get("/api/health")
def health():
    return {"status": "ok", "name": "PIXORA API"}


async def save_upload(file: UploadFile, destination: Path):
    size = 0
    with destination.open("wb") as target:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_BYTES:
                target.close()
                destination.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="File is larger than 100 MB.")
            target.write(chunk)
    if size == 0:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")


def process_image(source: Path, output: Path, effect: str, strength: int):
    try:
        with Image.open(source) as image:
            if image.width * image.height > 30_000_000:
                raise HTTPException(status_code=413, detail="Image dimensions are too large.")
            result = apply_effect(image, effect, strength)
            result.save(output, format="PNG", optimize=True)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not process this image: {exc}") from exc


def process_video(source: Path, output: Path, effect: str, strength: int):
    capture = cv2.VideoCapture(str(source))
    if not capture.isOpened():
        raise HTTPException(status_code=400, detail="Could not read this video. Try an MP4 file.")
    fps = capture.get(cv2.CAP_PROP_FPS) or 24.0
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = frame_count / fps if fps > 0 else 0
    if duration > MAX_VIDEO_SECONDS:
        capture.release()
        raise HTTPException(status_code=413, detail="Videos must be 60 seconds or shorter for this demo.")
    if width <= 0 or height <= 0:
        capture.release()
        raise HTTPException(status_code=400, detail="Video dimensions could not be read.")

    temp_video = output.with_name(output.stem + "_temp.mp4")
    writer = cv2.VideoWriter(str(temp_video), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
    if not writer.isOpened():
        capture.release()
        raise HTTPException(status_code=500, detail="Could not create the processed video.")
    try:
        processed = 0
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            transformed = apply_effect(Image.fromarray(rgb), effect, strength)
            out_frame = cv2.cvtColor(__import__("numpy").array(transformed), cv2.COLOR_RGB2BGR)
            writer.write(out_frame)
            processed += 1
        if processed == 0:
            raise HTTPException(status_code=400, detail="No readable frames were found in this video.")
    finally:
        capture.release()
        writer.release()

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        temp_video.replace(output)
        return "video/mp4", "This video was encoded with the OpenCV default codec. Install FFmpeg for best browser compatibility."
    command = [ffmpeg, "-y", "-i", str(temp_video), "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=300)
    temp_video.unlink(missing_ok=True)
    if result.returncode != 0:
        raise HTTPException(status_code=500, detail="FFmpeg could not encode the video. Check that FFmpeg is installed.")
    return "video/mp4", None


@app.post("/api/process")
async def process(file: UploadFile = File(...), effect: str = Form("ascii"), strength: int = Form(65)):
    suffix = Path(file.filename or "upload").suffix.lower()
    if suffix not in IMAGE_EXTS | VIDEO_EXTS:
        raise HTTPException(status_code=415, detail="Supported formats: JPG, PNG, WEBP, MP4, MOV, AVI, M4V.")
    if effect not in EFFECTS:
        raise HTTPException(status_code=400, detail="Choose a supported effect.")
    strength = max(10, min(100, strength))
    token = uuid.uuid4().hex
    source = UPLOADS / f"{token}{suffix}"
    output_suffix = ".png" if suffix in IMAGE_EXTS else ".mp4"
    output = OUTPUTS / f"pixora_{token}{output_suffix}"
    await save_upload(file, source)
    try:
        if suffix in IMAGE_EXTS:
            process_image(source, output, effect, strength)
            mime, note = "image/png", None
        else:
            mime, note = process_video(source, output, effect, strength)
        return {
            "success": True,
            "filename": output.name,
            "url": f"http://127.0.0.1:8000/outputs/{output.name}",
            "media_type": mime,
            "effect": effect,
            "note": note,
        }
    finally:
        source.unlink(missing_ok=True)
