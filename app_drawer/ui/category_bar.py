"""Horizontal chip bar for switching between app categories, Android style."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QScrollArea, QWidget

from ..categorizer import GROUP_ORDER


class CategoryBar(QScrollArea):
    categoryChanged = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFrameShape(QScrollArea.Shape.NoFrame)

        self._container = QWidget()
        self._layout = QHBoxLayout(self._container)
        self._layout.setContentsMargins(16, 2, 16, 2)
        self._layout.setSpacing(8)
        self.setWidget(self._container)

        self._buttons: dict[str, QPushButton] = {}
        for group in GROUP_ORDER:
            btn = QPushButton(group, self._container)
            btn.setProperty("chip", True)
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, g=group: self.categoryChanged.emit(g))
            self._layout.addWidget(btn)
            self._buttons[group] = btn

        self._layout.addStretch(1)

    def set_active(self, group: str) -> None:
        for name, btn in self._buttons.items():
            btn.setChecked(name == group)
        # scroll the active chip into view
        if group in self._buttons:
            btn = self._buttons[group]
            self.ensureWidgetVisible(btn, 0, 0)
