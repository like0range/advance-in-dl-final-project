"""Regression checks for archive validation and experiment configuration."""

import io
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from experiment_io import detector_run, yolo11_run
from graph_archive_io import handoff_root, image_scale


class HelperTests(unittest.TestCase):
    def test_run_overrides(self):
        with patch.dict(os.environ, DETECTOR_TEST_RUN="custom", YOLO11_RUN="second"):
            self.assertEqual(detector_run(), Path("custom"))
            self.assertEqual(yolo11_run(), "second")

    def test_ambiguous_manifest(self):
        with ZipFile(io.BytesIO(), "w") as archive:
            archive.writestr("manifest.json", "{}")
            self.assertEqual(handoff_root(archive), "")
            archive.writestr("stale/manifest.json", "{}")
            with self.assertRaisesRegex(ValueError, "exactly one"):
                handoff_root(archive)

    def test_truncated_png(self):
        with ZipFile(io.BytesIO(), "w") as archive:
            archive.writestr("bad.png", b"\x89PNG\r\n\x1a\n")
            with self.assertRaisesRegex(ValueError, "bad.png"):
                image_scale(archive, "bad.png", 1024)
