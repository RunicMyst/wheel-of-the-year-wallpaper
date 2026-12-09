#!/usr/bin/env python3
"""Launcher: open the Wheel of the Year app.

The app is a window onto the wallpaper — it does not draw it on a schedule. That is the
systemd timer's job, and it keeps doing it whether this has ever been opened or not.

If PyQt6 isn't installed, this says so plainly and opens config.toml in a text editor, so the
desktop icon always does something rather than appearing to do nothing.
"""
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))
# The user's folders live next to the code in the workshop, and one level up in a release.
HOME = APP if (APP / "backgrounds").is_dir() else APP.parent

MISSING = """The Wheel of the Year app needs PyQt6, which isn't installed.

On Kubuntu or Ubuntu:    sudo apt install python3-pyqt6
On Fedora:               sudo dnf install python3-pyqt6

The wallpaper itself is not affected and keeps changing every day — the daily timer does that
on its own and needs none of this. Opening config.toml in a text editor instead; every setting
has its explanation written beside it."""


def main():
    try:
        from wheel_of_year.app_ui import main as window
    except ImportError as e:
        if "PyQt6" not in str(e):
            raise
        print(MISSING, file=sys.stderr)
        try:    # say it on screen too, for someone who started this from the desktop icon
            subprocess.run(["kdialog", "--sorry", MISSING], timeout=120, check=False)
        except (FileNotFoundError, subprocess.SubprocessError):
            pass
        opener = "open" if sys.platform == "darwin" else "xdg-open"
        if sys.platform.startswith("win"):
            subprocess.Popen(["cmd", "/c", "start", "", str(HOME / "config.toml")])
        else:
            subprocess.Popen([opener, str(HOME / "config.toml")])
        return 1
    return window(HOME)


if __name__ == "__main__":
    sys.exit(main())
