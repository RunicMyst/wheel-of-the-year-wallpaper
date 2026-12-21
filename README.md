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

The Windows download brings everything with it — its own copy of Python, Pillow and PyQt6 — so
there is nothing to install and nothing is fetched while it installs. That is why it is the
larger download of the two: Qt alone is 78 MB of it.

On Linux you need Python 3.11+ and Pillow (`sudo apt install python3-pil` on Kubuntu/Ubuntu).
The app window also wants PyQt6 — `sudo apt install python3-pyqt6` on Kubuntu/Ubuntu,
`sudo dnf install python3-pyqt6` on Fedora, `sudo pacman -S python-pyqt6` on Arch. The installer
offers to run that for you. Without it the wallpaper still changes every day and Settings opens
`config.toml` in a text editor instead.

### The small print, if you like to know before you download

Both versions draw the same wallpaper from the same program and read the same `config.toml`.

**The app window on Windows is brand new and still being tested.** It is in `1.4.0-rc1`, a
pre-release, which is deliberately not the download above. In **1.3.0, the current version,
Windows has no app window**: Settings opens `config.toml` in Notepad, and `Update Wallpaper Now`
is how you redraw. If you are on Windows and would be willing to test the window, please open an
issue — one tester is all it needs.

The table is how the two compare once 1.4.0 is finished:

| | Linux | Windows 10/11 |
|---|---|---|
| Download | about 4 MB | about 108 MB |
| PyQt6, which the window is built from | one command from your distribution; the installer offers it | carried inside the download |
| Redraws itself every day | systemd timer, 00:01 and at log-in | Task Scheduler, 00:01 and at log-on |
| Redrawing on demand | the Redraw button, or `./update-now.sh` | the Redraw button, or `Update Wallpaper Now` |
| App window, tray moon, pictures, settings | the same | the same |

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

On Windows (from 1.4.0) the same shortcuts live in a **Wheel of the Year** folder on the desktop,
and the app is in the Start menu as well. Windows also keeps **Update Wallpaper Now** there: it redraws
without opening anything, and it still works if PyQt6 ever fails to load.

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
