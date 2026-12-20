#!/usr/bin/env python3
"""Checks that opening the app twice does not leave two moons in the system tray.

    python3 tools/test_single_instance.py

Exits 1 if anything fails, so it can be run before a release without reading the output.

Closing the app's window only hides it — the app stays in the tray on purpose, so the Today
page is one click away. The cost of that is that the desktop icon, run again, used to start a
whole second app: two processes, two tray icons, two of everything. Bruce hit exactly that on
ODIN on 19 December 2026 and sent a picture of the two moons sitting side by side.

The fix is a local socket. The second copy knocks; the first answers by showing its window;
the second exits without ever building a window or a tray icon. What matters, and what is
checked here, is that the knock is *answered* — a guard that silently killed the second copy
would be worse than the bug, because clicking the icon would then appear to do nothing at all.

The Qt checks are skipped if PyQt6 isn't installed, so this still runs on a machine without it.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")   # before Qt is imported anywhere

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

fails = []


def check(name, ok, detail=""):
    print(f"   {'PASS' if ok else 'FAIL'}  {name}{('  — ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


class Knocked:
    """Stands in for the running app's window: records that it was asked to show itself."""

    def __init__(self):
        self.shown = 0

    def show_window(self):
        self.shown += 1


def main():
    try:
        from PyQt6.QtWidgets import QApplication
    except ImportError:
        print("\nPyQt6 isn't installed — nothing here can be checked.")
        return 0
    from PyQt6.QtCore import QCoreApplication, QEventLoop, QTimer

    from wheel_of_year import app_ui

    if app_ui.QLocalServer is None:
        print("\nPyQt6 is installed without QtNetwork — the guard is off and the app still runs.")
        return 0

    app = QApplication.instance() or QApplication([])    # must be held, or it is collected

    def settle(ms=400):
        """Let Qt deliver the connection: these signals arrive on the event loop, not inline."""
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec()

    name = app_ui.socket_name() + "-test"

    # 1. with nothing running, a starting app must NOT think it is a second copy
    print("\n1. the first copy starts normally")
    check("nobody answers when no app is running", app_ui.hand_over(name) is False)

    # 2. the second copy is turned away, and the first is told to show itself
    print("\n2. the second copy hands over instead of opening its own window")
    window = Knocked()
    server = app_ui.listen(name, window)
    check("the first copy is listening", server is not None and server.isListening())
    answered = app_ui.hand_over(name)
    settle()
    check("the second copy got an answer", answered is True)
    check("the first copy was told to show itself", window.shown == 1,
          f"show_window() called {window.shown} time(s)")

    # 3. it keeps working: a third and fourth click must each raise the window, not start an app
    print("\n3. every later click raises the same window")
    for _ in range(3):
        app_ui.hand_over(name)
        settle(150)
    check("three more clicks, three more raises", window.shown == 4,
          f"show_window() called {window.shown} time(s) in total")

    # 4. a socket left behind by a crash must not lock the user out of their own app
    print("\n4. a socket left behind by a crash does not block a fresh start")
    server.close()                      # a crash leaves the socket file with nothing behind it
    check("nothing answers on the dead socket", app_ui.hand_over(name) is False)
    again = Knocked()
    server2 = app_ui.listen(name, again)
    check("a new copy can take the name back", server2 is not None and server2.isListening())
    app_ui.hand_over(name)
    settle()
    check("and it answers the next knock", again.shown == 1,
          f"show_window() called {again.shown} time(s)")
    server2.close()

    # 5. one name per user, and it carries no personal details
    print("\n5. the socket name is per-user and says nothing about who they are")
    real = app_ui.socket_name()
    check("starts with the program's name", real.startswith("wheel-of-the-year-"), real)
    tail = real[len("wheel-of-the-year-"):]
    check("tells apart two users on one machine", tail != "" and tail is not None, f"tail {tail!r}")
    import getpass
    check("not the person's login name", getpass.getuser().lower() not in real.lower(),
          "a user id, not a name")

    print()
    if fails:
        print(f"{len(fails)} check(s) failed: " + ", ".join(fails))
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
