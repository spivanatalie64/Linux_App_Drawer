"""Tests for Linux App Drawer core modules.

Run with:  .venv/bin/python -m pytest tests/  (or unittest: python tests/run_tests.py)
Pure-logic tests: apps, categorizer, config, launcher — no Qt needed.
"""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app_drawer.apps import AppEntry, parse_desktop, scan_apps, split_exec
from app_drawer.categorizer import GROUP_ORDER, build_auto_groups, group_for
from app_drawer.config import Config
from app_drawer.launcher import _expand_field_codes, find_terminal, launch, resolve_command


def _write_desktop(dir_: Path, name: str, **kv) -> Path:
    lines = ["[Desktop Entry]", "Type=Application"]
    lines += [f"{k}={v}" for k, v in kv.items()]
    p = dir_ / name
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


class TestSplitExec(unittest.TestCase):
    def test_plain(self):
        argv, env = split_exec("firefox --new-window %U")
        self.assertEqual(argv, ["firefox", "--new-window", "%U"])
        self.assertEqual(env, {})

    def test_env_prefix(self):
        argv, env = split_exec("env FOO=bar BAZ=qux firefox %U")
        self.assertEqual(argv, ["firefox", "%U"])
        self.assertEqual(env, {"FOO": "bar", "BAZ": "qux"})

    def test_env_usr_bin(self):
        argv, env = split_exec("/usr/bin/env BAM=1 xterm -e htop")
        self.assertEqual(argv, ["xterm", "-e", "htop"])
        self.assertEqual(env, {"BAM": "1"})

    def test_quoted(self):
        argv, env = split_exec('sh -c "echo hi && echo bye"')
        self.assertEqual(argv, ["sh", "-c", "echo hi && echo bye"])

    def test_empty(self):
        argv, env = split_exec("")
        self.assertEqual(argv, [])
        self.assertEqual(env, {})


class TestCategorizer(unittest.TestCase):
    def test_known_mapping(self):
        self.assertEqual(group_for(["Game"]), "Games")
        self.assertEqual(group_for(["Qt", "KDE", "Game"]), "Games")
        self.assertEqual(group_for(["Graphics"]), "Graphics")
        self.assertEqual(group_for(["Network", "WebBrowser"]), "Internet")

    def test_toolkit_fallback(self):
        self.assertEqual(group_for(["Qt", "KDE"]), "Utilities")

    def test_unknown_fallback(self):
        self.assertEqual(group_for(["QScience", "Whatever"]), "Other")
        self.assertEqual(group_for([]), "Other")

    def test_build_groups_sorted(self):
        apps = {
            "z.desktop": AppEntry("z.desktop", "Zebra"),
            "a.desktop": AppEntry("a.desktop", "Alpha"),
        }
        groups = build_auto_groups(apps)
        self.assertIn("Other", groups)
        self.assertEqual(groups["Other"], ["a.desktop", "z.desktop"])
        self.assertEqual(list(groups), GROUP_ORDER)


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "config.json"
        self.cfg = Config(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def test_roundtrip(self):
        name = self.cfg.create_group("Games", ["a.desktop", "b.desktop"])
        self.cfg.add_to_group(name, "c.desktop")
        self.cfg.hide("hidden.desktop")
        cfg2 = Config(self.path)
        self.assertEqual(cfg2.groups["Games"], ["a.desktop", "b.desktop", "c.desktop"])
        self.assertEqual(cfg2.hidden, ["hidden.desktop"])

    def test_unique_name(self):
        self.cfg.create_group("Games")
        self.assertEqual(self.cfg.unique_name("Games"), "Games (2)")

    def test_rename_group(self):
        self.cfg.create_group("Old", ["a.desktop"])
        self.assertEqual(self.cfg.rename_group("Old", "New"), "New")
        self.assertEqual(self.cfg.group_members("New"), ["a.desktop"])
        self.assertNotIn("Old", self.cfg.groups)

    def test_remove_last_auto_deletes(self):
        self.cfg.create_group("Solo", ["a.desktop"])
        self.cfg.remove_from_group("Solo", "a.desktop")
        self.assertNotIn("Solo", self.cfg.groups)

    def test_settings(self):
        self.cfg.set_setting("last_category", "Games")
        self.assertEqual(self.cfg.get_setting("last_category"), "Games")
        cfg2 = Config(self.path)
        self.assertEqual(cfg2.get_setting("last_category"), "Games")

    def test_handles_corrupt(self):
        self.path.write_text("{ not json", encoding="utf-8")
        cfg = Config(self.path)
        self.assertEqual(cfg.groups, {})


class TestLauncher(unittest.TestCase):
    def test_field_codes(self):
        app = AppEntry(
            desktop_id="x.desktop", name="My App",
            exec_line="", icon="myicon", file_path="/tmp/x.desktop",
        )
        out = _expand_field_codes(["foo", "%i", "%c", "%k", "%U", "%f"], app)
        self.assertEqual(out, ["foo", "--icon", "myicon", "My App", "/tmp/x.desktop"])

    def test_dropped_codes(self):
        app = AppEntry(desktop_id="x.desktop", name="X")
        out = _expand_field_codes(["app", "%F", "%u", "arg"], app)
        self.assertEqual(out, ["app", "arg"])

    def test_resolve_command(self):
        self.assertIn("/", resolve_command(["sh"]))
        self.assertEqual(resolve_command(["/usr/bin/ls"]), "/usr/bin/ls")

    def test_find_terminal(self):
        # At least one of the common ones should exist on a desktop box,
        # and the result must be on PATH.
        term = find_terminal()
        if term is not None:
            import shutil
            self.assertIsNotNone(shutil.which(term))

    def test_launch_failure(self):
        # exec line with nonexistent binary should return False, not crash.
        app = AppEntry(desktop_id="x.desktop", name="X", exec_line="/nonexistent-bin-xyz --flag")
        self.assertFalse(launch(app))


class TestScan(unittest.TestCase):
    def test_scan_finds_real_apps(self):
        apps = scan_apps()
        self.assertGreater(len(apps), 0)
        # every entry is installed
        for app in apps.values():
            self.assertTrue(app.is_installed(), f"{app.desktop_id} not installed?")

    def test_parse_desktop_dirs(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            _write_desktop(p, "test.desktop", Name="Test App", Exec="/bin/true", Icon="x")
            app = parse_desktop(p / "test.desktop")
            self.assertIsNotNone(app)
            self.assertEqual(app.name, "Test App")

    def test_parse_desktop_hidden(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            _write_desktop(p, "h.desktop", Name="H", Exec="/bin/true", NoDisplay="true")
            self.assertIsNone(parse_desktop(p / "h.desktop"))


if __name__ == "__main__":
    unittest.main()
