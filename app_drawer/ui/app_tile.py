"""A single app tile in the drawer grid: icon + label, draggable, droppable.

Drag one app onto another -> folder (handled upstream). Drop an app onto a
folder tile -> added to that folder. Right-click -> context menu.
"""
from __future__ import annotations

from PySide6.QtCore import QMimeData, QPoint, Qt, Signal
from PySide6.QtGui import QColor, QDrag, QFontMetrics, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QFrame, QLabel, QVBoxLayout

from .theme import TILE_H, TILE_W

MIME_APP_ID = "application/x-lad-desktop-id"

ICON_SIZE = 52
NAME_WIDTH = TILE_W - 8


def make_folder_icon(member_icons: list[QIcon], size: int = ICON_SIZE) -> QIcon:
    """Composite up to 4 app icons into a 2x2 folder icon."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pad = size // 16
    cell = (size - 3 * pad) // 2
    for i, icon in enumerate(member_icons[:4]):
        sub = QPixmap(cell, cell)
        sub.fill(Qt.GlobalColor.transparent)
        sub_painter = QPainter(sub)
        sub_painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        icon_pm = icon.pixmap(cell, cell)
        if not icon_pm.isNull():
            sub_painter.drawPixmap(0, 0, icon_pm)
        sub_painter.end()
        radius = cell // 4
        path = _rounded_rect_path(cell, cell, radius)
        painter.save()
        painter.setClipPath(path)
        x = pad + (i % 2) * (cell + pad)
        y = pad + (i // 2) * (cell + pad)
        painter.drawPixmap(x, y, sub)
        painter.restore()
    painter.end()
    return QIcon(pm)


def _rounded_rect_path(w: int, h: int, radius: int):
    from PySide6.QtGui import QPainterPath
    from PySide6.QtCore import QRectF
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, w, h), radius, radius)
    return path


class AppTile(QFrame):
    clicked = Signal(object)                # tile
    contextRequested = Signal(object, object)  # tile, global QPoint
    dropReceived = Signal(object, str)      # target tile, source desktop_id

    def __init__(
        self,
        desktop_id: str,
        name: str,
        icon: QIcon,
        *,
        folder: bool = False,
        group_name: str | None = None,
        count: int = 0,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.desktop_id = desktop_id
        self.is_folder = folder
        self.group_name = group_name
        self._press_pos = None
        self._dragging = False

        self.setObjectName("folderTile" if folder else "appTile")
        self.setFixedSize(TILE_W, TILE_H)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAcceptDrops(True)

        if folder:
            self.setToolTip(f"{name} ({count} apps)" if count else name)
        else:
            self.setToolTip(name)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 8, 4, 4)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._icon_label = QLabel(self)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setFixedSize(ICON_SIZE + 8, ICON_SIZE + 8)
        self._icon_label.setPixmap(icon.pixmap(ICON_SIZE, ICON_SIZE))

        self._name_label = QLabel(self)
        self._name_label.setObjectName("folderName" if folder else "tileName")
        self._name_label.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._name_label.setFixedWidth(NAME_WIDTH)
        self._name_label.setWordWrap(True)
        self._name_label.setMaximumHeight(44)
        self._set_elided(name)

        layout.addWidget(self._icon_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self._name_label, 0, Qt.AlignmentFlag.AlignHCenter)

    def _set_elided(self, text: str) -> None:
        font = self._name_label.font()
        metrics = QFontMetrics(font)
        elided = metrics.elidedText(text, Qt.TextElideMode.ElideRight, NAME_WIDTH)
        self._name_label.setText(elided)

    def set_icon(self, icon: QIcon) -> None:
        self._icon_label.setPixmap(icon.pixmap(ICON_SIZE, ICON_SIZE))

    # ---------- mouse ----------
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.position().toPoint()
            self._dragging = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if (
            self._press_pos is not None
            and not self.is_folder
            and event.buttons() & Qt.MouseButton.LeftButton
        ):
            delta = event.position().toPoint() - self._press_pos
            threshold = QApplication.startDragDistance()
            if delta.manhattanLength() > threshold:
                self._dragging = True
                self._start_drag()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            if not self._dragging and self._press_pos is not None:
                delta = event.position().toPoint() - self._press_pos
                if delta.manhattanLength() <= QApplication.startDragDistance():
                    self.clicked.emit(self)
            self._press_pos = None
            self._dragging = False
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event) -> None:
        self.contextRequested.emit(self, event.globalPos())
        event.accept()

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit(self)
            event.accept()
            return
        super().keyPressEvent(event)

    def _start_drag(self) -> None:
        mime = QMimeData()
        mime.setData(MIME_APP_ID, self.desktop_id.encode("utf-8"))
        drag = QDrag(self)
        drag.setMimeData(mime)
        pixmap = self.grab()
        drag.setPixmap(pixmap.scaled(pixmap.width() // 2, pixmap.height() // 2,
                                     Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))
        drag.setHotSpot(QPoint(drag.pixmap().width() // 2, 10))
        drag.exec(Qt.DropAction.CopyAction)

    # ---------- drop ----------
    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasFormat(MIME_APP_ID) and event.source() is not self:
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
            if source_id != self.desktop_id:
                self.dropReceived.emit(self, source_id)
            event.acceptProposedAction()
