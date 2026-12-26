# PIXORA — Photo, Animation & Video Effects Studio

PIXORA turns uploaded media into ASCII art, monochrome pixel art, color mosaics, and dither artwork.

## Supported uploads

### Images
JPG/JPEG/JPE/JFIF/JIF, PNG/APNG, WEBP, GIF, BMP, TIFF/TIF, HEIC/HEIF, AVIF, ICO/ICNS, TGA, PCX, PPM/PGM/PBM/PNM, and DDS (subject to the installed Pillow decoder support).

- Animated GIF, APNG, and animated WEBP are processed frame-by-frame and exported as an animated GIF.
- Static images are exported as PNG.
- Multi-page TIFF and other multi-frame formats that Pillow does not identify as animations are processed as a single image/frame.
- HEIC/HEIF/AVIF decoding is provided by `pillow-heif`.

### Videos
MP4, M4V, MOV, AVI, MKV, WEBM, WMV, FLV, F4V, 3GP, 3G2, MPEG/MPG, MPE, M1V, M2V, MTS, M2TS, TS, VOB, OGV/OGG, ASF, and MXF.

FFmpeg normalizes the uploaded video before PIXORA processes its frames. Output videos are MP4 (H.264).

**Important:** no application can guarantee every format ever created. A file may still fail if it is damaged, encrypted, uses an unsupported codec, or has a format/codec combination the installed decoders cannot read. The file extension alone does not guarantee compatibility.

## Limits

- Maximum upload size: 100 MB.
- Maximum video duration: 60 seconds.
- Maximum static image size: 30 megapixels.
- Animated images: up to 300 frames and 150 megapixels total across frames.
- Video is resized to fit within 1920 × 1920 before processing to keep server memory use manageable.

## Features

- Drag-and-drop or browse to upload.
- Four effects: ASCII, Pixel Mono, Color Pixels, and Dither.
- Adjustable effect strength.
- Original and processed previews.
- Download processed output.
- Animated image frame preservation.
- FFmpeg-based video normalization.

## Requirements

- Python 3.10+
- Node.js 20+
- Backend dependencies in `backend/requirements.txt`

The backend uses `imageio-ffmpeg` to provide an FFmpeg executable. On some hosting platforms, system FFmpeg may be preferable; verify that the deployed service can execute FFmpeg.

## Run locally on Windows

Open PowerShell in the `pixora` project folder.

### 1. Install and start the backend

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

If PowerShell blocks activation, run this in that terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Keep the backend terminal open.

### 2. Install and start the frontend

Open a second PowerShell terminal in the `pixora` folder:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL Vite prints (normally `http://localhost:5173`).

## Deployment

PIXORA has two separately deployed parts:

1. **Frontend:** deploy the `frontend` folder to Netlify. The included `netlify.toml` builds it with `npm ci --include=dev && npm run build`.
2. **Backend:** deploy the `backend` folder to a Python host such as Render, with the start command:
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

The production frontend currently points to:

`https://pixora-backend-2jj8.onrender.com`

If your backend URL changes, update the `API` constant in `frontend/src/App.jsx` and redeploy the frontend.

**Important:** pushing updated code to GitHub does not automatically update both services unless both Netlify and the backend host are connected to the repository with automatic deploys enabled. After changing the backend, confirm its `/api/health` endpoint reports version 1.2.0 and the expanded format lists. Then test the live frontend with a JPG, an animated GIF, a HEIC/AVIF image if available, and a short MP4/MOV.

For a public production service, add authentication, rate limiting, background jobs, persistent object storage, cleanup policies, and stricter CORS rules. Uploaded files and results are temporary files on the backend host; ephemeral hosting filesystems may be cleared during redeploys or restarts.

## API

- `GET /api/health` — health check and supported format lists.
- `POST /api/process` — multipart upload with `file`, `effect`, and `strength`.
- `GET /outputs/<filename>` — processed output.

## GitHub hygiene

Do not commit `.venv`, `node_modules`, generated uploads, generated outputs, secrets, or personal media. These are excluded by `.gitignore`.
