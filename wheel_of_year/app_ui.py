"""The Wheel of the Year app: one window for the wallpaper, its pictures and its settings.

The daily redraw is **not** done here. It stays a systemd timer, which runs whether or not this
app has ever been opened, and catches up ninety seconds after a boot — watched doing exactly
that on the laptop on 4 December 2026. An app that has to be running to do its job can be
closed, killed or simply never started again. So this is a window onto the thing, not the thing.

Closing the window leaves the app in the system tray; quitting from the tray closes it properly.
Either way the wallpaper keeps changing every day.
"""
import os
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QIcon, QPixmap
try:    # ships with PyQt6 on Kubuntu and Fedora alike; if a distro ever splits it out, go on
    from PyQt6.QtNetwork import QLocalServer, QLocalSocket
except ImportError:     # pragma: no cover - only on a build that ships PyQt6 without QtNetwork
    QLocalServer = QLocalSocket = None
from PyQt6.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QMainWindow,
                             QMenu, QMessageBox, QPushButton, QScrollArea, QSizePolicy,
                             QStackedWidget, QSystemTrayIcon, QVBoxLayout, QWidget)

from . import calendar as wheel_calendar
from . import folders, theme
from .folder_ui import FolderView
from .settings_ui import Settings

SABBATS = ["Samhain", "Yule", "Imbolc", "Ostara", "Beltane", "Litha", "Lughnasadh", "Mabon"]
MONTHS = ["January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December"]


def label(text, kind=None, wrap=False):
    w = QLabel(text)
    if kind:
        w.setObjectName(kind)
    w.setWordWrap(wrap)
    return w


def card(*widgets):
    box = QFrame()
    box.setObjectName("card")
    lay = QVBoxLayout(box)
    lay.setContentsMargins(16, 14, 16, 14)
    lay.setSpacing(6)
    for w in widgets:
        lay.addWidget(w) if isinstance(w, QWidget) else lay.addLayout(w)
    return box


class Render(QThread):
    """One render, off the window's own thread so the window keeps answering while it works.

    It runs the shipped launcher as a separate process rather than importing it. A render that
    somehow fails then cannot take the app down with it, and it is the very same command the
    timer runs — so what this previews is what tomorrow will actually draw.
    """
    done = pyqtSignal(bool, str, str)

    def __init__(self, home, out, size=None, day=None, set_wallpaper=False):
        super().__init__()
        self.home, self.out, self.size, self.day = Path(home), out, size, day
        self.set_wallpaper = set_wallpaper

    def command(self):
        """The command line this render will run.

        With set_wallpaper it is the bare launcher - exactly what the 00:01 timer runs, which
        draws into build/wallpaper and puts the picture on the desktop. Otherwise it draws to a
        file and leaves the desktop alone."""
        cmd = [sys.executable, str(self.home / "app" / "wheel-of-the-year.py")]
        if not self.set_wallpaper:
            cmd += ["--no-set", "--out", str(self.out)]
        if self.size:
            cmd += ["--size", self.size]
        if self.day:
            cmd += ["--date", self.day]
        return cmd

    def run(self):
        cmd = self.command()
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.SubprocessError) as e:
            self.done.emit(False, "", str(e))
            return
        self.done.emit(r.returncode == 0, r.stdout.strip(), r.stderr.strip())


class TodayPage(QWidget):
    """What is on the screen right now, and why it chose what it chose."""

    def __init__(self, home):
        super().__init__()
        self.home = Path(home)
        self.preview_file = self.home / "build" / "work" / "app-preview.jpg"
        self.job = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 8, 20, 20)
        lay.setSpacing(14)

        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setMinimumHeight(300)
        self.picture.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.picture.setStyleSheet(f"border: 1px solid {theme.c('border-strong')};"
                                   f"border-radius: 6px; background: #000;")
        lay.addWidget(self.picture, 1)

        self.caption = label("", "hint", wrap=True)
        self.timer_line = label("", "hint", wrap=True)
        lay.addWidget(card(self.caption, self.timer_line))

        row = QHBoxLayout()
        self.status = label("", "hint")
        row.addWidget(self.status, 1)
        self.redraw = QPushButton("Redraw the wallpaper now")
        self.redraw.setObjectName("primary")
        self.redraw.clicked.connect(self.do_redraw)
        row.addWidget(self.redraw)
        lay.addLayout(row)

        self.refresh()

    def newest(self):
        shots = sorted((self.home / "build" / "wallpaper").glob("wheel-of-the-year-*.jpg"))
        return shots[-1] if shots else None

    def refresh(self):
        if shot := self.newest():
            self.show_picture(shot)
        self.caption.setText(self.describe())
        self.timer_line.setText(self.timer_state())

    def show_picture(self, path):
        pix = QPixmap(str(path))
        if not pix.isNull():
            self.picture.setPixmap(pix.scaled(self.picture.width() - 8, self.picture.height() - 8,
                                              Qt.AspectRatioMode.KeepAspectRatio,
                                              Qt.TransformationMode.SmoothTransformation))
            self._pix = pix

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if getattr(self, "_pix", None):
            self.picture.setPixmap(self._pix.scaled(
                self.picture.width() - 8, self.picture.height() - 8,
                Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def describe(self):
        log = self.home / "build" / "log.txt"
        if not log.exists():
            return "No wallpaper has been drawn yet."
        for line in reversed(log.read_text(encoding="utf-8", errors="replace").splitlines()):
            if "|" in line and "background:" in line:
                head, *rest = line.split("|")
                when = head.split("  ")[0]
                facts = [p.strip() for p in rest]
                return f"{when}\n" + "\n".join(facts[:2])
        return "No wallpaper has been drawn yet."

    def timer_state(self):
        """When the wallpaper is next due to redraw itself, asked of whatever schedules it.

        Windows and Linux schedule it in completely different ways, and for a long time this
        asked systemd on both - so on Windows the page simply said "Could not ask about the
        daily timer", which is true, useless, and looks like something is broken when nothing
        is. Seen on a Windows laptop with the task registered and working perfectly.
        """
        if sys.platform.startswith("win"):
            return self._task_scheduler_state()
        try:
            out = subprocess.run(["systemctl", "--user", "list-timers",
                                  "wheel-of-the-year.timer", "--no-pager", "--no-legend"],
                                 capture_output=True, text=True, timeout=20).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return "Could not ask about the daily timer."
        if not out:
            return "The daily timer is not running — the wallpaper will not change on its own."
        parts = out.split()
        return f"Next automatic redraw: {' '.join(parts[:4])}"

    def _task_scheduler_state(self):
        """The same answer from Windows Task Scheduler, via schtasks.

        schtasks is used rather than the PowerShell cmdlet because it is present on every
        Windows and needs no PowerShell at all. Its output is localised, so the label is
        matched loosely and, failing that, the task is only reported as registered - better a
        modest true answer than a confident wrong one.
        """
        try:
            out = subprocess.run(["schtasks", "/query", "/tn", "Wheel of the Year Wallpaper",
                                  "/fo", "LIST"], capture_output=True, text=True, timeout=20,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError):
            return "Could not ask Task Scheduler about the daily task."
        if out.returncode != 0:
            return ("The daily task is not registered — the wallpaper will not change on its "
                    "own. Run Install.cmd again to put it back.")
        for line in out.stdout.splitlines():
            if ":" not in line:
                continue
            name, value = line.split(":", 1)
            if "next run" in name.strip().lower() and value.strip():
                when = value.strip()
                if when.upper().startswith("N/A"):
                    break
                return f"Next automatic redraw: {when}"
        return "The daily task is registered. It redraws at 00:01 and when you log in."

    def do_redraw(self):
        """The button says "Redraw the wallpaper now", so it redraws the wallpaper now.

        It did not always: it drew a preview and left the desktop alone, which looked to anyone
        pressing it like a button that does nothing. It now runs the same bare command the 00:01
        timer runs, so the picture on the screen changes."""
        self.redraw.setEnabled(False)
        self.status.setText("Drawing…")
        self.preview_file.parent.mkdir(parents=True, exist_ok=True)
        self.job = Render(self.home, self.preview_file, set_wallpaper=True)
        self.job.done.connect(self.drawn)
        self.job.start()

    def drawn(self, ok, out, err):
        self.redraw.setEnabled(True)
        if ok:
            self.show_picture(self.newest() or self.preview_file)
            self.status.setText("Drawn, and set as your wallpaper.")
            self.caption.setText(self.describe())
        else:
            self.status.setText("Could not draw it.")
            QMessageBox.warning(self, "Could not draw the wallpaper", err[-1500:] or "no message")


class PicturesPage(QWidget):
    """Every picture folder, how full it is, and which days would come out black.

    This page exists because of a real afternoon: pictures were moved around, and April and
    July quietly ended up with nothing in them — 61 days that would have drawn a plain black
    background. Nobody could see that by looking at folders. Here it is the first thing you see.
    """

    def __init__(self, home, on_open=None):
        super().__init__()
        self.home = Path(home)
        self.root = self.home / "backgrounds"
        self.on_open = on_open
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 8, 20, 20)
        outer.setSpacing(12)

        self.alarm = label("", "warn", wrap=True)
        outer.addWidget(self.alarm)

        area = QScrollArea()
        area.setWidgetResizable(True)
        self.inner = QWidget()
        self.grid = QGridLayout(self.inner)
        self.grid.setContentsMargins(0, 0, 8, 0)
        self.grid.setHorizontalSpacing(10)
        self.grid.setVerticalSpacing(6)
        area.setWidget(self.inner)
        outer.addWidget(area, 1)

        row = QHBoxLayout()
        row.addStretch(1)
        again = QPushButton("Look again")
        again.clicked.connect(self.refresh)
        row.addWidget(again)
        outer.addLayout(row)
        self.refresh()

    def count(self, folder):
        return len(folders.pictures(folder)) if folder.is_dir() else 0

    def fallback(self, month):
        """The folder an empty month would actually draw from, or None if nothing would.

        Asked by picking a day in the middle of that month and running the real choosing code,
        rather than reasoning about which Sabbat ought to be current — the same mistake that
        once had me name the wrong moon slot from its phase name.
        """
        day = date(date.today().year, MONTHS.index(month) + 1, 15)
        st = wheel_calendar.state_for(day, hemisphere="north")
        got = folders.pick(day, folders.month_folder(self.root, st.month),
                           self.root / st.sabbat, self.root / "Any")
        return got.parent.name if got else None

    def black_days(self):
        """Days in the year ahead that no folder covers. The app's own answer to "is it safe?"."""
        bad, day = [], date.today()
        for _ in range(365):
            st = wheel_calendar.state_for(day, hemisphere="north")
            if not folders.pick(day, folders.month_folder(self.root, st.month),
                                self.root / st.sabbat, self.root / "Any"):
                bad.append(day)
            day += timedelta(days=1)
        return bad

    def refresh(self):
        while self.grid.count():
            self.grid.takeAt(0).widget().deleteLater()

        bad = self.black_days()
        if bad:
            months = sorted({d.strftime("%B") for d in bad}, key=lambda m: MONTHS.index(m))
            self.alarm.setText(f"⚠  {len(bad)} days in the year ahead have no picture at all and "
                               f"would draw a plain black background: {', '.join(months)}. "
                               f"Put pictures in those folders, or make a folder called 'Any' "
                               f"as a catch-all.")
            self.alarm.setVisible(True)
        else:
            self.alarm.setVisible(False)

        r = 0
        for title, names, finder in (
                ("By month — used first, when it has pictures in it", MONTHS,
                 lambda n: folders.month_folder(self.root, n)),
                ("By Sabbat — used when the month's folder is empty", SABBATS,
                 lambda n: self.root / n),
                ("Any — used when both of those are empty", ["Any"], lambda n: self.root / n)):
            head = label(title, "hint")
            self.grid.addWidget(head, r, 0, 1, 3)
            r += 1
            for name in names:
                folder = finder(name) or (self.root / name)
                n = self.count(folder)
                # An empty folder is only a problem if nothing else covers those days. An empty
                # January falls back to Yule and is perfectly fine; an empty April with an empty
                # Ostara behind it is 30 black days. Saying "empty" to both would cry wolf.
                falls_to = self.fallback(name) if name in MONTHS and not n else None
                if n:
                    state, kind = f"{n} picture{'' if n == 1 else 's'}", "hint"
                elif falls_to:
                    state, kind = f"empty — uses {falls_to}", "hint"
                elif name in MONTHS:
                    state, kind = "empty — these days go black", "bad"
                else:
                    state, kind = "empty", "hint"
                dot = label("●")
                dot.setStyleSheet("background: transparent; color: " + theme.c(
                    "accent" if n else "failed" if kind == "bad" else "border-strong") + ";")
                self.grid.addWidget(dot, r, 0)
                self.grid.addWidget(label(name), r, 1)
                self.grid.addWidget(label(state, kind), r, 2)
                b = QPushButton("Open")
                b.setFixedWidth(84)
                b.clicked.connect(lambda _, f=folder: self.open_folder(f))
                self.grid.addWidget(b, r, 3)
                r += 1
            spacer = QLabel("")
            spacer.setFixedHeight(10)
            self.grid.addWidget(spacer, r, 0)
            r += 1
        self.grid.setColumnStretch(1, 1)
        self.grid.setRowStretch(r, 1)

    def open_folder(self, folder):
        """Show the folder in the app's own window, or hand it to the file manager if this
        page is being used on its own (the settings-only launcher, say)."""
        folder.mkdir(parents=True, exist_ok=True)
        if self.on_open:
            self.on_open(folder)
        else:
            subprocess.Popen(["xdg-open", str(folder)])


class WheelApp(QMainWindow):
    def __init__(self, home):
        super().__init__()
        self.home = Path(home)
        self.setWindowTitle("Wheel of the Year")
        theme.fit_to_screen(self, 1040, 820)
        self.quitting = False

        body = QWidget()
        self.setCentralWidget(body)
        row = QHBoxLayout(body)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        side = QWidget()
        side.setObjectName("sidebar")
        side.setFixedWidth(214)
        col = QVBoxLayout(side)
        col.setContentsMargins(0, 0, 0, 12)
        col.setSpacing(0)
        mark = label("Wheel of the Year")
        mark.setObjectName("wordmark")
        col.addWidget(mark)
        from . import __version__
        sub = label(f"VERSION {__version__}")
        sub.setObjectName("wordmark-sub")
        col.addWidget(sub)

        self.pages = QStackedWidget()
        self.buttons = []
        self.today = TodayPage(self.home)
        self.pictures = PicturesPage(self.home, on_open=self.open_folder)
        self.settings = Settings(self.home, on_applied=self.applied)

        for name, note, page in (
                ("Today", "What is on the screen now, and why", self.today),
                ("Pictures", "Which folder each day draws from", self.pictures),
                ("Settings", "How the wheel and its panel look", self.settings)):
            b = QPushButton(name)
            b.setCheckable(True)
            b.clicked.connect(lambda _, i=len(self.buttons): self.go(i))
            col.addWidget(b)
            self.buttons.append(b)
            self.pages.addWidget(self.wrap(name, note, page)[0])

        # The one page with no button of its own: a single folder, reached by opening one on
        # the Pictures page. Its title changes with the folder, so its labels are kept.
        self.folder = FolderView(self.home)
        self.folder.back.connect(lambda: self.go(1))
        self.folder.changed.connect(self.pictures.refresh)
        holder, self.folder_title, self.folder_note = self.wrap("", "", self.folder)
        self.pages.addWidget(holder)

        col.addStretch(1)
        hint = label("Closing this window leaves it in the tray.\nThe wallpaper changes daily "
                     "either way.", "hint", wrap=True)
        hint.setContentsMargins(16, 0, 16, 0)
        col.addWidget(hint)
        row.addWidget(side)
        row.addWidget(self.pages, 1)
        self.go(0)
        self.build_tray()

    def wrap(self, name, note, page):
        """A page under its own title strip. Returns the holder and the two labels, so a page
        whose title changes (one folder, say) can rewrite them later."""
        holder = QWidget()
        inner = QVBoxLayout(holder)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(0)
        bar = QWidget()
        bar.setObjectName("titlebar")
        bars = QVBoxLayout(bar)
        bars.setContentsMargins(0, 0, 0, 0)
        bars.setSpacing(0)
        t = label(name)
        t.setObjectName("pagetitle")
        n = label(note)
        n.setObjectName("pagenote")
        bars.addWidget(t)
        bars.addWidget(n)
        inner.addWidget(bar)
        inner.addWidget(page, 1)
        return holder, t, n

    def open_folder(self, folder):
        """Show one picture folder inside this window rather than handing it to Dolphin."""
        today = self.todays_picture()
        self.folder_title.setText(f"Pictures  ›  {folder.name}")
        self.folder_note.setText("Drag pictures in, or choose some to move or remove"
                                 + (" — the one marked is on the screen now"
                                    if today is not None and today.parent == folder else ""))
        self.folder.show_folder(folder, today)
        self.pages.setCurrentIndex(3)
        for n, b in enumerate(self.buttons):
            b.setChecked(n == 1)        # still inside Pictures, so Pictures stays lit

    def todays_picture(self):
        """The picture the wallpaper is drawing today, asked of the real choosing code."""
        day = date.today()
        root = self.home / "backgrounds"
        st = wheel_calendar.state_for(day, hemisphere="north")
        return folders.pick(day, folders.month_folder(root, st.month),
                            root / st.sabbat, root / "Any")

    def go(self, i):
        self.pages.setCurrentIndex(i)
        for n, b in enumerate(self.buttons):
            b.setChecked(n == i)
        if i == 0:
            self.today.refresh()
        elif i == 1:
            self.pictures.refresh()

    def applied(self):
        """Settings were saved and the wallpaper redrawn — show the new one."""
        self.today.refresh()
        self.pictures.refresh()

    # ---- the tray ------------------------------------------------------------------------

    def icon(self):
        for name in ("moon.png", "settings.png"):
            p = self.home / "app" / "assets" / "icons" / name
            if p.exists():
                return QIcon(str(p))
        return QIcon()

    def build_tray(self):
        self.setWindowIcon(self.icon())
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = None
            return
        self.tray = QSystemTrayIcon(self.icon(), self)
        self.tray.setToolTip("Wheel of the Year")
        menu = QMenu()
        for text, slot in (("Open", self.show_window),
                           ("Redraw the wallpaper now", self.today.do_redraw),
                           ("Pictures", self.show_pictures)):
            a = QAction(text, self)
            a.triggered.connect(slot)
            menu.addAction(a)
        menu.addSeparator()
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.really_quit)
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda why: self.show_window()
            if why == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()

    def show_pictures(self):
        self.show_window()
        self.go(1)

    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.today.refresh()

    def really_quit(self):
        self.quitting = True
        QApplication.quit()

    def closeEvent(self, e):
        if self.quitting or not self.tray:
            e.accept()
            return
        e.ignore()
        self.hide()
        self.tray.showMessage("Wheel of the Year",
                              "Still here in the tray. The wallpaper changes daily either way.",
                              self.icon(), 4000)


def socket_name():
    """One name per user, so two people logged into the same machine get a tray icon each."""
    who = os.getuid() if hasattr(os, "getuid") else os.environ.get("USERNAME", "user")
    return f"wheel-of-the-year-{who}"


def hand_over(name):
    """Ask a copy that is already running to come to the front. True if one answered.

    Closing the window only hides it, so without this a second click on the desktop icon starts
    a whole second app and leaves two moons sitting in the tray. Seen on ODIN, 19 December 2026.
    A socket beats a lock file here: a lock file left behind by a crash looks exactly like a
    running app, while nothing answers on a dead socket.
    """
    if QLocalSocket is None:
        return False        # no QtNetwork: behave as the app did before, second copy and all
    s = QLocalSocket()
    s.connectToServer(name)
    if not s.waitForConnected(500):
        return False
    s.write(b"show")
    s.waitForBytesWritten(500)
    s.disconnectFromServer()
    return True


def listen(name, w):
    """Answer the next copy that starts: show this window instead of letting it open its own."""
    if QLocalServer is None:
        return None
    QLocalServer.removeServer(name)   # a crash leaves the old socket behind; nothing is on it
    server = QLocalServer()
    server.listen(name)

    def knock():
        conn = server.nextPendingConnection()
        if conn is not None:
            conn.disconnectFromServer()
        w.show_window()

    server.newConnection.connect(knock)
    return server   # the caller must keep this, or Python collects it and the door shuts


def main(home):
    app = QApplication(sys.argv)
    name = socket_name()
    if hand_over(name):
        return 0            # a copy was already running and has just shown itself
    app.setApplicationName("Wheel of the Year")
    app.setApplicationDisplayName("Wheel of the Year")
    app.setStyleSheet(theme.stylesheet())
    app.setQuitOnLastWindowClosed(False)   # closing the window leaves it in the tray
    w = WheelApp(home)
    server = listen(name, w)               # noqa: F841 - held open for the life of the app
    w.show()
    QTimer.singleShot(200, w.today.refresh)
    return app.exec()
