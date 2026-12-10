# Build a website ZIP as an Android APK

This workflow wraps a static website in a generated Android WebView app and produces a real, installable **debug APK**.

## Requirements

- A direct HTTPS download URL for the website ZIP.
- The ZIP must contain an `index.html` file. It may be in the ZIP root or inside one top-level folder.
- The site should use relative asset paths where possible. Files beside `index.html` are copied into the app's local WebView assets.
- Maximum download size: 500 MiB. Maximum expanded website size: 1 GiB.

## Run it

1. Open the repository's **Actions** tab.
2. Choose **Build Website ZIP to Android APK**.
3. Press **Run workflow**.
4. Paste the direct HTTPS ZIP URL.
5. Enter the app name and a valid Android package ID (for example `com.eloni.mytv`).
6. Wait for the workflow to finish successfully.
7. Open the run and download the `eloni-website-debug-apk` artifact. Extract the downloaded artifact ZIP to get the APK.

## What the workflow creates

- A generated Android Gradle project.
- A native Android Activity containing a WebView.
- Local website files under the app's assets directory.
- A debug APK, verified with Android's `apksigner`.
- A downloadable GitHub Actions artifact retained for 3 days.

## Limitations

- This workflow is an on-demand build path, not yet connected to the ELONI APK BUILDER website's upload button.
- The source ZIP must be reachable through a direct HTTPS URL from GitHub-hosted runners. A URL that requires signing in will not work.
- It creates a debug APK signed with the standard debug key. This is suitable for testing, not a production release.
- Native Android features such as camera, notifications, file chooser, push messaging, custom permissions, and deep links are not automatically added.
- Some websites depend on server-side APIs, cross-origin rules, or remote resources; packaging their files locally does not guarantee that every feature works offline.
- GitHub Actions usage limits and availability apply. This is not an unlimited build service.
- The workflow downloads and packages static files only. It does not execute scripts from the uploaded ZIP as Gradle build logic.

## Security

The workflow rejects unsafe ZIP paths, symbolic links, encrypted entries, duplicate paths, and oversized archives. It creates the Android Gradle project itself rather than trusting a supplied Gradle project. It does not receive release-signing secrets.
