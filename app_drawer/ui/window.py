"""Main drawer window: search + category bar + paged grid + dots + menus."""
from __future__ import annotations

import os

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..apps import AppEntry, scan_apps
from ..categorizer import GROUP_ALL, build_auto_groups
from ..config import Config
from ..launcher import launch
from .app_tile import AppTile, make_folder_icon
from .category_bar import CategoryBar
from .folder_view import FolderView
from .hidden_view import HiddenAppsView
from .paged_grid import PagedGrid


def _chevron_icon(orientation: Qt.Orientation, forward: bool, size: int = 28) -> QIcon:
    """Paint a crisp chevron icon so the page nav never depends on a font.

    Draws into a transparent pixmap with antialiasing; returns a QIcon with a
    normal (light) and disabled (dim) state so disabled arrows fade properly.
    """
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap

    def _render(color: str) -> QPixmap:
        pm = QPixmap(size, size)
        pm.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(color))
        pen.setWidthF(3.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)

        cx = size / 2.0
        cy = size / 2.0
        arm = size * 0.30
        path = QPainterPath()
        if orientation == Qt.Orientation.Horizontal:
            sign = 1.0 if forward else -1.0
            path.moveTo(cx - sign * arm, cy - arm)
            path.lineTo(cx + sign * arm, cy)
            path.lineTo(cx - sign * arm, cy + arm)
        else:
            sign = 1.0 if forward else -1.0
            path.moveTo(cx - arm, cy - sign * arm)
            path.lineTo(cx, cy + sign * arm)
            path.lineTo(cx + arm, cy - sign * arm)
        painter.drawPath(path)
        painter.end()
        return pm

    icon = QIcon()
    icon.addPixmap(_render("#e8eaed"), QIcon.Mode.Normal)
    icon.addPixmap(_render("#e8eaed"), QIcon.Mode.Active)
    icon.addPixmap(_render("#9aa0a6"), QIcon.Mode.Disabled)
    return icon


class CategoryIcon(QPushButton):
    """A single category icon in the bottom bar — clickable, checkable, shows an icon + label."""

    def __init__(self, name: str, icon_name: str, parent=None) -> None:
        super().__init__(parent)
        self._cat_name = name
        self.setCheckable(True)
        self.setProperty("catIcon", True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(name)

        icon = QIcon.fromTheme(icon_name)
        if icon.isNull():
            icon = QIcon.fromTheme("folder")
        self.setIcon(icon)
        self.setText(name)

    @property
    def category_name(self) -> str:
        return self._cat_name


class Dots(QWidget):
    pageSelected = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)
        self._dots: list[QPushButton] = []

    def set_count(self, count: int) -> None:
        for dot in self._dots:
            self._layout.removeWidget(dot)
            dot.deleteLater()
        self._dots = []
        for i in range(count):
            dot = QPushButton(self)
            dot.setProperty("dots", True)
            dot.setCheckable(True)
            dot.setCursor(Qt.CursorShape.PointingHandCursor)
            dot.clicked.connect(lambda _=False, idx=i: self.pageSelected.emit(idx))
            self._layout.addWidget(dot)
            self._dots.append(dot)

    def set_active(self, index: int) -> None:
        for i, dot in enumerate(self._dots):
            dot.setChecked(i == index)


class MainWindow(QMainWindow):
    def __init__(self, cfg: Config, apps: dict[str, AppEntry]) -> None:
        super().__init__()
        self.cfg = cfg
        self._apps = apps
        self._auto_groups = build_auto_groups(apps)
        self._current_category = cfg.get_setting("last_category", GROUP_ALL)
        self._search_term = ""
        self._folder_views: dict[str, FolderView] = {}

        self.setWindowTitle("Apps")
        self.setWindowIcon(QIcon.fromTheme("system-run"))

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        self._layout = QVBoxLayout(central)
        self._layout.setContentsMargins(0, 0, 0, 8)
        self._layout.setSpacing(6)

        self._build_header()
        self._category_bar = CategoryBar(central)
        self._category_bar.categoryChanged.connect(self._on_category_changed)
        self._layout.addWidget(self._category_bar)

        self._grid = PagedGrid(central)
        self._grid.pageChanged.connect(self._on_page_changed)
        self._grid.setToolTip("Drag one app onto another to make a folder")
        self._layout.addWidget(self._grid, 1)

        self._empty_label = QLabel("Nothing here. Try a different category, or refresh the app list.", central)
        self._empty_label.setObjectName("empty")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.hide()
        self._layout.addWidget(self._empty_label, 1)

        self._build_bottom_bar()

        # The drawer needs a minimum footprint: below this the grid gets
        # crushed (tiles are 114px tall) and the bottom bar ends up squeezed.
        # KWin sometimes force-restores a stale, tiny geometry on map, so we
        # also re-assert our saved geometry after the WM has had its say.
        self.setMinimumSize(520, 460)

        self._sync_category_icons()
        self._apply_geometry()
        self._category_bar.set_active(self._current_category)
        self.rebuild_current_view()

        from PySide6.QtCore import QTimer

        QTimer.singleShot(150, self._apply_geometry)

    # ---------- UI construction ----------
    def _build_header(self) -> None:
        header = QHBoxLayout()
        header.setContentsMargins(20, 12, 20, 4)
        header.setSpacing(8)

        self._search = QLineEdit(self)
        self._search.setObjectName("searchBox")
        self._search.setPlaceholderText("Search apps…")
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self._on_search_changed)

        menu_btn = QPushButton("☰")
        menu_btn.setProperty("headerBtn", True)
        menu_btn.setToolTip("Menu")
        menu_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        menu_btn.clicked.connect(self._open_main_menu)

        header.addWidget(self._search, 1)
        header.addWidget(menu_btn)
        self._layout.addLayout(header)

    def _on_category_icon_clicked(self, group: str) -> None:
        """Called when a bottom-bar category icon is clicked."""
        if group == self._current_category:
            return  # already there
        self._current_category = group
        self.cfg.set_setting("last_category", group)
        self._category_bar.set_active(group)
        self._sync_category_icons()
        if not self._search_term:
            self.rebuild_current_view()

    def _sync_category_icons(self) -> None:
        """Keep the bottom-bar icon checked state in sync with the current category."""
        for name, btn in self._cat_icons.items():
            btn.setChecked(name == self._current_category)

    def _build_bottom_bar(self) -> None:
        bottom = QHBoxLayout()
        bottom.setContentsMargins(12, 0, 12, 6)
        bottom.setSpacing(6)

        # ---- category icon map: group name -> freedesktop icon ----
        _CAT_ICONS: dict[str, str] = {
            "All":       "view-grid",
            "Games":     "applications-games",
            "Graphics":  "applications-graphics",
            "Multimedia":"applications-multimedia",
            "Internet":  "applications-internet",
            "Messaging": "applications-chat",
            "Social":    "applications-social",
            "Office":    "applications-office",
            "Development":"applications-development",
            "System":    "applications-system",
            "Settings":  "preferences-system",
            "Utilities": "applications-utilities",
            "Education": "applications-education",
            "Science":   "applications-science",
            "Finance":   "applications-finance",
            "Other":     "applications-other",
        }

        self._cat_icons: dict[str, CategoryIcon] = {}
        for group in GROUP_ORDER:
            icon_name = _CAT_ICONS.get(group, "folder")
            btn = CategoryIcon(group, icon_name, self)
            btn.clicked.connect(lambda _=False, g=group: self._on_category_icon_clicked(g))
            bottom.addWidget(btn)
            self._cat_icons[group] = btn

        # Removed the old page-dot nav — category switching replaces it.
        # A subtle page indicator lives in the category icon tooltip.
        bottom.addStretch(1)
        self._layout.addLayout(bottom)

    # ---------- icon helpers ----------
    def _icon_for(self, desktop_id: str) -> QIcon:
        app = self._apps.get(desktop_id)
        if app is None:
            return QIcon.fromTheme("application-x-executable")
        icon = QIcon.fromTheme(app.icon)
        if icon.isNull() and app.icon:
            icon = QIcon(app.icon)
        if icon.isNull():
            icon = QIcon.fromTheme("application-x-executable")
        return icon

    def _folder_icon(self, group_name: str) -> QIcon:
        member_icons = [self._icon_for(i) for i in self.cfg.group_members(group_name)]
        return make_folder_icon(member_icons)

    # ---------- tile construction ----------
    def _make_app_tile(self, desktop_id: str) -> AppTile:
        app = self._apps.get(desktop_id)
        if app is None:
            raise KeyError(desktop_id)
        tile = AppTile(desktop_id, app.name, self._icon_for(desktop_id), parent=self._grid)
        tile.clicked.connect(self._on_tile_clicked)
        tile.contextRequested.connect(self._on_tile_context)
        tile.dropReceived.connect(self._on_drop)
        return tile

    def _make_folder_tile(self, group_name: str) -> AppTile:
        members = self.cfg.group_members(group_name)
        tile = AppTile(
            desktop_id=f"folder::{group_name}",
            name=group_name,
            icon=self._folder_icon(group_name),
            folder=True,
            group_name=group_name,
            count=len(members),
            parent=self._grid,
        )
        tile.clicked.connect(self._on_folder_tile_clicked)
        tile.contextRequested.connect(self._on_folder_tile_context)
        tile.dropReceived.connect(self._on_drop)
        return tile

    # ---------- view logic ----------
    def _visible_ids(self) -> list[str]:
        hidden = set(self.cfg.hidden)
        return [i for i in self._apps if i not in hidden]

    def _category_ids(self, group: str) -> list[str]:
        if group == GROUP_ALL:
            return self._visible_ids()
        ids = [i for i in self._auto_groups.get(group, []) if i in self._visible_ids()]
        return ids

    def _search_ids(self, term: str) -> list[str]:
        term = term.lower()
        return [i for i in self._visible_ids() if term in self._apps[i].searchable_text]

    def _build_tiles(self, desktop_ids: list[str]) -> list[QWidget]:
        if self._search_term:
            return [self._make_app_tile(i) for i in desktop_ids]
        tiles: list[QWidget] = []
        seen_folders: set[str] = set()
        for desktop_id in desktop_ids:
            folder = self.cfg.folder_containing(desktop_id)
            if folder:
                if folder not in seen_folders:
                    seen_folders.add(folder)
                    tiles.append(self._make_folder_tile(folder))
            else:
                tiles.append(self._make_app_tile(desktop_id))
        return tiles

    def rebuild_current_view(self) -> None:
        if self._search_term:
            ids = self._search_ids(self._search_term)
        else:
            ids = self._category_ids(self._current_category)
        tiles = self._build_tiles(ids)
        self._grid.set_tiles(tiles)
        self._refresh_page_nav()
        self._empty_label.setVisible(len(tiles) == 0)

    def _refresh_page_nav(self) -> None:
        pass  # page nav is no longer in the bottom bar — categories replaced it

    # ---------- handlers ----------
    def _on_category_changed(self, group: str) -> None:
        self._current_category = group
        self.cfg.set_setting("last_category", group)
        self._sync_category_icons()
        if not self._search_term:
            self.rebuild_current_view()

    def _on_search_changed(self, text: str) -> None:
        self._search_term = text.strip()
        self.rebuild_current_view()

    def _on_page_changed(self, page: int) -> None:
        self._refresh_page_nav()

    def _on_tile_clicked(self, tile: AppTile) -> None:
        app = self._apps.get(tile.desktop_id)
        if app is not None:
            launch(app)

    def _on_folder_tile_clicked(self, tile: AppTile) -> None:
        self._open_folder(tile.group_name)

    def _on_tile_context(self, tile: AppTile, global_pos: QPoint) -> None:
        app = self._apps.get(tile.desktop_id)
        if app is None:
            return
        menu = QMenu(self)
        menu.addAction("Launch", lambda: launch(app))
        menu.addSeparator()

        folder = self.cfg.folder_containing(tile.desktop_id)
        add_menu = menu.addMenu("Add to folder")
        for name in self.cfg.group_names():
            if name == folder:
                continue
            add_menu.addAction(name, lambda n=name: self._add_to_folder(n, tile.desktop_id))
        add_menu.addAction("New folder with this app", lambda: self._create_folder_with(tile.desktop_id))
        if folder:
            menu.addAction(f"Remove from '{folder}'", lambda: self._remove_from_folder(folder, tile.desktop_id))
        menu.addSeparator()
        menu.addAction("Hide from drawer", lambda: self._hide_app(tile.desktop_id))
        menu.addAction("Open .desktop file", lambda: self._open_desktop_location(app))
        menu.exec(global_pos)

    def _on_folder_tile_context(self, tile: AppTile, global_pos: QPoint) -> None:
        group_name = tile.group_name
        menu = QMenu(self)
        menu.addAction("Open folder", lambda: self._open_folder(group_name))
        menu.addAction("Rename folder", lambda: self._rename_folder(group_name))
        menu.addSeparator()
        menu.addAction("Delete folder (apps return to drawer)", lambda: self._delete_folder(group_name))
        menu.exec(global_pos)

    def _open_main_menu(self) -> None:
        menu = QMenu(self)
        menu.addAction("Refresh app list", self._refresh_apps)
        menu.addAction("Manage hidden apps", self._open_hidden_manager)
        menu.addAction("Open config folder", lambda: self._open_path(self.cfg.path.parent))
        menu.addSeparator()
        menu.addAction("Quit", self.close)
        menu.exec(self.mapToGlobal(self._search.rect().topRight()))

    def _open_hidden_manager(self) -> None:
        if getattr(self, "_hidden_view", None) is not None and self._hidden_view.isVisible():
            self._hidden_view.refresh()
            self._hidden_view.raise_()
            return
        view = HiddenAppsView(
            self.cfg,
            self._get_app,
            self._icon_for,
            self._apps,
            parent=self,
        )
        view.changed.connect(self.rebuild_current_view)
        self._hidden_view = view
        view.move(
            self.frameGeometry().center() - view.rect().center()
        )
        view.show()
        view.raise_()
        view.activateWindow()

    # ---------- grouping actions ----------
    def _on_drop(self, target_tile: AppTile, source_id: str) -> None:
        source = self._apps.get(source_id)
        if source is None:
            return
        if target_tile.is_folder:
            # drop onto a folder tile -> add to that folder
            self.cfg.add_to_group(target_tile.group_name, source_id)
        else:
            source_folder = self.cfg.folder_containing(source_id)
            target_folder = self.cfg.folder_containing(target_tile.desktop_id)
            if source_folder:
                self.cfg.add_to_group(source_folder, target_tile.desktop_id)
            elif target_folder:
                self.cfg.add_to_group(target_folder, source_id)
            else:
                name = self.cfg.create_group(f"{source.name}", [source_id, target_tile.desktop_id])
                self._open_folder(name)
        self.rebuild_current_view()

    def _add_to_folder(self, name: str, desktop_id: str) -> None:
        self.cfg.add_to_group(name, desktop_id)
        self.rebuild_current_view()

    def _remove_from_folder(self, name: str, desktop_id: str) -> None:
        self.cfg.remove_from_group(name, desktop_id)
        self.rebuild_current_view()

    def _create_folder_with(self, desktop_id: str) -> None:
        app = self._apps.get(desktop_id)
        name = self.cfg.create_group(app.name if app else "New folder", [desktop_id])
        self._open_folder(name)
        self.rebuild_current_view()

    def _hide_app(self, desktop_id: str) -> None:
        self.cfg.hide(desktop_id)
        self.rebuild_current_view()

    def _delete_folder(self, group_name: str) -> None:
        self.cfg.delete_group(group_name)
        self.rebuild_current_view()

    def _rename_folder(self, group_name: str) -> None:
        from PySide6.QtWidgets import QInputDialog

        new_name, ok = QInputDialog.getText(self, "Rename folder", "Folder name:", text=group_name)
        if ok and new_name.strip():
            self.cfg.rename_group(group_name, new_name.strip())
            self.rebuild_current_view()

    def _open_folder(self, group_name: str) -> None:
        view = self._folder_views.get(group_name)
        if view is not None and view.isVisible():
            view.refresh()
            view.raise_()
            return
        view = FolderView(
            group_name,
            self.cfg,
            self._get_app,
            self._icon_for,
            self._apps,
            parent=self,
        )
        view.changed.connect(self._on_folder_changed)
        view.renamed.connect(self._on_folder_renamed)
        view.finished.connect(self._on_folder_finished)
        self._folder_views[group_name] = view
        view.move(
            self.frameGeometry().center() - view.rect().center()
        )
        view.show()
        view.raise_()
        view.activateWindow()

    def _on_folder_changed(self) -> None:
        self.rebuild_current_view()

    def _on_folder_renamed(self, old_name: str, new_name: str) -> None:
        """Keep the folder-view registry in sync when a folder is renamed."""
        view = self._folder_views.pop(old_name, None)
        if view is not None:
            self._folder_views[new_name] = view
        self.rebuild_current_view()

    def _on_folder_finished(self, result=0) -> None:
        """A folder popup closed; drop it from the registry under its current name."""
        sender_view = self.sender()
        for name, view in list(self._folder_views.items()):
            if view is sender_view:
                del self._folder_views[name]
                break
        self.rebuild_current_view()

    def _get_app(self, desktop_id: str) -> AppEntry | None:
        return self._apps.get(desktop_id)

    # ---------- misc ----------
    def _refresh_apps(self) -> None:
        from PySide6.QtCore import QTimer

        self._search.setEnabled(False)
        self.setWindowTitle("Apps — refreshing…")
        QTimer.singleShot(
            50,
            lambda: self._do_refresh(),
        )

    def _do_refresh(self) -> None:
        self._apps = scan_apps()
        self._auto_groups = build_auto_groups(self._apps)
        self.setWindowTitle("Apps")
        self._search.setEnabled(True)
        self.rebuild_current_view()

    def _open_desktop_location(self, app: AppEntry) -> None:
        self._open_path(app.file_path)

    def _open_path(self, path) -> None:
        import subprocess

        try:
            subprocess.Popen(["xdg-open", str(path)], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass

    def _apply_geometry(self) -> None:
        size = self.cfg.get_setting("window_size")
        if size and len(size) == 2:
            w = max(size[0], self.minimumWidth())
            h = max(size[1], self.minimumHeight())
            self.resize(w, h)
        else:
            self.resize(880, 720)
        pos = self.cfg.get_setting("window_pos")
        if pos and len(pos) == 2:
            self.move(pos[0], pos[1])

    def closeEvent(self, event) -> None:
        self.cfg.set_setting("window_size", [self.width(), self.height()])
        self.cfg.set_setting("window_pos", [self.x(), self.y()])
        super().closeEvent(event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        # WM geometry restore can try to shrink us below the usable minimum;
        # clamp back up so the grid and bottom bar never get crushed.
        if self.width() < self.minimumWidth() or self.height() < self.minimumHeight():
            self.resize(
                max(self.width(), self.minimumWidth()),
                max(self.height(), self.minimumHeight()),
            )

    # ---------- keyboard ----------
    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_F and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self._search.setFocus()
            self._search.selectAll()
            event.accept()
            return
        if event.key() == Qt.Key.Key_Escape and self._search_term:
            self._search.clear()
            event.accept()
            return
        super().keyPressEvent(event)
