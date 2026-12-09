from __future__ import annotations

import os
import tempfile
import zipfile
from pathlib import PurePosixPath
from typing import BinaryIO

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse

app = FastAPI(title="ELONI APK BUILDER Worker", version="0.1.0")

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(1024 * 1024 * 1024)))
API_TOKEN = os.getenv("ELONI_WORKER_TOKEN", "")


def require_token(token: str | None) -> None:
    if not API_TOKEN:
        raise HTTPException(status_code=503, detail="Worker authentication is not configured")
    if token != API_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid worker token")


def safe_zip_name(name: str) -> bool:
    if not name or "\x00" in name or "\\" in name:
        return False
    path = PurePosixPath(name)
    return not path.is_absolute() and all(part not in ("", ".", "..") for part in path.parts)


async def save_limited(upload: UploadFile) -> tuple[str, int]:
    fd, path = tempfile.mkstemp(prefix="eloni-upload-", suffix=".zip")
    total = 0
    try:
        with os.fdopen(fd, "wb") as out:
            while chunk := await upload.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="ZIP exceeds configured upload limit")
                out.write(chunk)
        if total == 0:
            raise HTTPException(status_code=400, detail="Uploaded ZIP is empty")
        return path, total
    except Exception:
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
        raise


def inspect_android_project(path: str) -> dict:
    try:
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
            if not entries:
                raise HTTPException(status_code=400, detail="ZIP contains no files")

            settings_files: list[str] = []
            for entry in entries:
                if not safe_zip_name(entry.filename.rstrip("/")):
                    raise HTTPException(status_code=400, detail="ZIP contains an unsafe file path")
                # Reject Unix symbolic links; they can escape an extraction directory.
                mode = (entry.external_attr >> 16) & 0xFFFF
                if (mode & 0o170000) == 0o120000:
                    raise HTTPException(status_code=400, detail="ZIP contains a symbolic link")
                base = PurePosixPath(entry.filename).name
                if base in ("settings.gradle", "settings.gradle.kts"):
                    settings_files.append(entry.filename)

            if not settings_files:
                raise HTTPException(
                    status_code=422,
                    detail="No settings.gradle or settings.gradle.kts found; upload an Android Gradle project ZIP",
                )

            return {
                "valid_gradle_container": True,
                "entry_count": len(entries),
                "settings_files": settings_files[:10],
            }
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid ZIP archive")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "eloni-apk-builder-worker", "version": "0.1.0"}


@app.post("/v1/validate")
async def validate_project(
    file: UploadFile = File(...),
    x_eloni_worker_token: str | None = Header(default=None),
) -> JSONResponse:
    require_token(x_eloni_worker_token)
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=415, detail="Upload a .zip Android project")
    path, size = await save_limited(file)
    try:
        result = inspect_android_project(path)
        return JSONResponse({
            "status": "validated",
            "filename": file.filename,
            "upload_bytes": size,
            **result,
            "build_status": "not_started",
            "message": "Project structure validated. APK builds are unavailable until an isolated build runner is configured.",
        })
    finally:
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass


@app.post("/v1/build")
async def build_project(
    x_eloni_worker_token: str | None = Header(default=None),
) -> JSONResponse:
    require_token(x_eloni_worker_token)
    raise HTTPException(
        status_code=503,
        detail="Build execution is disabled until disposable, resource-limited sandbox runners and durable artifact storage are configured.",
    )
