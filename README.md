# Linux App Drawer

An Android-style application drawer for the Linux desktop, with **app grouping**
like your phone. Dark theme, paged grid, live search, drag-onto-each-other
folders, and auto-categorization straight from the `.desktop` files.

Built with Python + PySide6 (Qt), so it works on KDE, GNOME, XFCE — anywhere Qt
runs.

## Features

- **Android-style paged grid** — apps laid out in pages, slide left/right with
  the mouse wheel, page keys, or the dot indicator.
- **Live search** — fuzzy-free substring match over name, generic name,
  comment, keywords, and categories. `Ctrl+F` to jump to the box, `Esc` to clear.
- **Auto-grouping** — apps are sorted into category chips
  (`All / Games / Graphics / Multimedia / Internet / Office / Development /
  System / Settings / Utilities / Education / Science / Finance / Other`)
  by parsing the `Categories=` line of each `.desktop` file.
- **Drag-to-group, Android style** — drag one app onto another to create a
  folder. Drag an app onto a folder tile (or into an open folder window) to add
  it. Drag the wrong one? Right-click the folder tile to manage it.
- **Folder management** — rename, delete, add via searchable picker, or drag
  and drop. Deleting a folder returns its apps to the drawer.
- **Hide apps** — right-click → *Hide from drawer*. Manage them from the menu
  (☰ → *Manage hidden apps*) to bring individual apps or everything back.
- **Correct launching** — handles `Terminal=true` apps (auto-detects konsole,
  gnome-terminal, xfce4-terminal, …), `env VAR=x` prefixes, and `.desktop` field
  codes (`%U`, `%i`, `%c`, `%k` are handled; file-list codes are dropped).
- **Persistence** — folders, hidden apps, last category, and window geometry
  live in `~/.config/linux-app-drawer/config.json`.

## Quick start

```bash
./run.sh
```

First run creates a virtualenv and installs PySide6 automatically. Requires
Python 3.10+.

Install it as a launcher entry (so the drawer shows up in your own app menu):

```bash
./run.sh --install
```

## Controls

| Input                    | Action                                   |
| ------------------------ | ---------------------------------------- |
| Mouse wheel              | flip page                                |
| `←` / `→`, `PgUp` / `PgDn` | flip page                              |
| `Home` / `End`           | first / last page                        |
| `Ctrl+F`                 | focus search                             |
| `Esc`                    | clear search                             |
| Click tile               | launch app                               |
| Right-click tile         | context menu (folders, hide, launch)     |
| Drag app → app           | create folder                            |
| Drag app → folder tile   | add to folder                            |
| Drag app → open folder   | add to folder                            |
| `Enter` on focused tile  | launch                                   |

## Project layout

```
Linux_App_Drawer/
├── run.sh                  # bootstrap + run
├── main.py                 # entry point
├── tests/                  # unittest suite (python -m unittest discover -s tests)
└── app_drawer/
    ├── apps.py             # .desktop scanning & parsing
    ├── categorizer.py      # Categories= -> category mapping
    ├── config.py           # JSON persistence
    ├── launcher.py         # Exec parsing + process launching
    └── ui/
        ├── window.py       # main drawer window
        ├── paged_grid.py   # paged grid with slide animation
        ├── app_tile.py     # icon+label tile (drag & drop)
        ├── folder_view.py  # folder popup + app picker
        ├── hidden_view.py  # hidden-apps manager
        ├── category_bar.py # category chips
        └── theme.py        # dark theme + geometry constants
```

## Configuration

The config file is plain JSON — you can edit it by hand if you like:

```json
{
  "groups":   { "Games": ["org.kde.kpat.desktop", "steam.desktop"] },
  "hidden":   ["kdeconnect.desktop"],
  "settings": { "last_category": "All" }
}
```

## Troubleshooting

- **Wayland warnings on startup**: harmless on X11. `run.sh` sets
  `QT_QPA_PLATFORM=xcb` by default; override it if your session differs.
- **Missing icons**: the drawer falls back to the system
  `application-x-executable` theme icon.
- **An app won't launch**: right-click → *Open .desktop file* and check its
  `Exec=` line; some bundled apps need arguments we can't know.
