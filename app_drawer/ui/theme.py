"""Android-drawer dark theme + geometry constants + stylesheet."""
from __future__ import annotations

# ---- palette (Android-ish dark) ----
BG = "#1b1c1f"
SURFACE = "#232428"
SURFACE_HOVER = "#2b2d31"
TEXT = "#e8eaed"
TEXT_DIM = "#9aa0a6"
ACCENT = "#3daee9"
ACCENT_TEXT = "#0b141a"
BORDER = "#33363b"
OVERLAY = "rgba(255,255,255,0.08)"

# ---- geometry ----
TILE_W = 96
TILE_H = 114
GRID_SPACING = 18
GRID_MARGIN = 26


def build_qss() -> str:
    return f"""
    * {{
        font-family: "Noto Sans", "Cantarell", "Inter", "Segoe UI", sans-serif;
        font-size: 14px;
        color: {TEXT};
    }}
    QMainWindow, QWidget#central {{
        background: {BG};
    }}
    QToolTip {{
        background: {SURFACE};
        color: {TEXT};
        border: 1px solid {BORDER};
        border-radius: 6px;
        padding: 4px 8px;
    }}

    /* ---- search bar ---- */
    QLineEdit#searchBox {{
        background: {OVERLAY};
        border: 1px solid rgba(255,255,255,0.10);
        border-radius: 22px;
        padding: 10px 20px;
        font-size: 15px;
        selection-background-color: {ACCENT};
        selection-color: {ACCENT_TEXT};
    }}
    QLineEdit#searchBox:focus {{
        border: 1px solid {ACCENT};
        background: rgba(255,255,255,0.10);
    }}

    /* ---- header icon buttons ---- */
    QPushButton[headerBtn="true"] {{
        background: transparent;
        border: none;
        border-radius: 18px;
        color: {TEXT_DIM};
        font-size: 18px;
        min-width: 36px;
        max-width: 36px;
        min-height: 36px;
        max-height: 36px;
        padding: 0;
    }}
    QPushButton[headerBtn="true"]:hover {{
        background: {OVERLAY};
        color: {TEXT};
    }}

    /* ---- category chips ---- */
    QPushButton[chip="true"] {{
        background: {OVERLAY};
        border: 1px solid transparent;
        border-radius: 16px;
        padding: 6px 16px;
        color: {TEXT};
        font-size: 13px;
    }}
    QPushButton[chip="true"]:hover {{
        background: rgba(255,255,255,0.14);
    }}
    QPushButton[chip="true"]:checked {{
        background: {ACCENT};
        color: {ACCENT_TEXT};
        font-weight: 600;
    }}

    /* ---- app tiles ---- */
    QFrame#appTile {{
        background: transparent;
        border-radius: 14px;
        border: 1px solid transparent;
    }}
    QFrame#appTile:hover {{
        background: {OVERLAY};
    }}
    QFrame#appTile:focus {{
        border: 1px solid {ACCENT};
    }}
    QLabel#tileName {{
        color: {TEXT};
        font-size: 11px;
    }}

    /* ---- folder tiles ---- */
    QFrame#folderTile {{
        background: rgba(61,174,233,0.10);
        border: 1px dashed rgba(61,174,233,0.45);
        border-radius: 14px;
    }}
    QFrame#folderTile:hover {{
        background: rgba(61,174,233,0.18);
    }}
    QFrame#folderTile:focus {{
        border: 1px solid {ACCENT};
    }}
    QLabel#folderName {{
        color: {ACCENT};
        font-size: 11px;
        font-weight: 600;
    }}

    /* ---- page dots ---- */
    QPushButton[dots="true"] {{
        background: rgba(255,255,255,0.45);
        border: none;
        border-radius: 4px;
        min-width: 8px; max-width: 8px;
        min-height: 8px; max-height: 8px;
        padding: 0;
    }}
    QPushButton[dots="true"]:hover {{ background: rgba(255,255,255,0.70); }}
    QPushButton[dots="true"]:checked {{ background: {ACCENT}; }}

    /* ---- bottom-bar category icons ---- */
    QPushButton[catIcon="true"] {{
        background: transparent;
        border: none;
        border-radius: 10px;
        color: {TEXT_DIM};
        font-size: 10px;
        min-width: 52px;
        max-width: 64px;
        min-height: 40px;
        max-height: 52px;
        padding: 4px 2px;
        icon-size: 22px;
    }}
    QPushButton[catIcon="true"]:hover {{
        background: {OVERLAY};
        color: {TEXT};
    }}
    QPushButton[catIcon="true"]:checked {{
        color: {ACCENT};
    }}

    /* ---- page nav arrows ---- */
    QPushButton[pageNav="true"] {{
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 14px;
        color: {TEXT};
        font-size: 16px;
        min-width: 28px; max-width: 28px;
        min-height: 28px; max-height: 28px;
        padding: 0;
        icon-size: 28px;
    }}
    QPushButton[pageNav="true"]:hover {{ background: rgba(255,255,255,0.18); border-color: rgba(255,255,255,0.15); }}
    QPushButton[pageNav="true"]:disabled {{ color: rgba(255,255,255,0.25); background: transparent; border-color: transparent; }}

    /* ---- context menu ---- */
    QMenu {{
        background: {SURFACE};
        color: {TEXT};
        border: 1px solid {BORDER};
        border-radius: 10px;
        padding: 6px;
    }}
    QMenu::item {{
        padding: 7px 28px 7px 14px;
        border-radius: 6px;
    }}
    QMenu::item:selected {{
        background: {ACCENT};
        color: {ACCENT_TEXT};
    }}
    QMenu::item:disabled {{ color: {TEXT_DIM}; }}
    QMenu::separator {{
        height: 1px;
        background: {BORDER};
        margin: 5px 10px;
    }}

    /* ---- folder dialog ---- */
    #folderDialog {{
        background: {SURFACE};
        border-radius: 18px;
    }}
    QLineEdit#folderName {{
        background: transparent;
        border: none;
        border-bottom: 1px solid transparent;
        color: {TEXT};
        font-size: 18px;
        font-weight: 600;
    }}
    QLineEdit#folderName:focus {{
        border-bottom: 1px solid {ACCENT};
    }}
    QPushButton[roundBtn="true"] {{
        background: {OVERLAY};
        border: none;
        border-radius: 18px;
        color: {TEXT};
        min-width: 36px; max-width: 36px;
        min-height: 36px; max-height: 36px;
        font-size: 18px;
        padding: 0;
    }}
    QPushButton[roundBtn="true"]:hover {{ background: rgba(255,255,255,0.16); }}
    QPushButton[roundBtn="true"][danger="true"]:hover {{ background: #e35d5d; color: {ACCENT_TEXT}; }}
    QPushButton[accentBtn="true"] {{
        background: {ACCENT};
        color: {ACCENT_TEXT};
        border: none;
        border-radius: 16px;
        padding: 8px 18px;
        font-weight: 600;
    }}
    QPushButton[accentBtn="true"]:hover {{ background: #5abcf0; }}

    /* ---- picker ---- */
    #pickerDialog {{
        background: {SURFACE};
        border-radius: 18px;
    }}
    QListWidget#pickerList {{
        background: {BG};
        border: 1px solid {BORDER};
        border-radius: 10px;
        padding: 6px;
    }}
    QListWidget#pickerList::item {{
        padding: 6px 8px;
        border-radius: 6px;
    }}
    QListWidget#pickerList::item:hover, QListWidget#pickerList::item:selected {{
        background: {ACCENT};
        color: {ACCENT_TEXT};
    }}

    QScrollBar:vertical {{
        background: transparent;
        width: 10px;
    }}
    QScrollBar::handle:vertical {{
        background: rgba(255,255,255,0.18);
        border-radius: 5px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{ background: rgba(255,255,255,0.30); }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{ background: transparent; height: 10px; }}
    QScrollBar::handle:horizontal {{
        background: rgba(255,255,255,0.18);
        border-radius: 5px;
        min-width: 30px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

    QLabel#hint {{
        color: {TEXT_DIM};
        font-size: 12px;
    }}
    QLabel#empty {{
        color: {TEXT_DIM};
        font-size: 15px;
    }}
    """
