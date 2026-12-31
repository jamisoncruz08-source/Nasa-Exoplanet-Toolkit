"""Offline session checks for the desktop interface."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from desktop_app import ToolkitWindow
from planet_sessions import load_session, save_session


class SessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "saved session.json"
        self.first = {"pl_name": "Kepler-22 b", "pl_bmasse": 9.1}
        self.second = {"pl_name": "Kepler-452 b", "pl_bmasse": 3.29}

    @patch("requests.get", side_effect=AssertionError("Unexpected network request"))
    def test_restart_offline(self, get):
        window = ToolkitWindow()
        window.remember(self.first)
        window.remember(self.second)
        window.display_comparison((self.second, self.first))
        window.remember(dict(self.first, pl_bmasse=10))
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(self.path), "")):
            window.save_session()
        window.close()
        restored = ToolkitWindow()
        self.addCleanup(restored.close)
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(self.path), "")):
            restored.open_session()
        self.assertEqual(restored.history_table.rowCount(), 2)
        self.assertEqual(restored.history["kepler-22 b"]["pl_bmasse"], 10)
        self.assertEqual(restored.compare_table.horizontalHeaderItem(1).text(), "Kepler-452 b")
        self.assertEqual(restored.compare_table.item(0, 2).text(), "9.1")
        restored.view_record(0, 0)
        self.assertEqual(restored.current_planet["pl_bmasse"], 10)
        get.assert_not_called()

    def test_bad_session_preserves_history(self):
        window = ToolkitWindow()
        self.addCleanup(window.close)
        window.remember(self.first)
        self.path.write_text("{}", encoding="utf-8")
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(self.path), "")), \
             patch.object(QMessageBox, "warning") as warning:
            window.open_session()
        warning.assert_called_once()
        self.assertEqual(list(window.history.values()), [self.first])

    def test_history_only_and_failed_write(self):
        save_session(self.path, {"a": self.first}, None)
        original = self.path.read_bytes()
        self.assertIsNone(load_session(self.path)[1])
        with patch.object(Path, "replace", side_effect=OSError("locked")), self.assertRaises(OSError):
            save_session(self.path, {"b": self.second}, None)
        self.assertEqual(self.path.read_bytes(), original)
