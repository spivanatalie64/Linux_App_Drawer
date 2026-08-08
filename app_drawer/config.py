"""Persist manual folders, hidden apps, and UI prefs to a JSON config file.

This is the memory of the drawer. Folders you build by dragging icons onto each
other live here, so they survive restarts and don't forget your feelings.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path

DEFAULT_CONFIG_DIR = Path.home() / ".config" / "linux-app-drawer"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "config.json"

_DEFAULTS = {
    "groups": {},      # folder name -> [desktop_id, ...]
    "hidden": [],      # desktop_ids the user hid from the drawer
    "settings": {},    # last category, window size, etc.
}


class Config:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else DEFAULT_CONFIG_FILE
        self._lock = threading.Lock()
        self.data = json.loads(json.dumps(_DEFAULTS))
        self.load()

    # ---------- io ----------
    def load(self) -> None:
        try:
            raw = self.path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return
        try:
            loaded = json.loads(raw)
        except json.JSONDecodeError:
            return
        if isinstance(loaded, dict):
            for key, value in _DEFAULTS.items():
                self.data[key] = loaded.get(key, value)

    def save(self) -> None:
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_name(self.path.name + ".tmp")
            tmp.write_text(
                json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            tmp.replace(self.path)

    # ---------- folders / groups ----------
    @property
    def groups(self) -> dict[str, list[str]]:
        return self.data["groups"]

    def group_names(self) -> list[str]:
        return sorted(self.groups.keys())

    def unique_name(self, base: str) -> str:
        name = base or "New folder"
        existing = set(self.groups)
        if name not in existing:
            return name
        i = 2
        while f"{name} ({i})" in existing:
            i += 1
        return f"{name} ({i})"

    def create_group(self, name: str, members: list[str] | None = None) -> str:
        name = self.unique_name(name)
        self.groups[name] = list(members or [])
        self.save()
        return name

    def delete_group(self, name: str) -> None:
        self.groups.pop(name, None)
        self.save()

    def rename_group(self, old: str, new: str) -> str | None:
        if old not in self.groups or new == old:
            return None
        new = self.unique_name(new)
        self.groups[new] = self.groups.pop(old)
        self.save()
        return new

    def group_members(self, name: str) -> list[str]:
        return list(self.groups.get(name, []))

    def add_to_group(self, name: str, desktop_id: str) -> None:
        members = self.groups.setdefault(name, [])
        if desktop_id not in members:
            members.append(desktop_id)
            self.save()

    def remove_from_group(self, name: str, desktop_id: str) -> None:
        members = self.groups.get(name, [])
        if desktop_id in members:
            members.remove(desktop_id)
            if not members:
                self.delete_group(name)
            else:
                self.save()

    def folder_containing(self, desktop_id: str) -> str | None:
        for name, members in self.groups.items():
            if desktop_id in members:
                return name
        return None

    # ---------- visibility ----------
    @property
    def hidden(self) -> list[str]:
        return self.data["hidden"]

    def hide(self, desktop_id: str) -> None:
        if desktop_id not in self.data["hidden"]:
            self.data["hidden"].append(desktop_id)
            self.save()

    def unhide(self, desktop_id: str) -> None:
        if desktop_id in self.data["hidden"]:
            self.data["hidden"].remove(desktop_id)
            self.save()

    # ---------- settings ----------
    def get_setting(self, key: str, default=None):
        return self.data["settings"].get(key, default)

    def set_setting(self, key: str, value) -> None:
        if self.data["settings"].get(key) == value:
            return
        self.data["settings"][key] = value
        self.save()
