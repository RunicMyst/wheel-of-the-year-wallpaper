"""Iron and Ember — the same colours Seiðr 3D uses, so the two apps look like a pair.

Copied from `seidr/config/themes/iron-and-ember.toml` (blackened iron, hue 214°, with an ember
accent) rather than read from it: the two projects ship separately and neither should stop
working because the other moved a file. If that theme changes there, change it here too.

The discipline that file keeps is worth keeping: **the code names roles, never colours.** Ask
for `panel` or `text-dim`, never for `#0d1115`. A theme swap then touches this file alone.
"""

IRON_AND_EMBER = {
    "window": "#090b0e",         # behind everything
    "bar": "#0a0d10",            # the title strip
    "panel": "#0d1115",          # the sidebar and side panels
    "ribbon": "#11161b",         # buttons, the field strip
    "border": "#161c23",         # lines between panels
    "border-strong": "#1c232b",  # frames of fields
    "text": "#e6e8ea",           # names and values
    "text-quiet": "#c6cacf",     # list items
    "text-soft": "#9ba2aa",      # status text
    "text-dim": "#8d949e",       # hints, help text
    "accent": "#e86f3a",         # ember: the page you are on, the button that acts
    "accent-hover": "#f59366",
    "accent-text": "#160903",    # text on an ember background
    "selection": "#33211a",      # the selected row
    "active": "#2a1e18",         # behind the thing in use
    "rune": "#4a3024",           # the faint rune band
    "failed": "#e0533a",         # something that could not be done
    "needs-repair": "#e8a23a",   # something waiting for you
}


def c(role, theme=None):
    """A colour by the name of its role. Raises on a role that doesn't exist, rather than
    quietly painting something black, which is hard to see on a black window."""
    table = theme or IRON_AND_EMBER
    if role not in table:
        raise KeyError(f"no such theme role: {role!r}")
    return table[role]


def stylesheet(theme=None):
    """The whole window's look, built from the roles above."""
    t = theme or IRON_AND_EMBER
    return f"""
    QWidget {{ background: {t['window']}; color: {t['text']};
               font-size: 10.5pt; }}
    QMainWindow, QDialog {{ background: {t['window']}; }}

    #sidebar {{ background: {t['panel']}; border-right: 1px solid {t['border']}; }}
    #sidebar QPushButton {{
        background: transparent; color: {t['text-quiet']}; border: none;
        border-left: 3px solid transparent; padding: 11px 16px; text-align: left;
        font-size: 11pt; }}
    #sidebar QPushButton:hover {{ background: {t['ribbon']}; color: {t['text']}; }}
    #sidebar QPushButton:checked {{
        background: {t['active']}; color: {t['accent']};
        border-left: 3px solid {t['accent']}; font-weight: 600; }}
    #wordmark {{ color: {t['text']}; font-size: 13pt; font-weight: 600;
                 padding: 18px 16px 2px 16px; background: transparent; }}
    #wordmark-sub {{ color: {t['rune']}; font-size: 9pt; padding: 0 16px 16px 16px;
                     background: transparent; letter-spacing: 2px; }}

    #titlebar {{ background: {t['bar']}; border-bottom: 1px solid {t['border']}; }}
    #pagetitle {{ font-size: 15pt; font-weight: 600; color: {t['text']};
                  background: transparent; padding: 14px 20px 4px 20px; }}
    #pagenote {{ color: {t['text-soft']}; background: transparent;
                 padding: 0 20px 14px 20px; }}

    QLabel {{ background: transparent; }}
    #hint {{ color: {t['text-dim']}; font-size: 9pt; }}
    #warn {{ color: {t['needs-repair']}; }}
    #bad  {{ color: {t['failed']}; }}
    #card {{ background: {t['panel']}; border: 1px solid {t['border']};
             border-radius: 6px; }}
    #ontoday {{ color: {t['accent']}; font-size: 8.5pt; background: transparent; }}
    #tile QLabel {{ background: transparent; }}
    #card QLabel {{ background: transparent; }}

    QPushButton {{
        background: {t['ribbon']}; color: {t['text']};
        border: 1px solid {t['border-strong']}; border-radius: 4px; padding: 7px 16px; }}
    QPushButton:hover {{ background: {t['active']}; border-color: {t['rune']}; }}
    QPushButton:pressed {{ background: {t['selection']}; }}
    QPushButton:disabled {{ color: {t['text-dim']}; border-color: {t['border']}; }}
    QPushButton#primary {{
        background: {t['accent']}; color: {t['accent-text']};
        border: 1px solid {t['accent']}; font-weight: 600; }}
    QPushButton#primary:hover {{ background: {t['accent-hover']};
                                 border-color: {t['accent-hover']}; }}
    QPushButton#primary:disabled {{ background: {t['rune']}; border-color: {t['rune']};
                                    color: {t['text-dim']}; }}

    QComboBox, QDoubleSpinBox, QSpinBox, QLineEdit {{
        background: {t['ribbon']}; color: {t['text']};
        border: 1px solid {t['border-strong']}; border-radius: 4px;
        padding: 5px 8px; selection-background-color: {t['selection']}; }}
    QComboBox:hover, QDoubleSpinBox:hover, QSpinBox:hover {{ border-color: {t['rune']}; }}
    QComboBox QAbstractItemView {{
        background: {t['panel']}; color: {t['text']};
        border: 1px solid {t['border-strong']};
        selection-background-color: {t['selection']}; selection-color: {t['accent']};
        outline: none; }}

    QCheckBox {{ spacing: 9px; background: transparent; }}
    QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 3px;
                            border: 1px solid {t['border-strong']}; background: {t['ribbon']}; }}
    QCheckBox::indicator:hover {{ border-color: {t['rune']}; }}
    QCheckBox::indicator:checked {{ background: {t['accent']}; border-color: {t['accent']}; }}

    QSlider::groove:horizontal {{ height: 4px; background: {t['border-strong']};
                                  border-radius: 2px; }}
    QSlider::sub-page:horizontal {{ background: {t['accent']}; border-radius: 2px; }}
    QSlider::handle:horizontal {{ background: {t['text-quiet']}; width: 14px; height: 14px;
                                  margin: -6px 0; border-radius: 7px; }}
    QSlider::handle:horizontal:hover {{ background: {t['accent-hover']}; }}

    QTabWidget::pane {{ border: 1px solid {t['border']}; background: {t['window']};
                        border-radius: 4px; }}
    QTabBar::tab {{ background: transparent; color: {t['text-soft']};
                    padding: 8px 16px; border-bottom: 2px solid transparent; }}
    QTabBar::tab:hover {{ color: {t['text']}; }}
    QTabBar::tab:selected {{ color: {t['accent']}; border-bottom: 2px solid {t['accent']};
                             font-weight: 600; }}

    QScrollArea {{ border: none; background: {t['window']}; }}
    QScrollBar:vertical {{ background: {t['window']}; width: 11px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: {t['border-strong']}; border-radius: 5px;
                                   min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: {t['rune']}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

    QFrame[frameShape="4"] {{ color: {t['border']}; }}
    QMenu {{ background: {t['panel']}; color: {t['text']};
             border: 1px solid {t['border-strong']}; padding: 4px; }}
    QMenu::item {{ padding: 7px 22px; border-radius: 3px; }}
    QMenu::item:selected {{ background: {t['selection']}; color: {t['accent']}; }}
    QToolTip {{ background: {t['panel']}; color: {t['text']};
                border: 1px solid {t['rune']}; padding: 5px; }}
    QMessageBox {{ background: {t['window']}; }}
    """


def fit_to_screen(window, width, height):
    """Open at this size, or at whatever the screen can actually show - whichever is smaller.

    Both windows used to ask for 820 pixels of height outright. That is comfortable on a large
    desktop monitor and far too tall on a laptop: at 150% display scaling a 1920x1080 screen is
    only 720 logical pixels high, so the bottom of the window - the Save and Apply buttons -
    simply fell off the bottom of the screen with no way to reach them. Reported from a Windows
    laptop, where the window opened with its buttons under the taskbar.

    availableGeometry, not geometry: it already excludes the taskbar, the dock or the panel.
    The margin leaves room for the title bar and a border. Every tab scrolls, so a shorter
    window loses nothing but the need to scroll a little more.
    """
    from PyQt6.QtWidgets import QApplication

    screen = window.screen()
    if screen is None:                      # before the window is shown it may have none yet
        app = QApplication.instance()
        screen = app.primaryScreen() if app else None
    if screen is not None:
        space = screen.availableGeometry()
        width = min(width, max(360, space.width() - 60))
        height = min(height, max(320, space.height() - 80))
    window.resize(width, height)
