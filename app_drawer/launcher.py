"""Launch apps from AppEntry objects.

The .desktop Exec line is a minefield: quoted args, field codes (%f, %U, %c...),
an `env VAR=x` prefix, and the Terminal=true flag. We defuse it all here so the
UI never has to think about it again.
"""
from __future__ import annotations

import os
import shlex
import shutil
import subprocess
from pathlib import Path

from .apps import AppEntry, split_exec

# %i -> --icon <name>, %c -> app name, %k -> desktop file path
_SUBST = {
    "%i": "icon",
    "%c": "name",
    "%k": "file_path",
}


def _expand_field_codes(argv: list[str], app: AppEntry) -> list[str]:
    out: list[str] = []
    for token in argv:
        if token in _SUBST:
            value = getattr(app, _SUBST[token])
            if not value:
                continue
            if token == "%i":
                out.extend(["--icon", value])
            else:
                out.append(value)
        elif token.startswith("%") and len(token) >= 2 and token[1] in "fFuUdDnNvm":
            continue  # file/url codes - we launch apps, not documents
        else:
            out.append(token)
    return out


def resolve_command(argv: list[str]) -> str:
    """Resolve a bare command name to an absolute path when possible."""
    if not argv:
        return ""
    first = argv[0].strip('"\'')
    if "/" in first:
        return first
    return shutil.which(first) or first


def find_terminal() -> str | None:
    for candidate in (
        "konsole", "gnome-terminal", "xfce4-terminal", "kgx",
        "x-terminal-emulator", "kitty", "alacritty", "urxvt", "xterm",
    ):
        if shutil.which(candidate):
            return candidate
    return None


def launch(app: AppEntry, cwd: str | None = None) -> bool:
    """Launch an app. Returns True on success (process spawned)."""
    argv, env_extra = split_exec(app.exec_line)
    if not argv:
        return False

    argv = _expand_field_codes(argv, app)
    argv[0] = resolve_command(argv)
    if not argv[0]:
        return False

    if app.terminal:
        term = find_terminal()
        if not term:
            return False
        if term == "konsole":
            argv = [term, "--hold", "-e", *argv]
        elif term == "gnome-terminal":
            argv = [term, "--", *argv]
        elif term in ("kgx", "x-terminal-emulator"):
            argv = [term, "-e", *argv]
        else:
            argv = [term, "-e", *argv]

    env = {**os.environ, **env_extra}
    workdir = cwd or app.path or str(Path.home())
    try:
        subprocess.Popen(
            argv,
            env=env,
            cwd=workdir,
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        return False
    return True
