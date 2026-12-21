# Wheel of the Year Wallpaper

A desktop wallpaper that keeps track of where the year actually is.

Every day it redraws itself and lights up what's current: the **Sabbat**, the **zodiac sign**,
the **month** (Old Norse and the almanac moon name), **tonight's moon phase**, and — on the day
itself — the **solstice or equinox**. A small panel in the corner gives the date, the phase and
how much of the moon is lit.

Free, no account, no internet needed after you download it. Windows 10/11 and Linux.

![Four Sabbats through the year](docs/examples/through-the-year.jpg)

With your own photographs behind it:

![With a background photo](docs/examples/example-plain-wedges.jpg)

---

## Get it

Download the newest zip from the [Releases page](../../releases):

| You use | Download | Then |
|---|---|---|
| **Windows 10/11** | `Wheel of the Year - Windows 10-11 vX.Y.Z.zip` | Unzip, double-click `Install.cmd` |
| **Linux** (KDE Plasma or GNOME) | `Wheel of the Year - Linux vX.Y.Z.zip` | Unzip, run `./install.sh` |
| **macOS** | not yet — [see below](#macos) | |

The Windows download brings its own copy of Python, so there is nothing else to install.
On Linux you need Python 3.11+ and Pillow (`sudo apt install python3-pil` on Kubuntu/Ubuntu).
The app window also wants PyQt6 — `sudo apt install python3-pyqt6` on Kubuntu/Ubuntu,
`sudo dnf install python3-pyqt6` on Fedora, `sudo pacman -S python-pyqt6` on Arch. Without it the
wallpaper still changes every day and Settings opens `config.toml` in a text editor instead; the
installer says so at the end.

## Linux and Windows are not quite the same

Both versions draw the same wallpaper from the same program and read the same `config.toml`.
They differ in one thing, and it is worth knowing before you download: **the app window is
Linux only at the moment.**

| | Linux | Windows 10/11 |
|---|---|---|
| Redraws itself every day | systemd timer, 00:01 and at log-in | Task Scheduler, 00:01 and at log-on |
| App window — Today, Pictures, Settings | yes, once PyQt6 is installed | **not yet** |
| Moon in the system tray | yes | no |
| Changing settings | the Settings page, or `config.toml` in any text editor | `config.toml` in Notepad |
| Redrawing on demand | the Redraw button, or `./update-now.sh` | `Update Wallpaper Now.cmd` |
| Your pictures, folders and settings | identical | identical |

The reason is PyQt6, which is what the window is built from. On Linux it comes from your own
distribution — one command, signed and updated with everything else. On Windows there is no
such package manager to ask, so it would have to be carried inside the download, and it would
more than triple the size of it. Teaching the Windows installer to offer to fetch PyQt6 is on
the list; until then Windows does everything through the settings file and the scheduled task,
and the wallpaper itself is in no way the poorer for it.

The rest of this page describes the Linux app window.

After installing you get a **Wheel of the Year** icon on your desktop and in your menu. It opens
one window with three pages:

- **Today** — the wallpaper that is on the screen now, what it chose and why, when the next
  automatic redraw is due, and a button to redraw it straight away.
- **Pictures** — every folder and how full it is, and a warning about any days in the year ahead
  that have no picture at all. Open a folder to see the pictures in it: drag more in, or choose
  some and move them to another month or take them out again.
- **Settings** — everything in `config.toml`, with dropdowns, sliders and colour pickers instead
  of quotation marks. **Apply** saves it and redraws the wallpaper there and then.

Closing the window leaves the app in the system tray; quitting from the tray closes it properly.
The desktop folder also keeps its plain shortcuts — **Pictures** and **Settings** — for when
you would rather not open the app at all.

On Windows the desktop folder holds **Settings** (which opens `config.toml` in Notepad),
**Update Wallpaper Now**, **Pictures** and **Program folder**. There is no app icon, because
there is no window for it to open yet.

The wallpaper refreshes every night just after midnight whether the app is running, closed, or
has never been opened, and catches up when you next switch the computer on if it was off.

## Make it yours

The wheel is Norse, but the year isn't. Everything you'd want to change is a folder or a line
in a text file — no code, no rebuilding:

| Folder | What goes in it |
|---|---|
| `backgrounds/<Month>/` | The photo behind the wheel. Named `December` or `12-December`. Wins over the Sabbat folder when it has pictures in it; leave it empty and nothing changes. |
| `backgrounds/<Sabbat>/` | The same, one folder per Sabbat, used when this month's folder is empty. Every picture is used, a different one each day. |
| `backgrounds/Any/` | Photos used whenever both of those are empty. All three empty = black. |
| `wedges/01-January` … `12-December` | A picture for each of the 12 large inner wedges |
| `sabbat-ring/<A-B>/` | Symbols for the four unnamed slots in the Sabbat ring — runes, a pentacle, whatever suits your path |
| `center/` | Replaces the Vegvísir in the middle |

And in `config.toml`:

- **Your own names** for the Sabbats — Lammas instead of Lughnasadh, Midwinter instead of Yule.
- **Your own dates** — ancestors, anniversaries, birthdays. They appear in the panel on the day.
- **Month names** in Old Norse, modern, or both — on the wheel as well as the panel.
- **Moonrise and moonset**, sunrise and sunset, a countdown to the next Sabbat.
- **Southern hemisphere**, worked out from your time zone or set by hand: the Sabbats move to
  where they belong and the names swap to the opposite side of the wheel.
- **Colours, sizes and dimming** for every ring.

A mistake in the settings never stops the wallpaper: it falls back to the default and writes a
plain-English note in `build/log.txt`.

## Accuracy

Solstices and equinoxes are calculated for your time zone and are right to the minute; the moon
phase and its rise and set times come from the same source (Meeus, *Astronomical Algorithms*).
Nothing is looked up online, and nothing about you leaves your computer. Rise and set times
need a rough position, which is estimated from your time zone unless you'd rather type it in.

## macOS

Not built yet. Most of it would work as it is; the Mac-specific parts (setting the wallpaper,
screen size, the daily schedule) still need writing and, more importantly, testing. **If you
use a Mac and would be willing to test, please open an issue** — that's all that's holding it
up.

## Something not right?

Open an issue with `build/log.txt` from your folder and what you expected to happen. The log
records every run and the version you're on.

## Credits and licence

MIT for the program and the wheel artwork; the moon icons are CC BY-SA 4.0 and the font is
DejaVu. Full details in [CREDITS.md](CREDITS.md) and [LICENSE](LICENSE).

Changes between versions are in [CHANGELOG.md](CHANGELOG.md). If you'd like to work on it, the
workshop notes are in [docs/WORKSHOP.md](docs/WORKSHOP.md).
