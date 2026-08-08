"""Hidden-apps manager: a popup listing apps you hid from the drawer.

This is the "come back later" half of the hide feature. From here you can
restore individual apps or nuke the whole hidden list. Same frameless,
translucent styling as the folder picker.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..config import Config


class HiddenAppsView(QDialog):
    changed = Signal()

    def __init__(self, cfg: Config, get_app, get_icon, all_apps, parent=None) -> None:
        super().__init__(parent)
        self.cfg = cfg
        self._get_app = get_app
        self._get_icon = get_icon
        self._all_apps = all_apps

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(False)
        self.resize(420, 520)

        shell = QWidget(self)
        shell.setObjectName("pickerDialog")
        shell.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)
        outer.addWidget(shell)

        lay = QVBoxLayout(shell)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(10)

        title = QLabel("Hidden apps")
        title.setStyleSheet("font-size: 17px; font-weight: 600;")
        lay.addWidget(title)

        hint = QLabel("These are hidden from the drawer. Tap one to bring it back.")
        hint.setStyleSheet("color: #9aa0a6; font-size: 12px;")
        lay.addWidget(hint)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search hidden apps…")
        self._search.setObjectName("searchBox")
        lay.addWidget(self._search)

        self._listing = QListWidget()
        self._listing.setObjectName("pickerList")
        self._listing.setCursor(Qt.CursorShape.PointingHandCursor)
        self._items: list[tuple[str, QListWidgetItem]] = []

        empty = QLabel("Nothing is hidden. Right-click an app in the drawer → Hide from drawer.")
        empty.setStyleSheet("color: #9aa0a6; font-size: 13px;")
        empty.setWordWrap(True)
        self._empty = empty
        lay.addWidget(empty, 1)
        lay.addWidget(self._listing, 1)

        buttons = QHBoxLayout()
        restore_all = QPushButton("Restore all")
        restore_all.setProperty("accentBtn", True)
        restore_all.setCursor(Qt.CursorShape.PointingHandCursor)
        restore_all.clicked.connect(self._restore_all)
        close = QPushButton("Done")
        close.setProperty("accentBtn", True)
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.clicked.connect(self.close)
        buttons.addWidget(restore_all)
        buttons.addStretch(1)
        buttons.addWidget(close)
        lay.addLayout(buttons)

        self._search.textChanged.connect(self._apply_filter)
        self._listing.itemClicked.connect(self._on_restore)
        self.refresh()

    # ---------- refresh ----------
    def refresh(self) -> None:
        hidden = self.cfg.hidden
        self._listing.clear()
        self._items = []

        for desktop_id in sorted(hidden):
            app = self._get_app(desktop_id)
            label = app.name if app else desktop_id
            item = QListWidgetItem(self._get_icon(desktop_id), label)
            item.setData(Qt.ItemDataRole.UserRole, desktop_id)
            item.setToolTip(desktop_id)
            self._items.append((desktop_id, item))
            self._listing.addItem(item)

        self._apply_filter(self._search.text())
        self._update_empty()

    def _update_empty(self) -> None:
        has_hidden = bool(self.cfg.hidden)
        self._listing.setVisible(has_hidden)
        self._search.setVisible(has_hidden)
        self._empty.setVisible(not has_hidden)

    def _apply_filter(self, text: str) -> None:
        text = text.lower()
        for desktop_id, item in self._items:
            app = self._get_app(desktop_id)
            hay = (app.searchable_text if app else desktop_id.lower())
            item.setHidden(bool(text) and text not in hay)

    # ---------- actions ----------
    def _on_restore(self, item: QListWidgetItem) -> None:
        desktop_id = item.data(Qt.ItemDataRole.UserRole)
        self.cfg.unhide(desktop_id)
        self.refresh()
        self.changed.emit()

    def _restore_all(self) -> None:
        for desktop_id in list(self.cfg.hidden):
            self.cfg.unhide(desktop_id)
        self.refresh()
        self.changed.emit()
