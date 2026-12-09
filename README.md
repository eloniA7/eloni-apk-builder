# ELONI APK BUILDER

A mobile-first Android APK builder project.

## Repository status

The first worker scaffold is in place. It currently provides:

- `GET /health` — worker health check.
- `POST /v1/validate` — authenticated ZIP upload and Android Gradle project structure validation.
- `POST /v1/build` — deliberately disabled until a secure isolated build runner is connected.

## Current validation requirements

The uploaded ZIP must contain `settings.gradle` or `settings.gradle.kts`. The validator rejects unsafe archive paths and symbolic links. The configured upload limit defaults to 1 GiB, but actual limits also depend on the hosting platform, reverse proxy, and available disk space.

## Important: APK builds are not enabled yet

A successful validation is not an APK build. No APK artifact is produced by the current scaffold.

Before enabling builds, the project needs disposable, resource-limited and network-restricted sandboxes for untrusted Gradle scripts, authenticated job authorization, durable artifact storage, and secure release signing. Signing keys must never be exposed to build scripts.

Arbitrary ZIP files, websites, and non-Android projects cannot be converted automatically. The ZIP must contain a valid Android Gradle project.
