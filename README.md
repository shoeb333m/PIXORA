# PIXORA — Photo & Video Effects Studio

PIXORA is a local-first web app that turns uploaded photos and short videos into ASCII art, pixel mosaics, and monochrome dither artwork.

## Features

- Upload JPG, PNG, WEBP, MP4, MOV, and AVI files
- Four effects: ASCII, Pixel Mosaic, Color Pixels, and Dither
- Adjustable effect strength
- Side-by-side original and processed preview
- Download the finished image or video
- Temporary upload/output files are stored locally and can be cleared
- React + Vite frontend, FastAPI + OpenCV/Pillow backend

## Requirements

- Windows 10/11, macOS, or Linux
- Python 3.10+
- Node.js 20+
- FFmpeg installed and available as `ffmpeg` in your terminal (needed for browser-compatible H.264 video export)

## Run on Windows (PowerShell)

### 1. Extract the ZIP

Extract the `pixora` folder somewhere convenient, such as your Desktop.

### 2. Start the backend

Open a PowerShell terminal in the `pixora` folder and run:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

If PowerShell blocks activation, run this once in that terminal, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Keep this terminal open.

### 3. Start the website

Open a **second** PowerShell terminal in the `pixora` folder and run:

```powershell
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (normally `http://localhost:5173`).

## Run on macOS / Linux

Backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

## Important notes

- PIXORA currently processes files on the computer/server running the backend. It is not yet a public hosted service.
- Video processing is intentionally limited to 60 seconds and 100 MB per upload to avoid overloading a laptop.
- The backend uses FFmpeg to convert processed video to H.264 MP4 for browser playback. Install FFmpeg and ensure `ffmpeg -version` works.
- Uploaded files are kept in `backend/app/uploads` and results in `backend/app/outputs`. Remove their contents when you want to clear local files.
- Before deploying publicly, add authentication, rate limiting, cloud storage, background jobs, and stricter production CORS settings. Do not expose the development server directly to the internet.

## GitHub

Create a new GitHub repository named `pixora`, then upload the contents of this folder. Do not upload `.venv`, `node_modules`, personal videos, or generated exports. The included `.gitignore` excludes these.

## API

- `GET /api/health` — health check
- `POST /api/process` — multipart upload with `file`, `effect`, and `strength`
- `GET /outputs/<filename>` — processed file download/preview
