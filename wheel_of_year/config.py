"""Settings: defaults, reading config.toml, and checking values.

A bad setting never stops the wallpaper: the default is used instead and a plain-English note
goes in the log, e.g.  clock: expected one of 12h, 24h, got "yes" - using "12h".
"""
import re
import tomllib

DEFAULTS = {
    "panel": {
        "month_names": "norse",        # norse | modern | both  (outer ring + panel)
        "accent": "gold",              # a name, "#rrggbb", "season" (follows the Sabbat) or "rotate"
        "corner": "auto",              # auto | top-left | top-right | bottom-left | bottom-right
        # Which of the six places "auto" is allowed to choose from. Desktop icons are not in
        # the photo, so the scorer cannot see them: an empty corner looks like the quietest
        # place on the screen precisely because the icons sitting on it are invisible to it.
        # Only the top two left-hand places are left out. It is tempting to drop the whole
        # left side, since that is where desktops stack icons - but the panel needs the side
        # OPPOSITE the wheel, and which side that is changes with every photo. Leave auto only
        # the right-hand places and a right-hand wheel has nowhere to be: the panel takes
        # bottom-centre, and the loop below `too_close` then walks the wheel 4px at a time
        # clear across the screen to get away from it. Watched it happen, 20 December 2026.
        "auto_corners": ["bottom-right", "bottom-left", "bottom-centre", "top-right"],
        "date_format": "day-first",    # day-first | month-first
        "clock": "12h",                # 12h | 24h
        "day_names": "modern",         # modern | norse  (Thursday / þórsdagr)
        "show_zodiac": True,
        "show_illumination": True,
        "show_countdown": False,       # "Mabon in 3 days"
        "countdown_style": "days",     # days | date | both
        "show_moon_times": False,      # "Moonrise 3:42 PM · Moonset 1:18 AM"
        "show_sun_times": False,
    },
    "sabbat_names": {},                # e.g. Lughnasadh = "Lammas"
    "festival_days": {},               # how long each Sabbat is kept, e.g. Samhain = 3
    "accents": {},                     # per-Sabbat colours when accent = "season"
    "dates": {},                       # e.g. "10-31" = "Ancestor night"
    "location": {"latitude": "", "longitude": ""},
    "look": {
        "festival_only": False,        # light a Sabbat only on the days it is actually kept
        "hemisphere": "auto",          # auto | north | south
        "wheel_side": "auto",          # auto | left | right
        # "classic" keeps the wheel over the photo, where it has always sat. "apart"
        # moves it out towards one edge and slides the picture the other way, so a
        # photo whose subject is in the middle is not buried under the wheel.
        "layout": "classic",           # classic | apart
        "wheel_height": 0.78,
        "norse_ring": "#6a2c2c", "almanac_ring": "#34466a",
        "zodiac_ring": "", "sabbat_ring": "",   # blank = as drawn
        "highlight_strength": 0.4,
        "dim": 0.55, "text_dim": 0.55, "wedge_dim": 0.6,
        "moon_dim": 0.4, "moon_lift": 1.35, "moon_scale": 1.3,
        # "icons" draws today's moon from one of the four stock photos, which is what the
        # ring has always done. "real" instead lights the month's full-moon picture from
        # the moon's actual position, so the shadow creeps across it a little each day.
        "moon_light": "icons", "moon_shadow": 0.1,
        "photo_brightness": 0.9, "wheel_side_shade": 0.8,
    },
    "screen": {"width": "auto", "height": "auto"},
    "output": {"keep": 3},
}

CHOICES = {
    ("panel", "month_names"): ["norse", "modern", "both"],
    ("panel", "corner"): ["auto", "top-left", "top-right", "top-centre",
                          "bottom-left", "bottom-right", "bottom-centre"],
    ("panel", "date_format"): ["day-first", "month-first"],
    ("panel", "clock"): ["12h", "24h"],
    ("panel", "day_names"): ["modern", "norse"],
    ("panel", "countdown_style"): ["days", "date", "both"],
    ("look", "hemisphere"): ["auto", "north", "south"],
    ("look", "wheel_side"): ["auto", "left", "right"],
    ("look", "layout"): ["classic", "apart"],
    ("look", "moon_light"): ["icons", "real"],
}
RANGES = {  # numbers that must stay sensible
    ("look", "wheel_height"): (0.3, 1.0), ("look", "dim"): (0, 2), ("look", "text_dim"): (0, 1),
    ("look", "wedge_dim"): (0, 2), ("look", "moon_dim"): (0, 2), ("look", "moon_lift"): (0.2, 4),
    ("look", "moon_scale"): (0.5, 3), ("look", "moon_shadow"): (0, 1),
    ("look", "photo_brightness"): (0.1, 2),
    ("look", "wheel_side_shade"): (0, 1), ("look", "highlight_strength"): (0, 1),
    ("location", "latitude"): (-90, 90), ("location", "longitude"): (-180, 180),
    ("output", "keep"): (1, 100),
}
COLOURS = [("look", k) for k in ("norse_ring", "almanac_ring", "zodiac_ring", "sabbat_ring")]


def _accent_ok(value):
    from .compose import ACCENTS
    v = str(value).strip().lower()
    return v in ACCENTS or v in ("season", "rotate") or re.fullmatch(r"#[0-9a-f]{6}", v) is not None


def _check(section, key, value, default, notes):
    def bad(why):
        notes.append(f'{key}: {why}, got {value!r} - using {default!r}')
        return default
    if (section, key) == ("panel", "accent"):
        return str(value).strip().lower() if _accent_ok(value) else bad(
            'expected a colour name (oxblood, gold, iron, bone, forest, night), "season", '
            '"rotate" or "#rrggbb"')
    if (section, key) == ("panel", "corner") and isinstance(value, str):
        value = value.lower().replace("center", "centre")   # either spelling is welcome
    if (section, key) == ("panel", "auto_corners"):
        places = [p for p in CHOICES[("panel", "corner")] if p != "auto"]
        if isinstance(value, str):          # one place written on its own, not in a list
            value = [value]
        if not isinstance(value, list):
            return bad("expected a list of places like [\"bottom-right\", \"top-right\"]")
        kept, dropped = [], []
        for item in value:
            name = str(item).strip().lower().replace("center", "centre")
            if name in places and name not in kept:
                kept.append(name)
            elif name not in places:
                dropped.append(str(item))
        if dropped:
            notes.append(f"auto_corners: not a place the panel can sit, ignored: "
                         + ", ".join(repr(d) for d in dropped))
        if not kept:
            return bad("no usable places left")
        return [p for p in places if p in kept]     # canonical order, so ties never wander
    if (section, key) in CHOICES:
        if not isinstance(value, str) or value.lower() not in CHOICES[(section, key)]:
            return bad("expected one of " + ", ".join(CHOICES[(section, key)]))
        return value.lower()
    if (section, key) in COLOURS:
        if value in ("", None):
            return ""
        if not (isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value)):
            return bad('expected a colour like "#6a2c2c"')
        return value.lower()
    if isinstance(default, bool):
        return value if isinstance(value, bool) else bad("expected true or false")
    if (section, key) in RANGES:
        lo, hi = RANGES[(section, key)]
        if value in ("", None) and default == "":
            return ""
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return bad("expected a number")
        if not lo <= value <= hi:
            return bad(f"expected a number between {lo} and {hi}")
        return value
    if key in ("width", "height"):
        if value == "auto" or (isinstance(value, int) and 320 <= value <= 20000):
            return value
        return bad('expected "auto" or a screen size like 1920')
    return value


def load(path):
    """(settings, notes) - notes are plain-English problems worth showing the user."""
    cfg = {k: dict(v) for k, v in DEFAULTS.items()}
    notes = []
    if not path.exists():
        return cfg, notes
    try:
        # utf-8-sig: Notepad on Windows may save the file with a byte-order mark
        raw = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, OSError) as e:
        return cfg, [f"couldn't read config.toml ({e}) - using all the default settings"]
    for section, values in raw.items():
        if section not in cfg:
            notes.append(f"[{section}]: not a known section - ignored")
            continue
        if section == "festival_days":
            from .calendar import FESTIVAL_DAYS
            for key, value in values.items():
                name = str(key).strip().capitalize()
                if name not in FESTIVAL_DAYS:
                    notes.append(f"[festival_days] {key}: not a Sabbat name - ignored")
                elif isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 120:
                    notes.append(f"[festival_days] {key}: expected a whole number of days between "
                                 f"1 and 120, got {value!r} - ignored")
                else:
                    cfg[section][name] = value
            continue
        if section in ("dates", "sabbat_names", "accents"):  # free-form tables
            cfg[section].update({str(k): str(v) for k, v in values.items()})
            continue
        for key, value in values.items():
            if key not in cfg[section]:
                notes.append(f"{key}: not a known setting - ignored")
                continue
            cfg[section][key] = _check(section, key, value, DEFAULTS[section][key], notes)
    return cfg, notes


def observances(cfg, day):
    """Personal dates falling on `day`: ["Grandma Ruth's birthday", ...].

    Keys are "MM-DD" (every year) or "YYYY-MM-DD" (once).
    """
    out = []
    for key, text in cfg["dates"].items():
        k = key.strip()
        if re.fullmatch(r"\d{2}-\d{2}", k) and k == day.strftime("%m-%d"):
            out.append(text)
        elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", k) and k == day.isoformat():
            out.append(text)
    return out
