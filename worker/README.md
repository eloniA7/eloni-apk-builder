# Worker setup

## Local development

Run from the `worker` directory:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export ELONI_WORKER_TOKEN='use-a-long-random-secret'
uvicorn app.main:app --host 127.0.0.1 --port 8080
```

Health check:

```bash
curl http://127.0.0.1:8080/health
```

Validate a ZIP:

```bash
curl -X POST http://127.0.0.1:8080/v1/validate \
  -H "X-ELONI-WORKER-TOKEN: $ELONI_WORKER_TOKEN" \
  -F "file=@android-project.zip"
```

## Tests

From the `worker` directory:

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## Configuration

- `ELONI_WORKER_TOKEN`: required shared service token. Store it as a hosting secret; never commit a real token.
- `MAX_UPLOAD_BYTES`: maximum uploaded ZIP bytes (default 1 GiB).
- `MAX_ARCHIVE_ENTRIES`: maximum number of ZIP entries (default 100,000).
- `MAX_UNPACKED_BYTES`: maximum declared uncompressed bytes (default 4 GiB).
- `MAX_COMPRESSION_RATIO`: maximum aggregate expansion ratio (default 200).

Hosting proxy/body limits and available disk space may be lower than these application limits.

## Build status and security boundary

`POST /v1/build` intentionally returns HTTP 503. This service does not execute Gradle and does not create APK files.

Do not enable arbitrary Gradle execution in this API container. Android Gradle projects execute build scripts and plugins that must be treated as untrusted code. A production build system needs a disposable sandbox per job with CPU, memory, disk, process and time limits; restricted network egress; no access to API tokens or signing secrets; and cleanup after each job.

Use a separate artifact store with authorization and expiry for completed APKs. Release signing should happen in a separate trusted signing step, never inside the untrusted build sandbox.
