# Build a website ZIP as an Android APK

This workflow accepts either a static website ZIP or a frontend project ZIP and produces an installable **debug APK**.

## Supported inputs

- A direct HTTPS download URL for the ZIP.
- The ZIP must contain `index.html` at its root or under a wrapper folder.
- Static sites are copied directly.
- Projects with `package.json` must define a `build` script. Bun installs dependencies and runs that script. The generated output must be in `dist/` or `build/`.
- Vite projects are built with a relative asset base so bundled JS/CSS can load from Android's local assets.
- Maximum download size: 500 MiB. Maximum expanded size: 1 GiB.

## Run it

1. Open the repository's **Actions** tab.
2. Choose **Build Website ZIP to Android APK**.
3. Press **Run workflow**.
4. Paste the direct HTTPS ZIP URL.
5. Enter the app name and a valid Android package ID (for example `com.eloni.mytv`).
6. Wait for the workflow to finish.
7. Download the `eloni-website-debug-apk` artifact from the run and extract the APK.

## Output

- A generated Android Gradle project and native WebView Activity.
- A debug APK, verified with Android's `apksigner`.
- A GitHub Actions artifact retained for 3 days.

## Limitations

- This is a manual GitHub Actions build path. It is not yet connected to an ELONI APK BUILDER website upload button.
- The ZIP must be reachable through a direct HTTPS URL without sign-in.
- Output is debug-signed for testing, not a production release.
- Native Android features (camera, notifications, file chooser, push, custom permissions, deep links) are not automatically added.
- This packages the frontend only. Server code, SQLite databases, secrets, and backend services are not included in the APK. Features requiring the original Express/API backend will not work unless that backend is hosted separately and the frontend is configured to call it.
- Dependencies are installed with lifecycle scripts disabled. Some packages that require install-time native compilation may not be compatible with this build path.
- GitHub Actions usage limits and availability apply.

## Security

The workflow rejects unsafe ZIP paths, symbolic links, encrypted entries, duplicate paths, and oversized archives. It generates its own Android project rather than trusting Gradle files from the ZIP. It does not receive release-signing secrets.
