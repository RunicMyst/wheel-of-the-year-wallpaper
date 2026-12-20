# Wheel of the Year Wallpaper — Linux

**Version @VERSION@**

A desktop wallpaper built around a Norse-themed Wheel of the Year. Every day it redraws itself
to spotlight what is current:

- the **Sabbat** (the most recent one that has begun),
- the **zodiac sign**,
- the **month** — both the Old Norse name and the almanac moon name,
- today's **moon phase** (that moon icon is brighter and larger),
- and, on the day itself, the **solstice or equinox** (its coloured wedge lights up).

A small panel in the corner shows the date, moon phase, how much of the moon is lit, and the
current Sabbat, sign and month.

This sets your **desktop wallpaper** only. The lock screen and login screen are left alone.

![Example](example.jpg)

*The example uses the author's own Samhain altar photo. Your copy starts with empty folders, so
the background is plain black until you add pictures of your own — see "Make it yours" below.*

---

## What you need

- Linux with **KDE Plasma** (fully supported) or **GNOME** (and GNOME-based desktops such as
  Cinnamon or Budgie — should work; the corner panel may need nudging).
- **Python 3.11 or newer** — already installed on nearly every current Linux.
- **Pillow** (Python's picture library):
  - Kubuntu / Ubuntu / Debian / Mint: `sudo apt install python3-pil`
  - Fedora: `sudo dnf install python3-pillow`
  - Arch / Manjaro: `sudo pacman -S python-pillow`

  **You don't have to do this first.** If it's missing, `install.sh` says so and offers to
  install it for you with your own package manager. It shows you the exact command and does
  nothing unless you say yes.

- **PyQt6**, only if you want the app (the wallpaper itself does not need it):
  - Kubuntu / Ubuntu / Debian / Mint: `sudo apt install python3-pyqt6`
  - Fedora: `sudo dnf install python3-pyqt6`
  - Arch / Manjaro: `sudo pacman -S python-pyqt6`

  Same again: the installer offers, and says plainly that the wallpaper works without it.

Nothing else — no other programs to install. The daily wallpaper is drawn by a timer and keeps
working whether the app is installed, open or closed.

**macOS isn't supported yet.** Most of the program would work as it is; what's missing are the
Mac-specific parts (setting the wallpaper, screen size, the daily schedule). If you use a Mac
and would be willing to test it, please open an issue — that's all that's holding it up.

## Install

1. Put this folder wherever you like to keep it (for example in your home folder).
2. Open a terminal **in this folder** (in Dolphin: right-click the folder background →
   *Open Terminal Here*) and run:

   ```bash
   ./install.sh
   ```

That's it. Today's wallpaper appears straight away, and a **"Wheel of the Year" folder** appears
on your desktop holding the **app**, **Settings**, **Program folder** (the install itself —
README, log, `install.sh`) and **Pictures**, which opens onto all four picture folders:
**Backgrounds**, **Wedges**, **Sabbat ring** and **Centre**. The app is in your application menu
too. From then on the wallpaper refreshes every night at 00:01 and shortly after you log in (so
it catches up if the computer was off or asleep).

The program runs from this folder — nothing is copied anywhere else. **If you move or rename
this folder, run `./install.sh` again.**

## The app

Open **Wheel of the Year** from the desktop folder or your application menu. It has three pages
and sits in the system tray while it is open — closing the window leaves it there, and the
wallpaper changes daily either way. Opening it again brings that window back rather than
starting a second copy; **Quit** in the tray menu closes it properly.

**Today** shows the wallpaper that is on your screen, which photo it chose and why, and when the
next automatic redraw is due. **Redraw the wallpaper now** draws today's again and puts it on the
screen straight away — after adding pictures or changing a setting, rather than waiting for
midnight.

**Pictures** lists every folder and how full it is, and works out which days of the year ahead
have no picture at all and would draw plain black. Press **Open** on a folder to see its
photographs as thumbnails, with today's marked; drag photographs onto the window to add them, or
choose some and move them to another month or take them out.

**Settings** is `config.toml` with dropdowns, sliders and colour pickers instead of quotation
marks, and the help under each control is that setting's own comment from the file. **Apply**
saves and redraws there and then. Hand-editing the file still works exactly as before: saving
here changes only the lines it has to, and leaves your comments and spacing alone.

Without PyQt6 there is no app, and everything below still works.

## Make it yours

Everything is controlled by folders — add or delete pictures, nothing else to change:

| Folder | What it does |
|---|---|
| `backgrounds/<Sabbat>/` | The photo behind the wheel. One folder per Sabbat; every photo in it is used, a different one each day. Empty = black background. |
| `backgrounds/Any/` | Photos used whenever a Sabbat's own folder is empty — handy if you just have a few favourites. |
| `wedges/01-January` … `12-December` | A picture for each of the 12 large inner wedges. Empty = plain wedge. |
| `sabbat-ring/` | Symbols for the four unnamed slots in the Sabbat ring (e.g. runes). Empty = plain slot. |
| `center/` | A picture to replace the Vegvísir in the centre. Empty = Vegvísir. |

Each folder has its own short README with details.

Use the app's **Pictures** page, or the **Pictures** shortcut, to open the right folders — there
is a second copy of them in the workshop that the wallpaper does not read. After adding pictures,
press **Redraw the wallpaper now** rather than waiting until tomorrow (or run `./update-now.sh`
from a terminal).

## Settings

Double-click **Settings** in the "Wheel of the Year" folder, or open the app and go to its
Settings page. Change what you like and press **Apply**, which saves and redraws immediately.

Everything there is a line in `config.toml` in this folder, and you can edit that by hand
instead — the **Open config.toml** button opens it in your text editor. After editing by hand,
press **Redraw the wallpaper now** in the app, or run `./update-now.sh`.

Nothing you type can break it: if a setting isn't understood, the default is used and a note
appears in `build/log.txt`.

| Setting | What it does |
|---|---|
| `month_names` | Month names on the wheel's outer ring and in the panel: `"norse"` (Haustmánuður), `"modern"` (September) or `"both"` |
| `accent` | The panel's colour: a name (`"gold"`, `"oxblood"`, `"iron"`, `"bone"`, `"forest"`, `"night"`), your own `"#rrggbb"`, `"season"` (a colour per Sabbat) or `"rotate"` (a different one daily) |
| `[accents]` | Your own colour for each Sabbat when `accent = "season"` |
| `corner` | Where the information panel sits: `"auto"` picks whichever of the places below disturbs the day's photo least and keeps clear of the wheel, or name one yourself — `"top-left"`, `"top-centre"`, `"top-right"`, `"bottom-left"`, `"bottom-centre"`, `"bottom-right"` |
| `auto_corners` | Which of those six `"auto"` is allowed to choose from. **Your desktop icons are not in the photograph**, so nothing in the program can see them — an empty top-left corner scores as the quietest place on the screen while being exactly where most desktops stack their icons. Take out the places your icons live and automatic will leave them alone. **The top two left-hand places are left out to begin with**, because that is where desktops stack icons first — add them back if your corner there is clear, and take out `"bottom-left"` as well if your icons run right down the side. Only used when `corner = "auto"`; an empty list means all six rather than none |
| `date_format`, `clock` | Day-first or month-first dates, 12- or 24-hour times |
| `day_names` | The day of the week in the panel: `"modern"` (Thursday) or `"norse"` (þórsdagr) |
| `show_countdown` | Adds "Mabon in 3 days" |
| `countdown_style` | What that line says: `"days"`, `"date"` (Mabon · 22 September) or `"both"` |
| `festival_only` | `false` (default) keeps a Sabbat lit for its whole season. `true` lights it only on the days it's actually kept — in between, the symbol slot drawn in that gap lights instead, or the ring rests where none is drawn |
| `[festival_days]` | How long each Sabbat is kept when `festival_only = true`. Samhain, Yule and Litha default to 3; the rest to 1. Set `Yule = 12` if you keep the twelve nights |
| `show_moon_times`, `show_sun_times` | Adds moonrise/moonset and sunrise/sunset times |
| `show_zodiac`, `show_illumination` | Hide those lines if you don't want them |
| `[sabbat_names]` | Your own names in the panel, e.g. `Lughnasadh = "Lammas"` |
| `[dates]` | Your own dates, e.g. `"10-31" = "Ancestor night"` — shown on the day with a ◆ |
| `[location]` | Latitude and longitude for rise/set times. Blank = estimated from your time zone |
| `hemisphere` | `"auto"`, `"north"` or `"south"` (see below) |
| `wheel_side` | `"auto"`, `"left"` or `"right"` |
| `layout` | `"classic"` (default) keeps the wheel over the photo. `"apart"` moves the wheel out towards one edge and slides the picture the other way, overlapping a little, so a photo whose subject is in the middle is not buried under the wheel |
| `norse_ring`, `almanac_ring`, `zodiac_ring`, `sabbat_ring`, `highlight_strength` | Ring colours and how strongly today's segments light up |
| `dim`, `text_dim`, `moon_dim` | How strongly the parts that aren't current are dimmed |
| `wheel_height` | How big the wheel is, as a fraction of the screen height — between `0.3` and `1.0` |
| `moon_light` | `"icons"` (default) draws today's moon as one of four stock pictures, which changes about once a week. `"real"` lights the full-moon picture from where the moon actually is, so the shadow creeps across it a little each day, and the panel's moon matches the wheel's. Near full moon and near new moon it barely changes from one day to the next — that is the moon, not a fault |
| `moon_shadow` | How visible the unlit part is with `moon_light = "real"`. `0` hides it, `1` makes it as bright as the lit part |

### South of the equator

Set `hemisphere = "south"` (or leave it on `"auto"`, which works it out from your latitude) and
the Sabbats move to where they belong: Samhain at the start of May, Yule at the June solstice,
and so on. The names on the wheel swap to the opposite side to match, and the solstice and
equinox wedges change season. The zodiac, months and moons are the same everywhere, so they
don't move. The almanac moon names (Harvest Moon, Snow Moon) still follow northern seasons,
since they're painted on the wheel.

### Your location

Only moonrise/moonset and sunrise/sunset need it, plus telling north from south. Leave it blank
and it's estimated from your computer's time zone, which is usually within a few minutes.
Nothing is sent anywhere — it's all worked out on your own computer, with no internet needed.

## Preview another day

```bash
./update-now.sh --date 2026-10-31 --no-set --out samhain.jpg
```

This makes a picture for 31 October 2026 without touching your desktop.

## Updating to a newer version

Unpack the new folder over the old one and run `./install.sh` again. Your photos, your settings
(`config.toml`) and your log are kept — only the program inside `app/` is replaced.
`config.default.toml` always shows the current defaults, in case a new setting appears.

**If the app is sitting in your system tray, quit it from there afterwards and open it again.**
A running program keeps the code it started with, so the update does not reach it — and opening
it from the tray or the desktop icon only brings that same old window back, which looks exactly
like a program that updated fine. The installer notices this and offers to close it for you.

## Remove

```bash
./install.sh --remove
```

This stops the daily refresh. Your current wallpaper stays until you pick a different one in
your desktop settings. Then delete this folder if you like.

## Troubleshooting

- **What happened on each run** is written to `build/log.txt` (newest at the bottom). Errors
  are recorded there too — please include it when reporting a problem.
- **The wallpaper didn't change at midnight:** check `systemctl --user status wheel-of-the-year.timer`.
  Run `./install.sh` again if it isn't listed as active.
- **The corner panel is hidden behind a taskbar:** on KDE this is detected automatically. On
  other desktops, set a smaller `wheel_height` or tell us which desktop you use.
- **The new version looks exactly like the old one:** the app was in your tray while you
  updated, so it is still running the old code. Quit it from its tray menu and open it again.
- **The panel is sitting on top of my desktop icons:** your icons are not in the photograph, so
  automatic cannot see them — a clear corner looks like the best place precisely because it is
  empty. In Settings, under **Places automatic may use**, untick the places your icons live; or
  set `corner` to the one place you want and automatic stops choosing altogether.
- **Blurry background:** the photo is smaller than your screen. Use a bigger photo.

## If something goes wrong

Send `build/log.txt` (it records every run, newest at the bottom) along with what you expected
and what happened instead. The version is at the top of this file and on every line of the log.

## Credits

- Wheel design, Vegvísir and rune ring: the author.
- Moon phase icons: clipped from *Calendario Lunar 2026* on Wikimedia Commons, CC BY-SA 4.0.
- Panel font: DejaVu Serif (free licence, see `app/assets/fonts/LICENSE-DejaVu.txt`).
- Solstice/equinox and moon calculations: Jean Meeus, *Astronomical Algorithms*.
