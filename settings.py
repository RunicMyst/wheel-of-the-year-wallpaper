#!/usr/bin/env python3
"""Launcher: open the Settings window.

If PyQt6 isn't installed, this says so plainly and opens config.toml in a text editor instead,
so the Settings shortcut always does something useful rather than appearing to do nothing.
"""
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))
# The user's folders live next to the code in the workshop, and one level up in a release.
HOME = APP if (APP / "backgrounds").is_dir() else APP.parent

MISSING = """The Settings window needs PyQt6, which isn't installed.

On Kubuntu or Ubuntu:    sudo apt install python3-pyqt6
On Fedora:               sudo dnf install python3-pyqt6

Opening config.toml in a text editor instead. Everything the window can change can be
changed in that file — each setting has its explanation written beside it."""


def open_in_editor(path):
    if sys.platform.startswith("win"):
        subprocess.Popen(["cmd", "/c", "start", "", str(path)])
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])


def main():
    try:
        from wheel_of_year.settings_ui import main as window
    except ImportError as e:
        if "PyQt6" not in str(e):
            raise
        print(MISSING, file=sys.stderr)
        try:    # say it on screen too, for someone who started this from a shortcut
            subprocess.run(["kdialog", "--sorry", MISSING], timeout=120, check=False)
        except (FileNotFoundError, subprocess.SubprocessError):
            pass
        open_in_editor(HOME / "config.toml")
        return 1
    return window(HOME)


if __name__ == "__main__":
    sys.exit(main())
