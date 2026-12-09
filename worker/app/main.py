from __future__ import annotations

import hmac
import os
import tempfile
import zipfile
from pathlib import PurePosixPath

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse

app = FastAPI(title="ELONI APK BUILDER Worker", version="0.2.0")

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(1024 * 1024 * 1024)))
MAX_ARCHIVE_ENTRIES = int(os.getenv("MAX_ARCHIVE_ENTRIES", "100000"))
MAX_UNPACKED_BYTES = int(os.getenv("MAX_UNPACKED_BYTES", str(4 * 1024 * 1024 * 1024)))
MAX_COMPRESSION_RATIO = float(os.getenv("MAX_COMPRESSION_RATIO", "200"))
API_TOKEN = os.getenv("ELONI_WORKER_TOKEN", "")


def require_token(token: str | None) -> None:
    if not API_TOKEN:
        raise HTTPException(status_code=503, detail="Worker authentication is not configured")
    if not isinstance(token, str) or not hmac.compare_digest(token.encode("utf-8"), API_TOKEN.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Invalid worker token")


def safe_zip_name(name: str) -> bool:
    if not name or "\x00" in name or "\\" in name:
        return False
    if name.startswith("/") or (len(name) >= 2 and name[1] == ":"):
        return False
    parts = name.rstrip("/").split("/")
    return all(part not in ("", ".", "..") for part in parts)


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
            if len(entries) > MAX_ARCHIVE_ENTRIES:
                raise HTTPException(status_code=413, detail="ZIP contains too many entries")

            settings_files: list[str] = []
            build_files: list[str] = []
            manifests: list[str] = []
            seen_names: set[str] = set()
            file_paths: set[str] = set()
            directory_paths: set[str] = set()
            unpacked_bytes = 0
            compressed_bytes = 0

            for entry in entries:
                name = entry.filename
                if not safe_zip_name(name):
                    raise HTTPException(status_code=400, detail="ZIP contains an unsafe file path")

                normalized = name.rstrip("/")
                if normalized in seen_names:
                    raise HTTPException(status_code=400, detail="ZIP contains duplicate file paths")
                seen_names.add(normalized)

                mode = (entry.external_attr >> 16) & 0xFFFF
                file_type = mode & 0o170000
                if file_type not in (0, 0o040000, 0o100000):
                    raise HTTPException(status_code=400, detail="ZIP contains an unsupported special file")
                if file_type == 0o120000:
                    raise HTTPException(status_code=400, detail="ZIP contains a symbolic link")
                if entry.is_dir():
                    directory_paths.add(normalized)
                else:
                    file_paths.add(normalized)
                if entry.flag_bits & 0x1:
                    raise HTTPException(status_code=400, detail="Encrypted ZIP entries are not supported")
                if entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    raise HTTPException(status_code=415, detail="ZIP uses an unsupported compression method")

                if not entry.is_dir():
                    unpacked_bytes += entry.file_size
                    compressed_bytes += max(entry.compress_size, 1)
                if unpacked_bytes > MAX_UNPACKED_BYTES:
                    raise HTTPException(status_code=413, detail="ZIP expands beyond the configured safety limit")

                base = PurePosixPath(name).name
                if base in ("settings.gradle", "settings.gradle.kts"):
                    settings_files.append(name)
                if base in ("build.gradle", "build.gradle.kts"):
                    build_files.append(name)
                if base == "AndroidManifest.xml" and "/src/main/" in f"/{name}":
                    manifests.append(name)

            # Reject file/directory prefix conflicts before any future extraction.
            for file_path in file_paths:
                parts = file_path.split("/")
                for index in range(1, len(parts)):
                    if "/".join(parts[:index]) in file_paths:
                        raise HTTPException(status_code=400, detail="ZIP contains a file/directory path conflict")
                if file_path in directory_paths:
                    raise HTTPException(status_code=400, detail="ZIP path is both a file and a directory")

            if unpacked_bytes / max(compressed_bytes, 1) > MAX_COMPRESSION_RATIO:
                raise HTTPException(status_code=413, detail="ZIP compression ratio exceeds the safety limit")

            if not settings_files:
                raise HTTPException(
                    status_code=422,
                    detail="No settings.gradle or settings.gradle.kts found; upload an Android Gradle project ZIP",
                )
            if not build_files:
                raise HTTPException(status_code=422, detail="No build.gradle or build.gradle.kts file was found")
            if not manifests:
                raise HTTPException(
                    status_code=422,
                    detail="No AndroidManifest.xml under a src/main directory was found",
                )

            settings_root = str(PurePosixPath(settings_files[0]).parent)
            if settings_root == ".":
                settings_root = ""
            return {
                "valid_gradle_container": True,
                "android_project_candidate": True,
                "project_root": settings_root,
                "entry_count": len(entries),
                "unpacked_bytes": unpacked_bytes,
                "settings_files": settings_files[:10],
                "build_files": build_files[:20],
                "manifest_files": manifests[:20],
            }
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid ZIP archive")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "eloni-apk-builder-worker", "version": "0.2.0"}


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
