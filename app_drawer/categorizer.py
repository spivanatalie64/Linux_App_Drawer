"""Auto-group apps into Android-style categories based on their Categories= line.

The freedesktop spec says the *first* category in the list is the primary one,
so we scan in order and take the first token we recognize. KDE apps tend to
lead with "Qt;KDE;" noise, which is why specific tokens matter more than the
position - we just keep scanning until we hit something real.
"""
from __future__ import annotations

GROUP_ALL = "All"

# The order groups appear in the category bar.
GROUP_ORDER = [
    "All",
    "Games",
    "Graphics",
    "Multimedia",
    "Internet",
    "Messaging",
    "Social",
    "Office",
    "Development",
    "System",
    "Settings",
    "Utilities",
    "Education",
    "Science",
    "Finance",
    "Other",
]

# Token -> group. More specific tokens listed; we scan in list order.
_CATEGORY_GROUP: dict[str, str] = {
    # --- Games ---
    "Game": "Games", "ArcadeGame": "Games", "BoardGame": "Games",
    "CardGame": "Games", "LogicGame": "Games", "Simulation": "Games",
    "SportsGame": "Games", "StrategyGame": "Games", "ActionGame": "Games",
    "AdventureGame": "Games", "RolePlaying": "Games", "KidsGame": "Games",
    "Emulator": "Games", "PuzzleGame": "Games",
    # --- Graphics ---
    "Graphics": "Graphics", "2DGraphics": "Graphics", "3DGraphics": "Graphics",
    "RasterGraphics": "Graphics", "VectorGraphics": "Graphics",
    "Scanning": "Graphics", "OCR": "Graphics", "Photography": "Graphics",
    "Publishing": "Graphics", "Viewer": "Graphics", "ImageProcessing": "Graphics",
    "DigitalPhotography": "Graphics",
    # --- Multimedia ---
    "AudioVideo": "Multimedia", "Audio": "Multimedia", "Video": "Multimedia",
    "Midi": "Multimedia", "Mixer": "Multimedia", "Sequencer": "Multimedia",
    "Tuner": "Multimedia", "TV": "Multimedia", "AudioVideoEditing": "Multimedia",
    "Player": "Multimedia", "Recorder": "Multimedia", "DiscBurning": "Multimedia",
    "Music": "Multimedia",
    # --- Internet ---
    "Network": "Internet", "WebBrowser": "Internet", "Email": "Internet",
    "News": "Internet", "Feed": "Internet", "FileTransfer": "Internet",
    "P2P": "Internet", "RemoteAccess": "Internet", "Browser": "Internet",
    # --- Messaging ---
    "Chat": "Messaging", "IRCClient": "Messaging", "InstantMessaging": "Messaging",
    "Telephony": "Messaging", "TelephonyTools": "Messaging",
    # --- Social ---
    "Social": "Social", "SocialMedia": "Social", "SocialNetworking": "Social",
    # --- Office ---
    "Office": "Office", "WordProcessor": "Office", "Spreadsheet": "Office",
    "Presentation": "Office", "PIM": "Office", "Calendar": "Office",
    "ContactManagement": "Office", "Database": "Office", "Dictionary": "Office",
    "TextTools": "Office",
    # --- Development ---
    "Development": "Development", "IDE": "Development", "Building": "Development",
    "Debugger": "Development", "Profiling": "Development",
    "RevisionControl": "Development", "GUIDesigner": "Development",
    "ProjectManagement": "Development", "Translator": "Development",
    "TextEditor": "Development", "WebDevelopment": "Development",
    "Documentation": "Office",
    # --- System ---
    "System": "System", "Filesystem": "System", "Monitor": "System",
    "PackageManager": "System", "TerminalEmulator": "System", "Security": "System",
    "Accessibility": "System", "Core": "System",
    # --- Settings ---
    "Settings": "Settings", "DesktopSettings": "Settings",
    "HardwareSettings": "Settings", "Printing": "Settings",
    "X-Settings": "Settings", "X-GNOME-Settings-Panel": "Settings",
    "X-GNOME-DevicesSettings": "Settings", "X-GNOME-PersonalizationSettings": "Settings",
    # --- Utilities ---
    "Utility": "Utilities", "Archiving": "Utilities", "Compression": "Utilities",
    "FileTools": "Utilities", "FileManager": "Utilities", "Calculator": "Utilities",
    "TextUtility": "Utilities", "Clock": "Utilities", "Note": "Utilities",
    # --- Education / Science / Finance ---
    "Education": "Education", "Languages": "Education", "Geography": "Education",
    "Art": "Education", "Construction": "Education", "MusicEducation": "Education",
    "Geology": "Science", "Science": "Science", "Astronomy": "Science",
    "Biology": "Science", "Chemistry": "Science", "ComputerScience": "Science",
    "Electronics": "Science", "Engineering": "Science", "Math": "Science",
    "Physics": "Science", "Robotics": "Science", "Spirituality": "Science",
    "Finance": "Finance", "Accounting": "Finance", "Money": "Finance",
}

_TOOLKIT_TOKENS = {"Qt", "KDE", "GTK", "GNOME", "LXQt", "XFCE", "X-GNOME"}

FALLBACK_GROUP = "Other"


def group_for(categories: list[str]) -> str:
    """Return the primary auto-group for a list of category tokens."""
    for token in categories:
        group = _CATEGORY_GROUP.get(token)
        if group:
            return group
    # KDE/Qt/GNOME apps that didn't declare a real category are just utilities.
    if any(t in categories for t in _TOOLKIT_TOKENS):
        return "Utilities"
    return FALLBACK_GROUP


def build_auto_groups(apps: dict[str, "object"]) -> dict[str, list[str]]:
    """Map group name -> list of desktop_ids."""
    groups: dict[str, list[str]] = {g: [] for g in GROUP_ORDER}
    for desktop_id, app in apps.items():
        groups[group_for(app.categories)].append(desktop_id)
    for g in groups:
        groups[g].sort(key=lambda i: apps[i].name.lower())
    return groups
