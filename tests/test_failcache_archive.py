# -*- coding: utf-8 -*-
"""W2-002: fail_archives 归档保留上限。"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app import failcache_service


class PruneArchivesTests(unittest.TestCase):
    def test_keeps_latest_n_by_name(self):
        old = failcache_service.FAIL_ARCHIVE_DIR
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            failcache_service.FAIL_ARCHIVE_DIR = root
            try:
                for i in range(12):
                    d = root / f"20260101_0000{i:02d}"
                    d.mkdir()
                    (d / "x.txt").write_text("x", encoding="utf-8")
                self.assertEqual(failcache_service.prune_archives(keep=10), 2)
                names = sorted(p.name for p in root.iterdir())
                self.assertEqual(len(names), 10)
                self.assertEqual(names[0], "20260101_000002")
            finally:
                failcache_service.FAIL_ARCHIVE_DIR = old

    def test_missing_dir_is_noop(self):
        old = failcache_service.FAIL_ARCHIVE_DIR
        with tempfile.TemporaryDirectory() as td:
            failcache_service.FAIL_ARCHIVE_DIR = Path(td) / "missing"
            try:
                self.assertEqual(failcache_service.prune_archives(), 0)
            finally:
                failcache_service.FAIL_ARCHIVE_DIR = old
