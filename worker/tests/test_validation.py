import os
import tempfile
import unittest
import zipfile

from app import main
from app.main import inspect_android_project, require_token, safe_zip_name
from fastapi import HTTPException
from unittest.mock import patch


class ZipPathTests(unittest.TestCase):
    def test_accepts_normal_relative_paths(self):
        self.assertTrue(safe_zip_name("app/src/main/AndroidManifest.xml"))
        self.assertTrue(safe_zip_name("app/"))

    def test_rejects_traversal_and_absolute_paths(self):
        for name in ("../secret", "app/../../secret", "/etc/passwd", "C:/Windows/file", "app\\file"):
            with self.subTest(name=name):
                self.assertFalse(safe_zip_name(name))


class ArchiveInspectionTests(unittest.TestCase):
    def make_zip(self, entries):
        handle, path = tempfile.mkstemp(suffix=".zip")
        os.close(handle)
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
            for name, data in entries:
                archive.writestr(name, data)
        self.addCleanup(lambda: os.path.exists(path) and os.unlink(path))
        return path

    def test_recognizes_gradle_project(self):
        path = self.make_zip([
            ("settings.gradle", "rootProject.name='Demo'"),
            ("build.gradle", "plugins {}"),
            ("app/build.gradle", "plugins {}"),
            ("app/src/main/AndroidManifest.xml", "<manifest />"),
        ])
        result = inspect_android_project(path)
        self.assertTrue(result["valid_gradle_container"])
        self.assertEqual(result["entry_count"], 4)
        self.assertTrue(result["android_project_candidate"])

    def test_rejects_archive_without_gradle_settings(self):
        path = self.make_zip([("README.txt", "not an Android project")])
        with self.assertRaises(HTTPException) as caught:
            inspect_android_project(path)
        self.assertEqual(caught.exception.status_code, 422)

    def test_rejects_gradle_archive_without_android_manifest(self):
        path = self.make_zip([
            ("settings.gradle", "rootProject.name='Demo'"),
            ("app/build.gradle", "plugins {}"),
        ])
        with self.assertRaises(HTTPException) as caught:
            inspect_android_project(path)
        self.assertEqual(caught.exception.status_code, 422)

    def test_rejects_traversal_entry(self):
        path = self.make_zip([
            ("settings.gradle", "rootProject.name='Demo'"),
            ("../escape.txt", "unsafe"),
        ])
        with self.assertRaises(HTTPException) as caught:
            inspect_android_project(path)
        self.assertEqual(caught.exception.status_code, 400)

    def test_rejects_file_directory_conflict(self):
        path = self.make_zip([
            ("settings.gradle", "rootProject.name='Demo'"),
            ("app", "this is a file"),
            ("app/src/main/AndroidManifest.xml", "<manifest />"),
        ])
        with self.assertRaises(HTTPException) as caught:
            inspect_android_project(path)
        self.assertEqual(caught.exception.status_code, 400)

    def test_rejects_duplicate_normalized_paths(self):
        path = self.make_zip([
            ("settings.gradle", "rootProject.name='Demo'"),
            ("app/", ""),
            ("app", "file"),
        ])
        with self.assertRaises(HTTPException) as caught:
            inspect_android_project(path)
        self.assertEqual(caught.exception.status_code, 400)

    def test_rejects_special_file_entries(self):
        handle, path = tempfile.mkstemp(suffix=".zip")
        os.close(handle)
        self.addCleanup(lambda: os.path.exists(path) and os.unlink(path))
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("settings.gradle", "rootProject.name='Demo'")
            special = zipfile.ZipInfo("app/device-node")
            special.create_system = 3
            special.external_attr = (0o020600 << 16)
            archive.writestr(special, "not allowed")
        with self.assertRaises(HTTPException) as caught:
            inspect_android_project(path)
        self.assertEqual(caught.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()


class WorkerAuthenticationTests(unittest.TestCase):
    def test_authentication_fails_closed_when_secret_is_missing(self):
        with patch.object(main, "API_TOKEN", ""):
            with self.assertRaises(HTTPException) as caught:
                require_token("anything")
        self.assertEqual(caught.exception.status_code, 503)

    def test_rejects_incorrect_worker_token(self):
        with patch.object(main, "API_TOKEN", "correct-secret"):
            with self.assertRaises(HTTPException) as caught:
                require_token("incorrect-secret")
        self.assertEqual(caught.exception.status_code, 401)

    def test_accepts_correct_worker_token(self):
        with patch.object(main, "API_TOKEN", "correct-secret"):
            self.assertIsNone(require_token("correct-secret"))
