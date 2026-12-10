# ELONI APK BUILDER — manual APK build

The website UI does not yet call a hosted build API. A free, on-demand build path is available through GitHub Actions for public HTTPS ZIP downloads.

## Run a build

1. Open the repository: https://github.com/eloniA7/eloni-apk-builder
2. Open **Actions**.
3. Select **Build Android APK**.
4. Choose **Run workflow**.
5. Paste a direct HTTPS download URL for a ZIP containing an Android Gradle project, and choose Debug or Release.
6. When the run completes, open the run and download the `eloni-apk-debug` or `eloni-apk-release` artifact.

The ZIP must contain a Gradle wrapper (`gradlew`), `settings.gradle` or `settings.gradle.kts`, and an Android module manifest under `src/main/AndroidManifest.xml`.

## Important limitations

- This is a manual workflow, not an API connected to the website's upload button.
- The ZIP must be downloadable from a direct HTTPS URL accessible to GitHub-hosted runners. Private files requiring credentials are not supported.
- Release output is not signed with your private key. It is an unsigned release APK; do not distribute it as a production release.
- Artifacts are retained for 3 days.
- Android Gradle build scripts and plugins execute code. The workflow uses a disposable GitHub-hosted runner, has read-only repository permissions, and provides no deployment or signing secrets. Network access during the build is not restricted, so only build projects you trust.
- The workflow is subject to GitHub Actions usage limits and availability. It is not a guaranteed unlimited free build service.
- This workflow does not provide the website with upload progress, build status, or a download button. Those require a separately hosted API and artifact storage.
