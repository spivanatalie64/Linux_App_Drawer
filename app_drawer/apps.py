"""App catalog: scan XDG .desktop files and parse them into AppEntry objects.

The spec we are implementing (loosely, because we are feral) is the freedesktop
Desktop Entry Specification. We pull Name, Exec, Icon, Categories, Terminal,
NoDisplay, Hidden, etc. and turn them into something the UI can use.
"""
from __future__ import annotations

import os
import shlex
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

APP_DIRS = [
    Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))) / "applications",
] + [
    Path(p) / "applications"
    for p in os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
]

# Field codes that mean "give me a file/url list" - we drop them because we
# launch apps, we don't open documents.
_DROPPED_FIELD_CODES = {"%f", "%F", "%u", "%U", "%d", "%D", "%n", "%N", "%v", "%m"}


@dataclass
class AppEntry:
    desktop_id: str
    name: str
    generic_name: str = ""
    comment: str = ""
    exec_line: str = ""
    icon: str = ""
    categories: list[str] = field(default_factory=list)
    keywords: str = ""
    terminal: bool = False
    hidden: bool = False
    no_display: bool = False
    path: str = ""
    file_path: str = ""

    @property
    def searchable_text(self) -> str:
        return " ".join(
            [self.name, self.generic_name, self.comment, self.keywords, *self.categories]
        ).lower()

    @property
    def executable(self) -> Optional[str]:
        """First real token of the Exec line (env prefix stripped)."""
        tokens, _ = split_exec(self.exec_line)
        if not tokens:
            return None
        first = tokens[0]
        # strip quotes that shlex may have left if something was pre-quoted
        return first.strip('"\'')

    def is_installed(self) -> bool:
        exe = self.executable
        if not exe:
            return False
        if "/" in exe:
            return os.access(exe, os.X_OK)
        return shutil.which(exe) is not None


def split_exec(line: str) -> tuple[list[str], dict[str, str]]:
    """Split an Exec line into (argv, extra_env). Handles the `env VAR=x prog`
    prefix that some .desktop files use (looking at you, snapcraft)."""
    line = (line or "").strip()
    env_extra: dict[str, str] = {}
    if line.startswith("/usr/bin/env ") or line.startswith("env "):
        rest = line.split(None, 1)[1] if " " in line else ""
        rest_tokens = shlex.split(rest)
        while rest_tokens and "=" in rest_tokens[0]:
            key, _, value = rest_tokens.pop(0).partition("=")
            env_extra[key] = value
        line = " ".join(shlex.quote(t) for t in rest_tokens)
    try:
        argv = shlex.split(line)
    except ValueError:
        argv = line.split()
    return argv, env_extra


def _first_localized(kv: dict[str, str], key: str, lang: str) -> str:
    """Pick the best localized value: exact LANG match, then 2-letter prefix."""
    base = kv.get(key, "")
    if lang:
        exact = kv.get(f"{key}[{lang}]")
        if exact:
            return exact
        prefix = lang.split("_")[0]
        prefixed = kv.get(f"{key}[{prefix}]")
        if prefixed:
            return prefixed
    return base


def parse_desktop(path: Path) -> Optional[AppEntry]:
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if "[Desktop Entry]" not in raw:
        return None

    kv: dict[str, str] = {}
    in_entry = False
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            in_entry = line == "[Desktop Entry]"
            continue
        if not in_entry or not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
            kv[key.strip()] = value.strip()

    if kv.get("Type") != "Application":
        return None
    if kv.get("Hidden", "false").lower() in ("true", "1"):
        return None
    if kv.get("NoDisplay", "false").lower() in ("true", "1"):
        return None

    lang = os.environ.get("LANG", "")
    categories = [c for c in kv.get("Categories", "").split(";") if c]

    return AppEntry(
        desktop_id=path.name,
        name=_first_localized(kv, "Name", lang) or path.stem,
        generic_name=_first_localized(kv, "GenericName", lang),
        comment=_first_localized(kv, "Comment", lang),
        exec_line=kv.get("Exec", ""),
        icon=kv.get("Icon", ""),
        categories=categories,
        keywords=kv.get("Keywords", ""),
        terminal=kv.get("Terminal", "false").lower() in ("true", "1"),
        hidden=kv.get("Hidden", "false").lower() in ("true", "1"),
        no_display=kv.get("NoDisplay", "false").lower() in ("true", "1"),
        path=kv.get("Path", ""),
        file_path=str(path),
    )


def scan_apps() -> dict[str, AppEntry]:
    """Scan all XDG application dirs. Earlier dirs win on id collisions."""
    seen: dict[str, AppEntry] = {}
    seen_files: set[str] = set()
    for app_dir in APP_DIRS:
        if not app_dir.is_dir():
            continue
        for path in sorted(app_dir.iterdir()):
            if path.suffix != ".desktop":
                continue
            if path.name in seen_files:
                continue
            seen_files.add(path.name)
            app = parse_desktop(path)
            if app is None:
                continue
            if not app.is_installed():
                continue
            seen[app.desktop_id] = app
    return seen
