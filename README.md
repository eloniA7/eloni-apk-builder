# ELONI APK BUILDER

A mobile-first Android APK build service.

## Current scope

- Accept ZIP uploads containing valid Android Gradle projects.
- Validate the project structure before attempting a build.
- Build Android APK artifacts with Gradle and the Android SDK.
- Report build status, logs, artifact size, and SHA-256 checksum.

## Important limitations

This repository is the starting point for the builder. A successful upload or build request must not be presented as a completed APK build unless a real Android build has finished and an APK artifact has been verified.

Production deployment requires isolated, disposable build sandboxes for untrusted Gradle projects, authenticated job authorization, durable artifact storage, upload limits enforced at the infrastructure layer, and secure release signing. Never expose signing keys to build scripts.

Arbitrary ZIP files, websites, and non-Android projects cannot be converted into native Android APKs automatically. The ZIP must contain a valid Android Gradle project.
