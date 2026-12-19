import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from media_integrity.core import (
    MediaError, compare_files, generate_demo, inspect_file, report, write_report, MAX_BYTES
)


class MediaIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.original, self.copy, self.changed = generate_demo(self.root / "demo")

    def test_hash_matches_independent_hashlib(self):
        item = inspect_file(self.original)
        self.assertEqual(item["sha256"], hashlib.sha256(self.original.read_bytes()).hexdigest())
        self.assertEqual(item["size_bytes"], self.original.stat().st_size)
        self.assertEqual(item["metadata"]["status"], "not_requested")
        self.assertNotIn(str(self.root), json.dumps(item))

    def test_byte_identical_pair(self):
        result = compare_files(self.original, self.copy)
        self.assertTrue(result["sha256_and_size_match"])
        self.assertIsNone(result["metadata_sections_differing"])

    def test_changed_sample_same_size_but_different_hash(self):
        result = compare_files(self.original, self.changed)
        self.assertFalse(result["sha256_and_size_match"])
        self.assertEqual(result["first"]["size_bytes"], result["second"]["size_bytes"])
        self.assertNotEqual(result["first"]["sha256"], result["second"]["sha256"])

    def test_url_invalid_signature_and_extension(self):
        bad = self.root / "bad.wav"
        bad.write_bytes(b"not a wave")
        unknown = self.root / "bad.exe"
        unknown.write_bytes(self.original.read_bytes())
        for source in (bad, unknown, "https://example.invalid/media.wav", self.root):
            with self.subTest(source=source), self.assertRaises(MediaError):
                inspect_file(source)

    def test_size_limits(self):
        empty = self.root / "empty.wav"
        empty.touch()
        large = self.root / "large.wav"
        with large.open("wb") as file:
            file.truncate(MAX_BYTES + 1)
        for path in (empty, large):
            with self.assertRaises(MediaError):
                inspect_file(path)

    @unittest.skipUnless(hasattr(os, "symlink"), "no symlink support")
    def test_symlink_rejected(self):
        link = self.root / "linked.wav"
        try:
            link.symlink_to(self.original)
        except OSError:
            self.skipTest("cannot create symlinks")
        with self.assertRaises(MediaError):
            inspect_file(link)

    @unittest.skipUnless(shutil.which("ffprobe"), "optional ffprobe unavailable")
    def test_real_ffprobe_and_metadata_same_for_changed_sample(self):
        result = compare_files(self.original, self.changed, probe=True)
        meta = result["first"]["metadata"]
        self.assertEqual(meta["status"], "ok")
        self.assertEqual(meta["streams"][0]["codec_type"], "audio")
        self.assertEqual(meta["streams"][0]["sample_rate"], "8000")
        self.assertEqual(meta["streams"][0]["channels"], 1)
        self.assertEqual(result["metadata_sections_differing"], [])
        self.assertFalse(result["sha256_and_size_match"])

    def test_ffprobe_unavailable_and_timeout(self):
        with patch("media_integrity.core.shutil.which", return_value=None):
            self.assertEqual(inspect_file(self.original,probe=True)["metadata"]["status"], "unavailable")
        with patch("media_integrity.core.shutil.which", return_value="/fake/ffprobe"):
            with patch("media_integrity.core.subprocess.run", side_effect=subprocess.TimeoutExpired("ffprobe", 10)):
                self.assertEqual(inspect_file(self.original,probe=True)["metadata"]["status"], "failed")

    def test_report_refuses_overwrite(self):
        output = self.root / "report.json"
        payload = report(inspect_file(self.original), "inspect")
        exported = write_report(payload, output)
        self.assertEqual(json.loads(exported), json.loads(output.read_text()))
        with self.assertRaises(MediaError):
            write_report(payload, output)
        with self.assertRaises(MediaError):
            write_report(payload, self.root / "report.txt")

    def test_demo_refuses_overwrite(self):
        with self.assertRaises(MediaError):
            generate_demo(self.original.parent)

    def test_cli_end_to_end(self):
        target = self.root / "audit.json"
        result = subprocess.run([sys.executable,"-m","media_integrity","compare",str(self.original),str(self.changed),
                                 "--output",str(target)], capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertFalse(payload["result"]["sha256_and_size_match"])
        self.assertEqual(payload, json.loads(target.read_text()))
        self.assertEqual(payload["operation"], "compare")
        failed = subprocess.run([sys.executable,"-m","media_integrity","inspect","missing.wav"],
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(failed.returncode, 2)


if __name__ == "__main__":
    unittest.main()
