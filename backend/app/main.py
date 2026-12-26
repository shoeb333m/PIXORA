from __future__ import annotations

import subprocess
import uuid
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageSequence
from pillow_heif import register_heif_opener

from .effects import apply_effect

# Pillow + pillow-heif provide decoding for common raster formats and HEIC/HEIF/AVIF.
register_heif_opener()

BASE = Path(__file__).resolve().parent
UPLOADS = BASE / "uploads"
OUTPUTS = BASE / "outputs"
UPLOADS.mkdir(exist_ok=True)
OUTPUTS.mkdir(exist_ok=True)

MAX_BYTES = 100 * 1024 * 1024
MAX_VIDEO_SECONDS = 60
MAX_IMAGE_PIXELS = 30_000_000
MAX_ANIMATED_FRAMES = 300
MAX_ANIMATED_TOTAL_PIXELS = 150_000_000

# Extensions are an upload filter, not a guarantee that every codec can be decoded.
IMAGE_EXTS = {
    ".jpg", ".jpeg", ".jpe", ".jfif", ".jif",
    ".png", ".apng", ".webp", ".gif", ".bmp",
    ".tif", ".tiff", ".heic", ".heif", ".avif",
    ".ico", ".icns", ".tga", ".pcx", ".ppm", ".pgm", ".pbm", ".pnm", ".dds",
}

# FFmpeg is used to normalize these containers/codecs before frame processing.
VIDEO_EXTS = {
    ".mp4", ".m4v", ".mov", ".avi", ".mkv", ".webm",
    ".wmv", ".flv", ".f4v", ".3gp", ".3g2",
    ".mpeg", ".mpg", ".mpe", ".m1v", ".m2v",
    ".mts", ".m2ts", ".ts", ".vob", ".ogv", ".ogg",
    ".asf", ".mxf",
}

EFFECTS = {"ascii", "pixel", "color", "dither"}
app = FastAPI(title="PIXORA API", version="1.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.mount("/outputs", StaticFiles(directory=str(OUTPUTS)), name="outputs")


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "name": "PIXORA API",
        "image_formats": sorted(x.lstrip(".") for x in IMAGE_EXTS),
        "video_formats": sorted(x.lstrip(".") for x in VIDEO_EXTS),
        "max_upload_mb": MAX_BYTES // (1024 * 1024),
        "max_video_seconds": MAX_VIDEO_SECONDS,
    }


async def save_upload(file: UploadFile, destination: Path):
    size = 0
    try:
        with destination.open("wb") as target:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(status_code=413, detail="File is larger than 100 MB.")
                target.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise

    if size == 0:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")


def _check_image_dimensions(image: Image.Image):
    width, height = image.size
    if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
        raise HTTPException(
            status_code=413,
            detail="Image dimensions are too large. Maximum is 30 megapixels per frame.",
        )


def process_image(source: Path, output: Path, effect: str, strength: int):
    """Process static images and preserve animation for GIF/APNG/animated WebP."""
    try:
        with Image.open(source) as image:
            _check_image_dimensions(image)
            frame_count = getattr(image, "n_frames", 1)
            is_animated = bool(getattr(image, "is_animated", False)) and frame_count > 1

            if not is_animated:
                result = apply_effect(image, effect, strength)
                result.save(output, format="PNG", optimize=True)
                return "image/png", None, output.name

            if frame_count > MAX_ANIMATED_FRAMES:
                raise HTTPException(
                    status_code=413,
                    detail=f"Animated images are limited to {MAX_ANIMATED_FRAMES} frames.",
                )

            frames = []
            durations = []
            total_pixels = 0
            for frame in ImageSequence.Iterator(image):
                _check_image_dimensions(frame)
                total_pixels += frame.width * frame.height
                if total_pixels > MAX_ANIMATED_TOTAL_PIXELS:
                    raise HTTPException(
                        status_code=413,
                        detail="This animation is too large to process. Try a shorter or smaller animation.",
                    )
                frames.append(apply_effect(frame.copy(), effect, strength).convert("RGB"))
                durations.append(max(20, int(frame.info.get("duration", image.info.get("duration", 100)) or 100)))

            if not frames:
                raise HTTPException(status_code=400, detail="No readable frames were found in this image.")

            animated_output = output.with_suffix(".gif")
            loop = int(image.info.get("loop", 0))
            frames[0].save(
                animated_output,
                format="GIF",
                save_all=True,
                append_images=frames[1:],
                duration=durations,
                loop=loop,
                disposal=2,
                optimize=False,
            )
            return "image/gif", "Animation preserved. Animated images are exported as GIF.", animated_output.name

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="PIXORA could not decode this image. It may use an unsupported format or be damaged.",
        ) from exc


def _run_ffmpeg(command: list[str], timeout: int, error_message: str):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(status_code=408, detail="Video conversion took too long. Try a shorter video.") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=error_message) from exc
    if result.returncode != 0:
        detail = (result.stderr or "").strip().splitlines()
        reason = detail[-1] if detail else error_message
        raise HTTPException(status_code=415, detail=f"{error_message} {reason[-350:]}")
    return result


def process_video(source: Path, output: Path, effect: str, strength: int):
    """Normalize supported containers/codecs with FFmpeg, then process every frame."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    normalized = output.with_name(output.stem + "_normalized.mp4")
    temp_video = output.with_name(output.stem + "_temp.mp4")
    capture = None
    writer = None

    try:
        # Normalizing first makes decoding much more consistent across MOV/MKV/AVI/etc.
        _run_ffmpeg(
            [
                ffmpeg, "-y", "-i", str(source),
                "-map", "0:v:0", "-an", "-sn", "-dn",
                "-t", str(MAX_VIDEO_SECONDS + 1),
                "-vf", "scale=1920:1920:force_original_aspect_ratio=decrease:force_divisible_by=2",
                "-c:v", "mpeg4", "-q:v", "5",
                str(normalized),
            ],
            timeout=240,
            error_message="PIXORA could not decode this video. Its codec may not be supported.",
        )

        capture = cv2.VideoCapture(str(normalized))
        if not capture.isOpened():
            raise HTTPException(status_code=415, detail="Could not read this video after conversion.")

        fps = capture.get(cv2.CAP_PROP_FPS) or 24.0
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0

        if duration > MAX_VIDEO_SECONDS:
            raise HTTPException(
                status_code=413,
                detail=f"Videos must be {MAX_VIDEO_SECONDS} seconds or shorter.",
            )
        if width <= 0 or height <= 0:
            raise HTTPException(status_code=400, detail="Video dimensions could not be read.")

        writer = cv2.VideoWriter(
            str(temp_video),
            cv2.VideoWriter_fourcc(*"mp4v"),
            fps,
            (width, height),
        )
        if not writer.isOpened():
            raise HTTPException(status_code=500, detail="Could not create the processed video.")

        processed = 0
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            transformed = apply_effect(Image.fromarray(rgb), effect, strength)
            out_frame = cv2.cvtColor(np.asarray(transformed), cv2.COLOR_RGB2BGR)
            writer.write(out_frame)
            processed += 1

        if processed == 0:
            raise HTTPException(status_code=400, detail="No readable frames were found in this video.")

        capture.release()
        capture = None
        writer.release()
        writer = None

        _run_ffmpeg(
            [
                ffmpeg, "-y", "-i", str(temp_video),
                "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(output),
            ],
            timeout=300,
            error_message="Could not encode the processed video as MP4.",
        )
        return "video/mp4", None, output.name

    finally:
        if capture is not None:
            capture.release()
        if writer is not None:
            writer.release()
        normalized.unlink(missing_ok=True)
        temp_video.unlink(missing_ok=True)


@app.post("/api/process")
async def process(
    file: UploadFile = File(...),
    effect: str = Form("ascii"),
    strength: int = Form(65),
):
    suffix = Path(file.filename or "upload").suffix.lower()
    if suffix not in IMAGE_EXTS | VIDEO_EXTS:
        raise HTTPException(
            status_code=415,
            detail="Unsupported file type. Try a common image format (JPG, PNG, GIF, WEBP, HEIC, AVIF, TIFF, BMP) or video format (MP4, MOV, MKV, AVI, WEBM).",
        )
    if effect not in EFFECTS:
        raise HTTPException(status_code=400, detail="Choose a supported effect.")

    strength = max(10, min(100, strength))
    token = uuid.uuid4().hex
    source = UPLOADS / f"{token}{suffix}"
    is_image = suffix in IMAGE_EXTS
    output = OUTPUTS / f"pixora_{token}{'.png' if is_image else '.mp4'}"

    await save_upload(file, source)
    try:
        if is_image:
            mime, note, filename = process_image(source, output, effect, strength)
        else:
            mime, note, filename = process_video(source, output, effect, strength)

        return {
            "success": True,
            "filename": filename,
            "url": f"/outputs/{filename}",
            "media_type": mime,
            "effect": effect,
            "note": note,
        }
    finally:
        source.unlink(missing_ok=True)
