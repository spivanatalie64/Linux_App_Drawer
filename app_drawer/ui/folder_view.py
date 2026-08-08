"""Folder view: the popup that opens when you tap a folder tile.

From here you can rename the folder, remove apps, add apps via the picker, or
delete the folder entirely (apps go back to the drawer). It also accepts
drag-and-drop from the main grid.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..config import Config
from .app_tile import AppTile, MIME_APP_ID

FOLDER_COLS = 4


class FolderView(QDialog):
    changed = Signal()  # anything about the folder changed
    renamed = Signal(str, str)  # old name, new name

    def __init__(self, group_name: str, cfg: Config, get_app, get_icon, all_apps, parent=None) -> None:
        super().__init__(parent)
        self._name = group_name
        self.cfg = cfg
        self._get_app = get_app
        self._get_icon = get_icon
        self._all_apps = all_apps

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAcceptDrops(True)
        self.setModal(False)
        self.resize(560, 640)

        shell = QWidget(self)
        shell.setObjectName("folderDialog")
        shell.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)
        outer.addWidget(shell)

        self._layout = QVBoxLayout(shell)
        self._layout.setContentsMargins(20, 16, 20, 16)
        self._layout.setSpacing(12)
        self._build_header()

        self._scroll = QScrollArea(shell)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._grid_host = QWidget()
        self._grid = QGridLayout(self._grid_host)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._grid.setSpacing(10)
        self._scroll.setWidget(self._grid_host)
        self._layout.addWidget(self._scroll, 1)

        self._build_footer()
        self.refresh()

    # ---------- header ----------
    def _build_header(self) -> None:
        header = QHBoxLayout()
        back = QPushButton("‹")
        back.setProperty("roundBtn", True)
        back.setToolTip("Back")
        back.setCursor(Qt.CursorShape.PointingHandCursor)
        back.clicked.connect(self.close)

        self._name_edit = QLineEdit(self._name)
        self._name_edit.setObjectName("folderName")
        self._name_edit.setPlaceholderText("Folder name")
        self._name_edit.editingFinished.connect(self._on_rename)

        self._count_label = QLabel()
        self._count_label.setStyleSheet("color: #9aa0a6; font-size: 13px;")

        trash = QPushButton("🗑")
        trash.setProperty("roundBtn", True)
        trash.setProperty("danger", True)
        trash.setToolTip("Delete folder (apps go back to the drawer)")
        trash.setCursor(Qt.CursorShape.PointingHandCursor)
        trash.clicked.connect(self._on_delete)

        header.addWidget(back)
        header.addWidget(self._name_edit, 1)
        header.addWidget(self._count_label)
        header.addWidget(trash)
        self._layout.addLayout(header)

    def _build_footer(self) -> None:
        footer = QHBoxLayout()
        add_btn = QPushButton("＋ Add apps")
        add_btn.setProperty("accentBtn", True)
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self._open_picker)
        footer.addStretch(1)
        footer.addWidget(add_btn)
        self._layout.addLayout(footer)

    # ---------- refresh ----------
    def refresh(self) -> None:
        members = self.cfg.group_members(self._name)
        # clear old tiles
        while self._grid.count():
            item = self._grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

        for i, desktop_id in enumerate(members):
            app = self._get_app(desktop_id)
            if app is None:
                continue
            tile = AppTile(
                desktop_id,
                app.name,
                self._get_icon(desktop_id),
                folder=False,
                parent=self._grid_host,
            )
            tile.clicked.connect(self._on_launch)
            tile.contextRequested.connect(self._on_tile_context)
            row, col = divmod(i, FOLDER_COLS)
            self._grid.addWidget(tile, row, col, Qt.AlignmentFlag.AlignCenter)

        self._count_label.setText(f"{len(members)}")
        if not members:
            self._name_edit.setPlaceholderText("Empty folder")

    # ---------- actions ----------
    def _on_rename(self) -> None:
        new = self._name_edit.text().strip()
        if not new or new == self._name:
            self._name_edit.setText(self._name)
            return
        old = self._name
        renamed = self.cfg.rename_group(self._name, new)
        if renamed:
            self._name = renamed
            self.renamed.emit(old, renamed)
            self.changed.emit()

    def _on_delete(self) -> None:
        self.cfg.delete_group(self._name)
        self.changed.emit()
        self.close()

    def _on_launch(self, tile: AppTile) -> None:
        from ..launcher import launch

        app = self._get_app(tile.desktop_id)
        if app is not None:
            launch(app)

    def _on_tile_context(self, tile: AppTile, global_pos) -> None:
        menu = QMenu(self)
        menu.addAction("Launch", lambda: self._on_launch(tile))
        menu.addSeparator()
        menu.addAction("Remove from folder", lambda: self._remove_from_folder_slot(tile))
        menu.exec(global_pos)

    def _remove_from_folder_slot(self, tile: AppTile) -> None:
        self.cfg.remove_from_group(self._name, tile.desktop_id)
        self.refresh()
        self.changed.emit()

    # ---------- drop ----------
    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasFormat(MIME_APP_ID):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasFormat(MIME_APP_ID):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        mime = event.mimeData()
        if mime.hasFormat(MIME_APP_ID):
            source_id = bytes(mime.data(MIME_APP_ID)).decode("utf-8", "replace")
            self.cfg.add_to_group(self._name, source_id)
            self.refresh()
            self.changed.emit()
            event.acceptProposedAction()

    # ---------- picker ----------
    def _open_picker(self) -> None:
        picker = QDialog(self)
        picker.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        picker.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        picker.resize(420, 520)

        shell = QWidget(picker)
        shell.setObjectName("pickerDialog")
        shell.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer = QVBoxLayout(picker)
        outer.setContentsMargins(16, 16, 16, 16)
        outer.addWidget(shell)

        lay = QVBoxLayout(shell)
        lay.setContentsMargins(20, 16, 20, 16)

        title = QLabel("Add apps to folder")
        title.setStyleSheet("font-size: 17px; font-weight: 600;")
        lay.addWidget(title)

        search = QLineEdit()
        search.setPlaceholderText("Search…")
        search.setObjectName("searchBox")
        lay.addWidget(search)

        listing = QListWidget()
        listing.setObjectName("pickerList")
        listing.setCursor(Qt.CursorShape.PointingHandCursor)

        members = set(self.cfg.group_members(self._name))
        in_any_folder = set()
        for ids in self.cfg.groups.values():
            in_any_folder.update(ids)
        hidden = set(self.cfg.hidden)

        items: list[tuple[str, QListWidgetItem]] = []
        for desktop_id, app in sorted(self._all_apps.items(), key=lambda kv: kv[1].name.lower()):
            if desktop_id in members or desktop_id in in_any_folder or desktop_id in hidden:
                continue
            item = QListWidgetItem(self._get_icon(desktop_id), app.name)
            item.setData(Qt.ItemDataRole.UserRole, desktop_id)
            items.append((desktop_id, item))
            listing.addItem(item)

        def apply_filter(text: str) -> None:
            text = text.lower()
            for desktop_id, item in items:
                app = self._get_app(desktop_id)
                match = not text or text in (app.searchable_text if app else desktop_id)
                item.setHidden(not match)

        search.textChanged.connect(apply_filter)

        def on_item(item: QListWidgetItem) -> None:
            desktop_id = item.data(Qt.ItemDataRole.UserRole)
            self.cfg.add_to_group(self._name, desktop_id)
            listing.takeItem(listing.row(item))
            self.refresh()
            self.changed.emit()

        listing.itemClicked.connect(on_item)
        lay.addWidget(listing, 1)

        close = QPushButton("Done")
        close.setProperty("accentBtn", True)
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.clicked.connect(picker.close)
        lay.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)

        picker.exec()
