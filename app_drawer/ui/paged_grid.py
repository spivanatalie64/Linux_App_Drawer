"""Android-style paged grid: apps arranged into pages that slide horizontally.

Wheel up/down, page keys, or the dot indicator flips between pages. The whole
strip of pages lives in one viewport and we animate the viewport position, which
gives the real Android drawer slide feel.
"""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, Qt, Signal
from PySide6.QtWidgets import QGridLayout, QWidget

from .theme import GRID_MARGIN, GRID_SPACING, TILE_H, TILE_W


class PagedGrid(QWidget):
    pageChanged = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._tiles: list[QWidget] = []
        self._pages: list[QWidget] = []
        self._current = 0
        self._anim: QPropertyAnimation | None = None
        self._resize_timer = None

        self._viewport = QWidget(self)
        self._viewport.setObjectName("pagedViewport")

    # ---------- public API ----------
    @property
    def page_count(self) -> int:
        return len(self._pages)

    @property
    def current_page(self) -> int:
        return self._current

    def set_tiles(self, tiles: list[QWidget]) -> None:
        self._tiles = list(tiles)
        self._rebuild()

    def go_to_page(self, index: int, animate: bool = True) -> None:
        if not self._pages:
            return
        index = max(0, min(len(self._pages) - 1, index))
        if index == self._current:
            return
        self._current = index
        self.pageChanged.emit(index)
        if animate:
            anim = QPropertyAnimation(self._viewport, b"pos", self)
            anim.setDuration(230)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.setStartValue(QPoint(self._viewport.x(), 0))
            anim.setEndValue(QPoint(self._target_x(), 0))
            self._anim = anim
            anim.start()
        else:
            self._viewport.move(self._target_x(), 0)

    def next_page(self) -> None:
        self.go_to_page(self._current + 1)

    def prev_page(self) -> None:
        self.go_to_page(self._current - 1)

    # ---------- internals ----------
    def _target_x(self) -> int:
        return -self._current * self.width()

    def _geometry_for(self) -> tuple[int, int]:
        cols = max(1, (self.width() - 2 * GRID_MARGIN + GRID_SPACING) // (TILE_W + GRID_SPACING))
        rows = max(1, (self.height() - 2 * GRID_MARGIN + GRID_SPACING) // (TILE_H + GRID_SPACING))
        return cols, rows

    def _rebuild(self) -> None:
        if self.width() < 60 or self.height() < 60:
            return  # not sized yet; resizeEvent will handle it
        # Tear down old pages without destroying the tiles: pull every tile
        # out of its page's layout and park it back on the grid first, so the
        # page shell can be deleted alone. (setParent(None) on a page that
        # still owns the tiles makes them invisible, and the deferred delete
        # can then eat them mid-rebuild.)
        for page in self._pages:
            layout = page.layout()
            if layout is not None:
                while layout.count():
                    item = layout.takeAt(0)
                    widget = item.widget()
                    if widget is not None:
                        widget.setParent(self)
        for page in self._pages:
            page.deleteLater()
        self._pages = []
        self._current = 0

        cols, rows = self._geometry_for()
        per_page = cols * rows
        for start in range(0, len(self._tiles), per_page):
            page = QWidget(self._viewport)
            page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            # Pages are created after the window may already be visible, so
            # Qt leaves them hidden by default — without this the grid goes
            # blank on every rebuild (e.g. after a resize). Explicitly show.
            page.show()
            layout = QGridLayout(page)
            layout.setContentsMargins(GRID_MARGIN, GRID_MARGIN, GRID_MARGIN, GRID_MARGIN)
            layout.setHorizontalSpacing(GRID_SPACING)
            layout.setVerticalSpacing(GRID_SPACING)
            layout.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            for i, tile in enumerate(self._tiles[start : start + per_page]):
                row, col = divmod(i, cols)
                layout.addWidget(tile, row, col, Qt.AlignmentFlag.AlignCenter)
            self._pages.append(page)

        self._layout_pages()
        self._viewport.move(self._target_x(), 0)
        self.pageChanged.emit(0)

    def _layout_pages(self) -> None:
        w, h = self.width(), self.height()
        self._viewport.setGeometry(0, 0, w, h)
        for i, page in enumerate(self._pages):
            page.setGeometry(0, 0, w, h)
            page.move(i * w, 0)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if not self._pages and self._tiles:
            # tiles arrived before we had a size - build now
            self._rebuild()
            self.pageChanged.emit(0)
            return
        if not self._pages:
            return
        old_page = self._current
        self._layout_pages()
        # debounce the expensive rebuild during interactive resizing
        from PySide6.QtCore import QTimer

        if self._resize_timer is not None:
            self._resize_timer.stop()
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(lambda: self._on_resize_done(old_page))
        timer.start(160)
        self._resize_timer = timer

    def _on_resize_done(self, old_page: int) -> None:
        if not self._pages:
            return
        self._rebuild()
        self.go_to_page(old_page, animate=False)

    # ---------- input ----------
    def wheelEvent(self, event) -> None:
        if not self._pages:
            event.ignore()
            return
        delta = event.angleDelta().y()
        if delta < 0:
            self.next_page()
        elif delta > 0:
            self.prev_page()
        event.accept()

    def keyPressEvent(self, event) -> None:
        key = event.key()
        if key in (Qt.Key.Key_Right, Qt.Key.Key_PageDown):
            self.next_page()
            event.accept()
        elif key in (Qt.Key.Key_Left, Qt.Key.Key_PageUp):
            self.prev_page()
            event.accept()
        elif key == Qt.Key.Key_Home:
            self.go_to_page(0)
            event.accept()
        elif key == Qt.Key.Key_End:
            self.go_to_page(self.page_count - 1)
            event.accept()
        else:
            super().keyPressEvent(event)
