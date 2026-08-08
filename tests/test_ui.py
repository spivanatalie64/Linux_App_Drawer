"""UI-level regression tests (need a QApplication; use QT_QPA_PLATFORM=offscreen)."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from app_drawer.apps import scan_apps
from app_drawer.config import Config
from app_drawer.ui.theme import build_qss
from app_drawer.ui.window import MainWindow


def _app() -> QApplication:
    inst = QApplication.instance()
    if inst is None:
        inst = QApplication(sys.argv)
        inst.setStyleSheet(build_qss())
    return inst


class TestBottomBarSync(unittest.TestCase):
    """The dot indicator must track the grid page count.

    Regression: the grid builds pages asynchronously (it ignores set_tiles
    until it has a real size), so the initial set_count(0) was never corrected
    and the bottom bar showed zero dots. pageChanged must re-sync the count.
    """

    @classmethod
    def setUpClass(cls):
        _app()

    def _make_window(self) -> MainWindow:
        apps = scan_apps()
        tmp = tempfile.mkdtemp()
        cfg = Config(os.path.join(tmp, "config.json"))
        w = MainWindow(cfg, apps)
        w.resize(880, 720)
        w.show()
        # let the resize/build settle
        w._grid._on_resize_done(0)
        return w

    def test_dots_match_page_count(self):
        w = self._make_window()
        self.assertGreater(w._grid.page_count, 1)
        # after the page-changed signal fires, dots must be re-counted
        w._grid.pageChanged.emit(w._grid.current_page)
        self.assertEqual(len(w._dots._dots), w._grid.page_count)
        self.assertTrue(w._dots._dots[w._grid.current_page].isChecked())
        w.close()

    def test_dots_survive_search(self):
        w = self._make_window()
        w._search.setText("firefox")
        w.rebuild_current_view()
        w._grid.pageChanged.emit(w._grid.current_page)
        self.assertEqual(len(w._dots._dots), w._grid.page_count)
        w.close()

    def test_nav_buttons_have_icons(self):
        w = self._make_window()
        self.assertFalse(w._prev_btn.icon().isNull())
        self.assertFalse(w._next_btn.icon().isNull())
        # disabled-state pixmap exists so arrows fade at the edges
        self.assertFalse(
            w._prev_btn.icon().pixmap(28, 28, w._prev_btn.icon().Mode.Disabled).isNull()
        )
        w.close()


if __name__ == "__main__":
    unittest.main()
