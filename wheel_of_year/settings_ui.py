"""The Settings window — config.toml with dropdowns instead of quotation marks.

Every control here stands for one line in config.toml, and the help text under it is that
line's own comment, read out of config.default.toml at the moment the window opens. The
comments are not copied into this file: if someone improves the wording in the config file,
this window says the new words without anybody remembering to change it twice.

Saving goes through configedit, which changes only the lines it has to and leaves the rest of
the file exactly as it was. Hand-editing the file still works, and the two never disagree.

Needs PyQt6. Linux: sudo apt install python3-pyqt6
"""
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox, QDoubleSpinBox,
                             QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QMessageBox,
                             QPushButton, QScrollArea, QSlider, QSpinBox, QTabWidget,
                             QVBoxLayout, QWidget)

from . import configedit, theme

# Each field: (key, kind, options). The order here is the order on screen.
#   choice  — a dropdown; options are (value in the file, what the human reads)
#   toggle  — a tick box
#   number  — (lowest, highest, step, decimal places)
#   colour  — a colour button; blank means "leave it as painted"
#   accent  — the panel's accent: a named colour, a season rule, or one of your own
#   auto    — "work it out" or a number (screen width and height)
#   places  — six tick boxes laid out like the screen, for the places "auto" may use
PANEL = [
    ("month_names", "choice", [("norse", "Norse — Mörsugur"), ("modern", "English — December"),
                               ("both", "Both — Mörsugur-December")]),
    ("day_names", "choice", [("modern", "English — Tuesday"), ("norse", "Norse — týsdagr")]),
    ("date_format", "choice", [("day-first", "Day first — 8 December 2026"),
                               ("month-first", "Month first — December 8, 2026")]),
    ("clock", "choice", [("12h", "12 hour — 3:42 PM"), ("24h", "24 hour — 15:42")]),
    ("corner", "choice", [("auto", "Automatic — the quietest spot on the photo"),
                          ("top-left", "Top left"), ("top-centre", "Top centre"),
                          ("top-right", "Top right"), ("bottom-left", "Bottom left"),
                          ("bottom-centre", "Bottom centre"), ("bottom-right", "Bottom right")]),
    ("auto_corners", "places", None),
    ("accent", "accent", None),
    ("show_zodiac", "toggle", None),
    ("show_illumination", "toggle", None),
    ("show_countdown", "toggle", None),
    ("countdown_style", "choice", [("days", "Days — Yule in 3 days"),
                                   ("date", "Date — Yule · 21 December"),
                                   ("both", "Both — Yule in 3 days · 21 December")]),
    ("show_moon_times", "toggle", None),
    ("show_sun_times", "toggle", None),
]

WHEEL = [
    ("hemisphere", "choice", [("auto", "Automatic — from your latitude"),
                              ("north", "Northern"), ("south", "Southern")]),
    ("wheel_side", "choice", [("auto", "Automatic — the emptier side of the photo"),
                              ("left", "Left"), ("right", "Right")]),
    ("layout", "choice", [("classic", "Classic — the wheel sits over the photo"),
                          ("apart", "Apart — wheel to one edge, photo to the other")]),
    ("wheel_height", "number", (0.3, 1.0, 0.01, 2)),   # 0.3 is config.py's floor: see RANGES
    ("festival_only", "toggle", None),
    ("highlight_strength", "number", (0.0, 1.0, 0.05, 2)),
    ("dim", "number", (0.0, 1.0, 0.05, 2)),
    ("text_dim", "number", (0.0, 1.0, 0.05, 2)),
    ("wedge_dim", "number", (0.0, 1.0, 0.05, 2)),
    ("norse_ring", "colour", None),
    ("almanac_ring", "colour", None),
    ("zodiac_ring", "colour", None),
    ("sabbat_ring", "colour", None),
]

MOON = [
    ("moon_light", "choice", [("icons", "Stock pictures — four, changing about weekly"),
                              ("real", "Real — lit from where the moon actually is")]),
    ("moon_shadow", "number", (0.0, 1.0, 0.05, 2)),
    ("moon_scale", "number", (1.0, 3.0, 0.05, 2)),
    ("moon_lift", "number", (0.5, 3.0, 0.05, 2)),
    ("moon_dim", "number", (0.0, 1.0, 0.05, 2)),
]

PHOTO = [
    ("photo_brightness", "number", (0.1, 2.0, 0.05, 2)),
    ("wheel_side_shade", "number", (0.0, 1.0, 0.05, 2)),
]

TABS = [("Panel", "panel", PANEL), ("The wheel", "look", WHEEL),
        ("The moon", "look", MOON), ("The photo", "look", PHOTO)]

NAMED = ["gold", "oxblood", "iron", "bone", "forest", "night"]

# What a key is called on screen when its own name is not plain English.
LABELS = {
    "month_names": "Month names", "day_names": "Day names", "date_format": "Date",
    "clock": "Clock", "corner": "Where the panel sits", "accent": "Accent colour",
    "auto_corners": "Places automatic may use",
    "show_zodiac": "Show the zodiac sign", "show_illumination": "Show how lit the moon is",
    "show_countdown": "Show the countdown to the next Sabbat", "countdown_style": "Countdown",
    "show_moon_times": "Show moonrise and moonset", "show_sun_times": "Show sunrise and sunset",
    "hemisphere": "Hemisphere", "wheel_side": "Wheel side", "wheel_height": "Wheel size",
    "layout": "How the wheel and the photo share the screen",
    "festival_only": "Light a Sabbat only on the days it is kept",
    "highlight_strength": "Highlight on today", "dim": "Brightness of the rest",
    "text_dim": "Brightness of the other labels", "wedge_dim": "Solstice and equinox wedges",
    "norse_ring": "Norse month ring", "almanac_ring": "Moon name ring",
    "zodiac_ring": "Zodiac ring", "sabbat_ring": "Sabbat ring",
    "moon_light": "How today's moon is drawn", "moon_shadow": "Brightness of the unlit part",
    "moon_scale": "Size of today's moon", "moon_lift": "Brightness of today's moon",
    "moon_dim": "Brightness of the other moons", "photo_brightness": "Photo brightness",
    "wheel_side_shade": "Shading behind the wheel",
}


def unquote(v):
    return v[1:-1] if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'" else v


class PlacesBox(QWidget):
    """The places "auto" is allowed to choose from, laid out the way the screen is.

    Six tick boxes in two rows of three, so the control is a little map of the screen rather
    than a list to read. The reason this exists at all: desktop icons are not in the photograph.
    The scorer sees an empty top-left corner and calls it the quietest place on the screen,
    which is exactly where every desktop stacks its icons — the panel landed under a row
    of them on both machines on 20 December 2026. Nothing in a photo can reveal that, so the
    person tells us instead.

    Untick everything and the wallpaper falls back to all six rather than drawing nothing. The
    hint below the boxes says so, so that is a stated behaviour and not a surprise.
    """

    changed = pyqtSignal()
    PLACES = [("top-left", "Top left"), ("top-centre", "Top centre"), ("top-right", "Top right"),
              ("bottom-left", "Bottom left"), ("bottom-centre", "Bottom centre"),
              ("bottom-right", "Bottom right")]

    def __init__(self, raw=""):
        super().__init__()
        on = configedit.toml_list(raw)
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(2)
        self.boxes = {}
        for i, (value, text) in enumerate(self.PLACES):
            b = QCheckBox(text)
            b.setChecked(value in on)
            b.toggled.connect(self.changed)
            self.boxes[value] = b
            grid.addWidget(b, i // 3, i % 3)

    def value(self):
        """In the order the screen reads, not the order they were ticked."""
        return [v for v, b in self.boxes.items() if b.isChecked()]


class ColourButton(QPushButton):
    """A colour, or blank for "leave it as it is painted"."""

    changed = pyqtSignal()

    def __init__(self, value=""):
        super().__init__()
        self.setFixedWidth(170)
        self.clicked.connect(self.choose)
        self.set_value(value)

    def set_value(self, value):
        was = getattr(self, "_value", None)
        self._value = (value or "").strip()
        if self._value:
            self.setText(f"  {self._value}")
            c = QColor(self._value)
            ink = "#000" if c.isValid() and c.lightness() > 127 else "#fff"
            self.setStyleSheet(f"background:{self._value}; color:{ink}; text-align:left;"
                               "padding:4px; border:1px solid palette(mid); border-radius:3px;")
        else:
            self.setText("  As painted")
            self.setStyleSheet("text-align:left; padding:4px;")
        if was is not None and was != self._value:
            self.changed.emit()

    def value(self):
        return self._value

    def choose(self):
        start = QColor(self._value) if self._value else QColor("#6a2c2c")
        dlg = QColorDialog(start, self)
        dlg.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog, False)
        if dlg.exec():
            self.set_value(dlg.currentColor().name())
        elif self._value:
            # offer the way back to "as painted", which no colour picker can express
            if QMessageBox.question(self, "Leave it as painted?",
                                    "Clear this colour and leave the ring the colour it is "
                                    "painted on the wheel?") == QMessageBox.StandardButton.Yes:
                self.set_value("")


class AccentBox(QWidget):
    """The panel accent: a named colour, "season", "rotate", or one of your own."""

    changed = pyqtSignal()

    CHOICES = [("season", "A colour for each Sabbat"), ("rotate", "A different one each day"),
               ("gold", "Gold"), ("oxblood", "Oxblood"), ("iron", "Iron"), ("bone", "Bone"),
               ("forest", "Forest"), ("night", "Night")]

    def __init__(self, value):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        self.box, self.colour = QComboBox(), ColourButton("")
        for v, label in self.CHOICES:
            self.box.addItem(label, v)
        self.box.addItem("A colour of your own…", "custom")
        row.addWidget(self.box, 1)
        row.addWidget(self.colour)
        value = (value or "").strip()
        if value.startswith("#"):
            self.box.setCurrentIndex(self.box.count() - 1)
            self.colour.set_value(value)
        else:
            self.box.setCurrentIndex(max(0, self.box.findData(value or "gold")))
        self.box.currentIndexChanged.connect(self._sync)
        self.box.currentIndexChanged.connect(self.changed)
        self.colour.changed.connect(self.changed)
        self._sync()

    def _sync(self):
        custom = self.box.currentData() == "custom"
        self.colour.setVisible(custom)
        if custom and not self.colour.value():
            self.colour.set_value("#6a2c2c")

    def value(self):
        return self.colour.value() if self.box.currentData() == "custom" else self.box.currentData()


class NumberBox(QWidget):
    """A slider and the number it is on, each following the other.

    The slider is for finding the value you like by eye, which is how most of these are chosen;
    the number is for typing in the one you already know, and for telling someone else what you
    picked. Neither is enough on its own.
    """

    changed = pyqtSignal()

    def __init__(self, value, lo, hi, step, places):
        super().__init__()
        self.lo, self.step = lo, step
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        self.spin = QDoubleSpinBox()
        self.spin.setRange(lo, hi)
        self.spin.setSingleStep(step)
        self.spin.setDecimals(places)
        self.spin.setFixedWidth(90)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, max(1, round((hi - lo) / step)))
        self.slider.setMinimumWidth(180)
        try:
            self.spin.setValue(float(value))
        except (TypeError, ValueError):
            self.spin.setValue(lo)
        self._from_spin()
        self.slider.valueChanged.connect(self._from_slider)
        self.spin.valueChanged.connect(self._from_spin)
        self.spin.valueChanged.connect(self.changed)
        row.addWidget(self.slider, 1)
        row.addWidget(self.spin)

    def _from_slider(self, n):
        # Do NOT block the spin box here. Its valueChanged is the one signal that tells the
        # window something moved, and blocking it meant dragging the slider left Save and
        # Apply dead: the value changed on screen and nothing downstream ever heard. There is
        # no loop to be afraid of — this sets the spin, the spin sets the slider back to the
        # same number with the slider's own signals blocked below, and that is the end of it.
        self.spin.setValue(self.lo + n * self.step)

    def _from_spin(self):
        self.slider.blockSignals(True)
        self.slider.setValue(round((self.spin.value() - self.lo) / self.step))
        self.slider.blockSignals(False)

    def value(self):
        return self.spin.value()


class AutoBox(QWidget):
    """"Detect it" or a number — screen width and height."""

    changed = pyqtSignal()

    def __init__(self, value):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        self.box, self.spin = QComboBox(), QSpinBox()
        self.box.addItem("Detect automatically", "auto")
        self.box.addItem("Set it myself", "fixed")
        self.spin.setRange(640, 16384)
        self.spin.setSingleStep(10)
        value = (value or "auto").strip()
        if value.isdigit():
            self.box.setCurrentIndex(1)
            self.spin.setValue(int(value))
        else:
            self.spin.setValue(1920)
        row.addWidget(self.box, 1)
        row.addWidget(self.spin)
        self.box.currentIndexChanged.connect(self._sync)
        self.box.currentIndexChanged.connect(self.changed)
        self.spin.valueChanged.connect(self.changed)
        self._sync()

    def _sync(self):
        self.spin.setVisible(self.box.currentData() == "fixed")

    def value(self):
        return "auto" if self.box.currentData() == "auto" else self.spin.value()


class Settings(QWidget):
    """The settings controls. Stands alone as its own window, and sits inside the app as a page.

    `on_applied` is called after a successful redraw, so whatever is showing a preview can
    refresh itself without this class needing to know that a preview exists.
    """

    def __init__(self, home, on_applied=None):
        super().__init__()
        self.on_applied = on_applied
        self.home = Path(home)
        self.config = self.home / "config.toml"
        self.default = self.home / "config.default.toml"
        self.values = configedit.read(self.config)
        self.defaults = configedit.read(self.default) if self.default.exists() else {}
        self.help = configedit.help_text(self.default) if self.default.exists() else {}
        self.fields = {}

        self.setWindowTitle("Settings — Wheel of the Year")
        theme.fit_to_screen(self, 760, 820)
        page = QVBoxLayout(self)
        tabs = QTabWidget()
        for title, section, spec in TABS:
            tabs.addTab(self._tab(section, spec), title)
        tabs.addTab(self._screen_tab(), "Screen")
        self._follow_corner()
        page.addWidget(tabs)

        note = QLabel("Sabbat names, your own dates, Sabbat colours and how many days each "
                      "Sabbat is kept are lists rather than settings — open the file for those.")
        note.setWordWrap(True)
        note.setObjectName("hint")
        page.addWidget(note)

        row = QHBoxLayout()
        open_file = QPushButton("Open config.toml")
        open_file.clicked.connect(self.open_file)
        row.addWidget(open_file)
        row.addStretch(1)
        self.act = []
        for text, redraw in (("Save", False), ("Apply", True)):
            b = QPushButton(text)
            if redraw:
                b.setObjectName("primary")   # the one that actually does something visible
            b.setDefault(redraw)
            b.clicked.connect(lambda _, r=redraw: self.save(r))
            row.addWidget(b)
            self.act.append(b)
        page.addLayout(row)

        # Nothing has been touched yet, so there is nothing to save. Remember what the controls
        # said at the moment they were filled in, and light the buttons only once they differ.
        self.baseline = self.collected()
        self.watch()
        self.settled()

    # ---- building the controls ----------------------------------------------------------

    def _current(self, section, key):
        """What the file says, or what config.default.toml says when the file leaves it out —
        which is exactly what the wallpaper itself would use."""
        raw = self.values.get((section, key), self.defaults.get((section, key), ""))
        return unquote(raw)

    def _follow_corner(self):
        """The tick boxes only mean anything while the panel is set to automatic.

        Greyed out rather than hidden: someone who has pinned the panel to one corner can still
        see what automatic would be allowed to do if they turned it back on, which is the whole
        reason they might turn it back on.
        """
        corner = self.fields.get(("panel", "corner"), (None, None))[1]
        places = self.fields.get(("panel", "auto_corners"), (None, None))[1]
        if corner is None or places is None:
            return

        def follow():
            places.setEnabled(corner.currentData() == "auto")

        corner.currentIndexChanged.connect(follow)
        follow()

    def _tab(self, section, spec):
        inner = QWidget()
        form = QFormLayout(inner)
        form.setVerticalSpacing(2)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        for key, kind, opts in spec:
            widget = self._widget(section, key, kind, opts)
            self.fields[(section, key)] = (kind, widget)
            label = LABELS.get(key, key.replace("_", " ").capitalize())
            if kind == "toggle":
                widget.setText(label)
                form.addRow(widget)
            else:
                form.addRow(label, widget)
            if text := self.help.get((section, key)):
                hint = QLabel(text)
                hint.setWordWrap(True)
                hint.setObjectName("hint")
                f = hint.font()
                f.setPointSizeF(max(7.0, f.pointSizeF() - 1.0))
                hint.setFont(f)
                hint.setContentsMargins(6, 0, 0, 4)
                form.addRow(hint)   # spanning both columns, so it has the width to read well
            line = QFrame()
            line.setFrameShape(QFrame.Shape.HLine)
            line.setStyleSheet("color: palette(alternate-base);")
            form.addRow(line)
        area = QScrollArea()
        area.setWidget(inner)
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        return area

    def _widget(self, section, key, kind, opts):
        now = self._current(section, key)
        if kind == "choice":
            w = QComboBox()
            for value, label in opts:
                w.addItem(label, value)
            if (i := w.findData(now)) >= 0:
                w.setCurrentIndex(i)
            return w
        if kind == "toggle":
            w = QCheckBox()
            w.setChecked(now.strip().lower() == "true")
            return w
        if kind == "number":
            return NumberBox(now, *opts)
        if kind == "places":
            return PlacesBox(self.values.get((section, key),
                                             self.defaults.get((section, key), "")))
        if kind == "colour":
            return ColourButton(now)
        if kind == "accent":
            return AccentBox(now)
        return AutoBox(now)

    def _screen_tab(self):
        inner = QWidget()
        form = QFormLayout(inner)
        for section, key, label in (("screen", "width", "Screen width"),
                                    ("screen", "height", "Screen height")):
            w = AutoBox(self._current(section, key))
            self.fields[(section, key)] = ("auto", w)
            form.addRow(label, w)
        keep = QSpinBox()
        keep.setRange(1, 60)
        try:
            keep.setValue(int(self._current("output", "keep")))
        except ValueError:
            keep.setValue(3)
        self.fields[("output", "keep")] = ("int", keep)
        form.addRow("Pictures to keep", keep)
        hint = QLabel("How many days' finished wallpapers are kept in build/wallpaper.")
        hint.setObjectName("hint")
        form.addRow("", hint)
        return inner

    # ---- is there anything to save? --------------------------------------------------------

    def watch(self):
        """Listen to every control, so the buttons can know whether anything has moved."""
        for _, w in self.fields.values():
            for signal in ("changed", "currentIndexChanged", "toggled", "valueChanged"):
                if (s := getattr(w, signal, None)) is not None:
                    s.connect(self.settled)
                    break

    def dirty(self):
        return self.collected() != self.baseline

    def settled(self):
        """Light Save and Apply only when they would actually do something.

        A lit button that does nothing teaches people to ignore lit buttons. Redrawing without
        a change is still one click away on the Today page and in the tray menu."""
        on = self.dirty()
        for b in self.act:
            b.setEnabled(on)
            b.setToolTip(("Save and redraw the wallpaper now" if b.objectName() == "primary"
                          else "Save, redraw later") if on else "Nothing has changed")

    # ---- saving --------------------------------------------------------------------------

    def collected(self):
        """Only what actually needs writing.

        A setting the file leaves out is taking the default, deliberately — that is how a better
        default reaches someone who installed last year. If this window wrote every control back
        on every Save, the first Save would pin the whole file to today's defaults and no future
        one would ever reach them again. So a setting is written only if the file already has it,
        or if the person has just moved it away from the default.
        """
        out = {}
        for (section, key), (kind, w) in self.fields.items():
            if kind == "choice":
                v = w.currentData()
            elif kind == "toggle":
                v = w.isChecked()
            elif kind == "number":
                v = round(w.value(), 4)
            else:
                v = w.value()
            written = configedit.toml_value(v)
            if (section, key) in self.values or written != self.defaults.get((section, key)):
                out[(section, key)] = written
        return out

    def save(self, redraw):
        try:
            changed = configedit.write(self.config, self.collected(),
                                       self.default if self.default.exists() else None)
        except OSError as e:
            QMessageBox.critical(self, "Could not save", f"{self.config}\n\n{e}")
            return
        self.values = configedit.read(self.config)
        self.baseline = self.collected()
        self.settled()
        if not redraw:
            QMessageBox.information(self, "Saved", "\n".join(changed) if changed else
                                    "Nothing had changed, so the file was left alone.")
            return
        done = subprocess.run([sys.executable, str(self.home / "app" / "wheel-of-the-year.py")],
                              capture_output=True, text=True)
        if done.returncode == 0:
            if self.on_applied:
                self.on_applied()
            QMessageBox.information(self, "Saved and redrawn",
                                    (("\n".join(changed) + "\n\n") if changed else "")
                                    + (done.stdout.strip().splitlines() or ["Done."])[-1])
        else:
            QMessageBox.warning(self, "Saved, but could not redraw",
                                "The settings were saved. Drawing the wallpaper failed:\n\n"
                                + (done.stderr.strip()[-1500:] or "no message"))

    def open_file(self):
        opener = "open" if sys.platform == "darwin" else "xdg-open"
        if sys.platform.startswith("win"):
            subprocess.Popen(["cmd", "/c", "start", "", str(self.config)], shell=False)
        else:
            subprocess.Popen([opener, str(self.config)])


def main(home):
    app = QApplication(sys.argv)
    app.setApplicationName("Wheel of the Year")
    icon = Path(home) / "app" / "assets" / "icons" / "settings.png"
    if icon.exists():
        from PyQt6.QtGui import QIcon
        app.setWindowIcon(QIcon(str(icon)))
    QFont()  # touch, so a missing font backend fails here rather than mid-layout
    w = Settings(home)
    w.show()
    return app.exec()
