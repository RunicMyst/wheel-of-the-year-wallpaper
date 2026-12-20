"""One picture folder, shown inside the app's own window instead of handing it to Dolphin.

A file manager shows files; this shows *pictures*, in the folder the wheel will actually draw
them from, and lets the three things anyone actually does to them happen here: put pictures in,
move them to another month, take them out again. Anything beyond that — renaming, sorting,
copying between discs — is still a file manager's job, so there is a button for that too.

Pictures are only ever copied in, never moved out of wherever they came from, and "Remove"
means the wastebasket, not gone. Nothing here can lose the original of anything.
"""
import shutil
import subprocess
from pathlib import Path

from PyQt6.QtCore import QSize, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QImage, QImageReader, QPixmap
from PyQt6.QtWidgets import (QComboBox, QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
                             QLabel, QMessageBox, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from . import folders, theme

TILE_W, THUMB_H = 208, 117       # 16:9, the shape of the screen these end up on
GAP = 14


def unique(folder, name):
    """A file name that isn't taken yet in this folder: 'beach.jpg' -> 'beach (2).jpg'."""
    out = folder / name
    n = 2
    while out.exists():
        out = folder / f"{out.stem.split(' (')[0]} ({n}){out.suffix}"
        n += 1
    return out


class Thumbs(QThread):
    """Thumbnails read off the window's thread, smallest work first.

    QImageReader is given the size wanted *before* it reads, so a 24-megapixel photograph is
    decoded straight down to a thumbnail instead of being loaded whole and then shrunk. A
    QPixmap may only be made on the window's own thread, so what crosses is a QImage.
    """
    one = pyqtSignal(int, QImage)

    def __init__(self, paths):
        super().__init__()
        self.paths = list(paths)
        self.stopping = False

    def stop(self):
        self.stopping = True
        self.wait(3000)

    def run(self):
        for i, p in enumerate(self.paths):
            if self.stopping:
                return
            r = QImageReader(str(p))
            r.setAutoTransform(True)          # honour the phone's rotation tag
            size = r.size()
            if size.isValid() and size.width() and size.height():
                scale = min(TILE_W / size.width(), THUMB_H / size.height())
                r.setScaledSize(QSize(max(1, round(size.width() * scale)),
                                      max(1, round(size.height() * scale))))
            img = r.read()
            if not img.isNull():
                self.one.emit(i, img)


class Tile(QFrame):
    """One picture. Click to select, double-click to see it big."""
    picked = pyqtSignal(object, bool)        # path, whether ctrl/shift was held
    opened = pyqtSignal(object)

    def __init__(self, path, today=False):
        super().__init__()
        self.path = path
        self.chosen = False
        self.setObjectName("tile")
        self.setFixedWidth(TILE_W + 12)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(4)
        self.shot = QLabel()
        self.shot.setFixedHeight(THUMB_H)
        self.shot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.shot.setText("…")
        lay.addWidget(self.shot)
        name = QLabel(path.name)
        name.setObjectName("hint")
        name.setWordWrap(False)
        name.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        # Elide by hand: a long file name must not be allowed to widen the tile and break the grid.
        if len(path.name) > 28:
            name.setText(path.name[:13] + "…" + path.name[-13:])
            name.setToolTip(path.name)
        lay.addWidget(name)
        # The line is there on every tile, empty on most of them: a marker that appears from
        # nowhere makes one tile taller than its neighbours and the whole row steps down.
        mark = QLabel("on the screen now" if today else "")
        mark.setObjectName("ontoday")
        mark.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(mark)
        self.paint()

    def show_image(self, img):
        self.shot.setPixmap(QPixmap.fromImage(img))

    def select(self, on):
        self.chosen = on
        self.paint()

    def paint(self):
        self.setStyleSheet(
            f"#tile {{ background: {theme.c('selection' if self.chosen else 'panel')};"
            f" border: 1px solid {theme.c('accent' if self.chosen else 'border')};"
            f" border-radius: 6px; }}")

    def mousePressEvent(self, e):
        add = bool(e.modifiers() & (Qt.KeyboardModifier.ControlModifier
                                    | Qt.KeyboardModifier.ShiftModifier))
        self.picked.emit(self.path, add)

    def mouseDoubleClickEvent(self, e):
        self.opened.emit(self.path)


class Peek(QDialog):
    """The picture, as big as the screen comfortably allows."""

    def __init__(self, path, parent=None):
        super().__init__(parent)
        self.setWindowTitle(path.name)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)
        shot = QLabel()
        shot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pm = QPixmap(str(path))
        if not pm.isNull():
            screen = self.screen().availableGeometry()
            pm = pm.scaled(int(screen.width() * 0.72), int(screen.height() * 0.72),
                           Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
            shot.setPixmap(pm)
        else:
            shot.setText("This file is not a picture I can read.")
        lay.addWidget(shot)
        foot = QHBoxLayout()
        where = QLabel(f"{path.parent.name} / {path.name}")
        where.setObjectName("hint")
        foot.addWidget(where)
        foot.addStretch(1)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        foot.addWidget(close)
        lay.addLayout(foot)


class Where(QDialog):
    """Which folder to move the chosen pictures to."""

    def __init__(self, root, here, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Move pictures")
        self.setMinimumWidth(360)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(12)
        lay.addWidget(QLabel("Move them to:"))
        self.box = QComboBox()
        self.folders = [d for d in sorted(root.iterdir()) if d.is_dir() and d != here]
        for d in self.folders:
            self.box.addItem(d.name)
        lay.addWidget(self.box)
        note = QLabel("The pictures are moved, not copied — they leave this folder.")
        note.setObjectName("hint")
        note.setWordWrap(True)
        lay.addWidget(note)
        row = QHBoxLayout()
        row.addStretch(1)
        no = QPushButton("Cancel")
        no.clicked.connect(self.reject)
        row.addWidget(no)
        yes = QPushButton("Move")
        yes.setObjectName("primary")
        yes.clicked.connect(self.accept)
        row.addWidget(yes)
        lay.addLayout(row)

    def chosen(self):
        return self.folders[self.box.currentIndex()] if self.folders else None


class FolderView(QWidget):
    """The pictures in one folder, with the few things worth doing to them."""
    back = pyqtSignal()
    changed = pyqtSignal()                   # something moved, arrived or left

    def __init__(self, home, parent=None):
        super().__init__(parent)
        self.home = home
        self.root = home / "backgrounds"
        self.folder = None
        self.today = None
        self.tiles = []
        self.chosen = []
        self.job = None
        self.columns = 0
        self.last_add = None
        self.setAcceptDrops(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 12, 20, 16)
        outer.setSpacing(10)

        top = QHBoxLayout()
        go = QPushButton("‹  All folders")
        go.clicked.connect(self.back.emit)
        top.addWidget(go)
        self.count = QLabel("")
        self.count.setObjectName("hint")
        top.addWidget(self.count)
        top.addStretch(1)
        add = QPushButton("Add pictures…")
        add.setObjectName("primary")
        add.clicked.connect(self.add)
        top.addWidget(add)
        outer.addLayout(top)

        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.inner = QWidget()
        self.grid = QGridLayout(self.inner)
        self.grid.setContentsMargins(0, 0, 8, 0)
        self.grid.setHorizontalSpacing(GAP)
        self.grid.setVerticalSpacing(GAP)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.area.setWidget(self.inner)
        outer.addWidget(self.area, 1)

        self.empty = QLabel("Nothing in here yet.\n\nDrag pictures onto this window, or press "
                            "Add pictures… — they are copied in, so your own copies stay where "
                            "they are.")
        self.empty.setObjectName("hint")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setWordWrap(True)
        outer.addWidget(self.empty, 1)

        bar = QHBoxLayout()
        self.what = QLabel("")
        self.what.setObjectName("hint")
        bar.addWidget(self.what)
        bar.addStretch(1)
        self.move_b = QPushButton("Move to…")
        self.move_b.clicked.connect(self.move)
        bar.addWidget(self.move_b)
        self.drop_b = QPushButton("Remove")
        self.drop_b.clicked.connect(self.remove)
        bar.addWidget(self.drop_b)
        self.dolphin = QPushButton("Open in file manager")
        self.dolphin.clicked.connect(
            lambda: subprocess.Popen(["xdg-open", str(self.folder)]) if self.folder else None)
        bar.addWidget(self.dolphin)
        outer.addLayout(bar)
        self.settled()

    # ---- showing a folder ----------------------------------------------------------------

    def show_folder(self, folder, today=None):
        """Point the view at `folder`. `today` is the picture the wallpaper is using now."""
        self.folder = folder
        self.today = today
        folder.mkdir(parents=True, exist_ok=True)
        self.refresh()

    def refresh(self):
        if self.job:
            self.job.stop()
            self.job = None
        while self.grid.count():
            self.grid.takeAt(0).widget().deleteLater()
        self.tiles, self.chosen = [], []

        pics = folders.pictures(self.folder)
        n = len(pics)
        self.count.setText(f"{self.folder.name} — "
                           + (f"{n} picture{'' if n == 1 else 's'}" if n else "empty"))
        self.empty.setVisible(not n)
        self.area.setVisible(bool(n))
        for p in pics:
            t = Tile(p, today=(self.today is not None and p == self.today))
            t.picked.connect(self.pick)
            t.opened.connect(lambda path: Peek(path, self).exec())
            self.tiles.append(t)
        self.columns = 0
        self.relayout()
        self.settled()
        if pics:
            self.job = Thumbs(pics)
            self.job.one.connect(self.thumb)
            self.job.start()

    def thumb(self, i, img):
        if i < len(self.tiles):
            self.tiles[i].show_image(img)

    def relayout(self):
        """Fit as many tiles across as the window is wide. Only redone when the number changes."""
        wide = self.area.viewport().width() or self.width()
        cols = max(1, (wide - 8) // (TILE_W + 12 + GAP))
        if cols == self.columns:
            return
        self.columns = cols
        for t in self.tiles:
            self.grid.removeWidget(t)
        for i, t in enumerate(self.tiles):
            self.grid.addWidget(t, i // cols, i % cols)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.relayout()

    # ---- choosing ------------------------------------------------------------------------

    def pick(self, path, add):
        if add:
            self.chosen = [p for p in self.chosen if p != path] \
                if path in self.chosen else self.chosen + [path]
        else:
            self.chosen = [] if self.chosen == [path] else [path]
        for t in self.tiles:
            t.select(t.path in self.chosen)
        self.settled()

    def settled(self):
        n = len(self.chosen)
        self.what.setText(f"{n} picture{'' if n == 1 else 's'} chosen" if n
                          else "Click a picture to choose it, double-click to see it big.")
        for b in (self.move_b, self.drop_b):
            b.setEnabled(bool(n))
        self.dolphin.setEnabled(self.folder is not None)

    # ---- the three things worth doing ----------------------------------------------------

    def add(self):
        start = self.last_add or (Path.home() / "Pictures")
        names, _ = QFileDialog.getOpenFileNames(
            self, f"Pictures for {self.folder.name}",
            str(start if start.is_dir() else Path.home()),
            "Pictures (*.jpg *.jpeg *.png *.webp);;All files (*)",
            options=QFileDialog.Option.DontUseNativeDialog)   # keep it in the app's own skin
        got = [Path(n) for n in names]
        if got:
            self.last_add = got[0].parent       # next time, open where he was last looking
        self.bring_in(got)

    def bring_in(self, paths):
        good = [p for p in paths if p.is_file() and p.suffix.lower() in folders.EXTS]
        if not good:
            return
        bad = []
        for p in good:
            try:
                shutil.copy2(p, unique(self.folder, p.name))
            except OSError as e:
                bad.append(f"{p.name}: {e.strerror or e}")
        self.refresh()
        self.changed.emit()
        if bad:
            QMessageBox.warning(self, "Some pictures did not copy", "\n".join(bad))

    def move(self):
        box = Where(self.root, self.folder, self)
        if box.exec() and (dest := box.chosen()):
            self.move_to(dest)

    def move_to(self, dest):
        bad = []
        for p in self.chosen:
            try:
                shutil.move(str(p), str(unique(dest, p.name)))
            except OSError as e:
                bad.append(f"{p.name}: {e.strerror or e}")
        self.refresh()
        self.changed.emit()
        if bad:
            QMessageBox.warning(self, "Some pictures did not move", "\n".join(bad))

    def remove(self):
        n = len(self.chosen)
        ask = QMessageBox(self)
        ask.setWindowTitle("Remove pictures")
        ask.setText(f"Move {n} picture{'' if n == 1 else 's'} out of {self.folder.name}?")
        ask.setInformativeText("They go to the wastebasket, so you can put them back.")
        ask.setStandardButtons(QMessageBox.StandardButton.Cancel
                               | QMessageBox.StandardButton.Yes)
        ask.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if ask.exec() != QMessageBox.StandardButton.Yes:
            return
        self.remove_now()

    def remove_now(self):
        # gio is what Dolphin itself trashes through, so these land in the same wastebasket
        # and the desktop's "put back" works. If it isn't there, nothing is deleted: a file
        # quietly destroyed is worse than a button that says it couldn't.
        try:
            r = subprocess.run(["gio", "trash", *[str(p) for p in self.chosen]],
                               capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError) as e:
            r = None
            why = str(e)
        if r is None or r.returncode:
            QMessageBox.warning(self, "Nothing was removed",
                                "These could not be put in the wastebasket, so they have been "
                                "left alone:\n\n"
                                + ((r.stderr.strip() if r else why) or "gio trash failed")
                                + "\n\nOpen in file manager and delete them there.")
        self.refresh()
        self.changed.emit()

    # ---- dropping pictures on the window -------------------------------------------------

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            e.acceptProposedAction()
            self.bring_in(paths)
