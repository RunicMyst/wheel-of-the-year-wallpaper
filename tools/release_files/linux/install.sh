#!/usr/bin/env bash
# Wheel of the Year wallpaper - install or remove the daily refresh (Linux).
#   ./install.sh            install, and set today's wallpaper right away
#   ./install.sh --remove   stop the daily refresh
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
NAME=wheel-of-the-year
DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
SHORTCUTS="$DESKTOP_DIR/Wheel of the Year"      # one folder on the desktop holding all three

# Delete one of our shortcuts, but only if it is a link or a file. A real folder in there is the
# user's own, so it is skipped instead - which is also what keeps `set -e` from stopping the
# uninstall halfway: `rm -f` on a folder fails, and with stderr hidden it stopped in silence.
rm_ours() { local f; for f in "$@"; do [[ -L "$f" || -f "$f" ]] && rm -f "$f"; done; return 0; }

# Work out how this machine installs things, and what the library is called there. By the
# package manager that exists, not by guessing the distro's name: derivatives are legion and
# they all keep their parent's tools.
PKG=()
pkg_cmd() {   # $1 apt name, $2 dnf name, $3 pacman name
    PKG=()
    # No -y, deliberately. One library can drag in a great deal else - on Fedora a bare
    # `dnf install` once pulled 392 packages - and we have no idea what, so the package manager
    # must show its own summary and get its own yes. Our question is only "shall I run this?".
    if   command -v apt-get >/dev/null 2>&1; then PKG=(apt install "$1")
    elif command -v dnf     >/dev/null 2>&1; then PKG=(dnf install "$2")
    elif command -v pacman  >/dev/null 2>&1; then PKG=(pacman -S --needed "$3")
    else return 1; fi
    [[ ${EUID:-$(id -u)} -eq 0 ]] || PKG=(sudo "${PKG[@]}")
}

# Offer to install something that is missing, rather than printing a command and leaving the
# person to go and find it. Already there -> say nothing and carry on, which is the usual case
# on an upgrade. No terminal to answer the question -> print it and carry on, because a prompt
# nobody can answer is a hang. Answer no -> print it and carry on; nothing runs as root unless
# the answer was yes.
#   $1 python module, $2 what it is for, $3 apt, $4 dnf, $5 pacman
offer() {
    python3 -c "import $1" 2>/dev/null && return 0
    echo
    echo "$2"
    if ! pkg_cmd "$3" "$4" "$5"; then
        echo "  Your package manager isn't one this script knows (apt, dnf or pacman)."
        echo "  Install it yourself and run this again. The package is usually called"
        echo "    $3, $4 or $5"
        return 1
    fi
    if [[ ! -t 0 ]]; then
        echo "  Install it with:  ${PKG[*]}"
        return 1
    fi
    # -t 120: if nobody is at the keyboard the install must not sit there forever. A timeout
    # reads as no, prints the command, and carries on.
    local answer=""
    read -r -t 120 -p "  Install it now?  ${PKG[*]}  [y/N] " answer || true
    case "$answer" in
        [Yy]*) ;;
        *) echo "  Left alone. To do it later:  ${PKG[*]}"; return 1 ;;
    esac
    "${PKG[@]}" || { echo "  That didn't work. To try again:  ${PKG[*]}"; return 1; }
    python3 -c "import $1" 2>/dev/null || { echo "  Installed, but python3 still can't import $1."; return 1; }
    echo "  Installed."
    return 0
}

# An app already sitting in the tray keeps running the code it started with, so an upgrade
# never reaches it. Since 1.3.0 that is quieter rather than louder: a second copy hands over to
# the first, so clicking the desktop icon raises the OLD window and nothing looks wrong at all.
# Found on ODIN, 20 December 2026 - a Settings window missing a setting that was already on
# disk, for twelve hours. Matching the full path means another install's app is left alone.
# pgrep -f alone is NOT enough: it matches any command line that merely CONTAINS the path, so
# `kate .../app/app.py`, a `less`, or a shell whose command text mentions it would all count -
# and answering yes would then send SIGTERM to the person's text editor. Found by the laptop,
# 20 December 2026, before this shipped. So each candidate is checked against its own argv in
# /proc: argv[0] must be a python, and our app.py must appear before any OTHER .py. That one
# rule covers everything - `python3 -u app.py` and `python3 -X dev app.py` both count, because
# flags and their values are simply not .py files, while `python3 something_else.py app.py`
# stops at something_else.py. Trying to reason about which flags take a value was the first
# attempt and had a hole in it; the laptop found that too.
#
# Known and accepted: `python3 -m py_compile .../app/app.py` and `python3 -c '...'
# .../app/app.py` still count, because -m and -c swallow their argument and are not .py files.
# Narrowing that means reasoning about which flags consume what - the approach that already
# leaked twice here - to close a window of milliseconds in which nothing is at stake. Left as
# it is, on purpose.
running_app() {
    local pid args a
    for pid in $(pgrep -f "$DIR/app/app.py" 2>/dev/null || true); do
        [[ -r "/proc/$pid/cmdline" ]] || continue          # it may have exited just now
        mapfile -d '' -t args < "/proc/$pid/cmdline" 2>/dev/null || continue
        [[ ${#args[@]} -ge 2 ]] || continue
        [[ "${args[0]##*/}" == python* ]] || continue
        for a in "${args[@]:1}"; do
            [[ "$a" == "$DIR/app/app.py" ]] && { echo "$pid"; break; }
            [[ "$a" == *.py ]] && break                    # a different script: not our app
        done
    done
    return 0
}

# Offer to close it, on the same terms as the offers above: silent when there is nothing to
# say, no prompt where nobody can answer, no by default, and honest about what happened.
offer_restart() {
    local pids answer="" p
    pids="$(running_app)"
    [[ -n "$pids" ]] || return 0
    echo
    echo "The app is still running from before this update, so it is still the old version."
    echo "A running program does not pick up new files. Opening it from the tray, or from the"
    echo "desktop icon, shows you that same old window."
    if [[ ! -t 0 ]]; then
        echo "  Quit it from its tray menu and open it again to get this version."
        return 0
    fi
    read -r -t 120 -p "  Close it now? Anything unsaved in its Settings window would be lost.  [y/N] " answer || true
    case "$answer" in
        [Yy]*) ;;
        *) echo "  Left alone. Quit it from its tray menu whenever you like."; return 0 ;;
    esac
    for p in $pids; do kill "$p" 2>/dev/null || true; done
    for _ in 1 2 3 4 5 6 7 8 9 10; do
        [[ -n "$(running_app)" ]] || break
        sleep 0.3
    done
    if [[ -n "$(running_app)" ]]; then
        echo "  It did not close. Quit it from its tray menu instead."
        return 0
    fi
    echo "  Closed. Open it again from the desktop folder or your application menu."
    return 0
}

if [[ "${1:-}" == "--remove" ]]; then
    systemctl --user disable --now "$NAME.timer" 2>/dev/null || true
    rm_ours "$UNIT_DIR/$NAME.service" "$UNIT_DIR/$NAME.timer" "$DIR/Wheel of the Year.desktop" "$DIR/Settings.desktop" "$DIR/Update Now.desktop" "$DIR/Pictures.desktop"
    # Only the links we made, by name - anything of the user's own in there is left alone, and
    # the folder itself only goes if that leaves it empty.
    rm_ours "$SHORTCUTS/Wheel of the Year.desktop" \
            "$SHORTCUTS/Settings.desktop" "$SHORTCUTS/Update Wallpaper Now.desktop" \
            "$SHORTCUTS/Settings.toml" "$SHORTCUTS/Pictures.desktop" "$SHORTCUTS/Program folder"
    rm_ours "$SHORTCUTS/Pictures/Backgrounds" "$SHORTCUTS/Pictures/Wedges" \
            "$SHORTCUTS/Pictures/Sabbat ring" "$SHORTCUTS/Pictures/Ring symbols" \
            "$SHORTCUTS/Pictures/Centre"
    rm_ours "$SHORTCUTS/Pictures"                    # a plain symlink in 1.0.0 and earlier
    rmdir "$SHORTCUTS/Pictures" "$SHORTCUTS" 2>/dev/null || true
    # By name, not by wildcard: "wheel-of-the-year-*.desktop" would also sweep up a launcher
    # someone made themselves that happens to start the same way.
    APPS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
    rm_ours "$APPS_DIR/wheel-of-the-year.desktop" \
            "$APPS_DIR/wheel-of-the-year-settings.desktop" "$APPS_DIR/wheel-of-the-year-update.desktop" \
            "$APPS_DIR/wheel-of-the-year-pictures.desktop"
    rm_ours "$DESKTOP_DIR/Wheel of the Year Settings.desktop" "$DESKTOP_DIR/Wheel of the Year Update Now.desktop" \
            "$DESKTOP_DIR/Wheel of the Year Pictures.desktop"   # loose icons from older versions
    systemctl --user daemon-reload
    echo "Removed. Your current wallpaper stays until you change it."
    exit 0
fi

python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' \
    || { echo "Needs Python 3.11 or newer."; exit 1; }
offer PIL "Pillow is missing. The wallpaper cannot be drawn without it." \
      python3-pil python3-pillow python-pillow || {
    echo
    echo "Nothing has been installed or changed. Run ./install.sh again afterwards."
    exit 1; }

# What the Pictures launcher opens: the four-folder view in the desktop folder when there is a
# desktop, otherwise the install folder itself.
PICS_VIEW="$DIR"
[[ -d "$DESKTOP_DIR" ]] && PICS_VIEW="$SHORTCUTS/Pictures"

# First install: start from the default settings. Later updates keep the ones you have.
[[ -f "$DIR/config.toml" ]] || cp "$DIR/config.default.toml" "$DIR/config.toml"

mkdir -p "$UNIT_DIR"
cat > "$UNIT_DIR/$NAME.service" <<UNIT
[Unit]
Description=Wheel of the Year wallpaper
After=graphical-session.target

[Service]
Type=oneshot
ExecStart=/usr/bin/env python3 "$DIR/app/wheel-of-the-year.py"
UNIT
cat > "$UNIT_DIR/$NAME.timer" <<UNIT
[Unit]
Description=Refresh the Wheel of the Year wallpaper daily

[Timer]
OnCalendar=*-*-* 00:01:00
OnStartupSec=90
Persistent=true

[Install]
WantedBy=timers.target
UNIT
# The app itself: one window for the wallpaper, its pictures and its settings. It sits in the
# system tray while it is open. It does NOT draw the wallpaper on a schedule - the timer above
# does that, whether or not this has ever been opened.
cat > "$DIR/Wheel of the Year.desktop" <<LAUNCH
[Desktop Entry]
Type=Application
Name=Wheel of the Year
Comment=The wallpaper, its pictures and its settings
Exec=/usr/bin/env python3 "$DIR/app/app.py"
Icon=$DIR/app/assets/icons/moon.png
Terminal=false
StartupNotify=true
Categories=Graphics;Utility;
LAUNCH
chmod +x "$DIR/Wheel of the Year.desktop"

# A Settings launcher with a gear icon, so nobody has to know what opens a .toml file.
# It opens the Settings window; without PyQt6 installed that window says so and falls back to
# opening config.toml in a text editor, so this shortcut always does something useful.
cat > "$DIR/Settings.desktop" <<LAUNCH
[Desktop Entry]
Type=Application
Name=Settings (Wheel of the Year)
Comment=Change how the wallpaper looks
Exec=/usr/bin/env python3 "$DIR/app/settings.py"
Icon=$DIR/app/assets/icons/settings.png
Terminal=false
Categories=Settings;
LAUNCH
chmod +x "$DIR/Settings.desktop"

# Straight to the pictures: the folders are easy to confuse with any other copy.
cat > "$DIR/Pictures.desktop" <<LAUNCH
[Desktop Entry]
Type=Application
Name=Wheel of the Year Pictures
Comment=Open the folders the wallpaper actually reads
Exec=xdg-open "$PICS_VIEW"
Icon=folder-pictures
Terminal=false
Categories=Utility;
LAUNCH
chmod +x "$DIR/Pictures.desktop"

# The application menu first, because the desktop folder links to these copies.
#
# A .desktop file only counts as a launcher where the desktop environment trusts it, and on KDE
# that means one of the applications directories - a copy sitting in a folder of our own is shown
# as a plain file called "...desktop" and asks what to do with it when opened. A symbolic link to
# the trusted copy launches straight away, so that is what goes in the desktop folder below.
# (The old "gio set metadata::trusted" is a GNOME convention; KDE answers "not supported".)
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$APPS"
cp "$DIR/Wheel of the Year.desktop" "$APPS/wheel-of-the-year.desktop"
sed 's/^Name=.*/Name=Wheel of the Year Settings/' "$DIR/Settings.desktop" > "$APPS/wheel-of-the-year-settings.desktop"
sed 's/^Name=.*/Name=Wheel of the Year Pictures/' "$DIR/Pictures.desktop" > "$APPS/wheel-of-the-year-pictures.desktop"
chmod +x "$APPS/wheel-of-the-year.desktop" "$APPS/wheel-of-the-year-settings.desktop" \
         "$APPS/wheel-of-the-year-pictures.desktop"
# "Update Now" was its own icon until 1.3.0. The app redraws the wallpaper from the Today page
# and from the tray, so the icon is one way in too many - and an upgrade must take away what it
# stops shipping, or the old icon sits there pointing at a script nobody mentions any more.
rm -f "$APPS/wheel-of-the-year-update.desktop" "$DIR/Update Now.desktop"
update-desktop-database "$APPS" 2>/dev/null || true

# Everything in one folder on the desktop, so it is all in the same place.
if [[ -d "$DESKTOP_DIR" ]]; then
    mkdir -p "$SHORTCUTS/Pictures"
    rm -f "$SHORTCUTS/Settings.desktop" "$SHORTCUTS/Pictures.desktop" \
          "$SHORTCUTS/Update Wallpaper Now.desktop" "$SHORTCUTS/Settings.toml"   # older versions
    [[ -L "$SHORTCUTS/Pictures" ]] && rm -f "$SHORTCUTS/Pictures" && mkdir -p "$SHORTCUTS/Pictures"

    # All four picture folders, not just the backgrounds. The ring symbols matter more than they
    # look: with festival_only they are what lights between one Sabbat and the next.
    rm -f "$SHORTCUTS/Pictures/Ring symbols"    # called that briefly in 1.0.1
    ln -sfn "$DIR/backgrounds"  "$SHORTCUTS/Pictures/Backgrounds"
    ln -sfn "$DIR/wedges"       "$SHORTCUTS/Pictures/Wedges"
    ln -sfn "$DIR/sabbat-ring"  "$SHORTCUTS/Pictures/Sabbat ring"
    ln -sfn "$DIR/center"       "$SHORTCUTS/Pictures/Centre"

    # Straight to the install folder too: the README, the CHANGELOG, build/log.txt (the file to
    # send if something goes wrong) and install.sh all live there, and it is easily lost track of.
    ln -sfn "$DIR" "$SHORTCUTS/Program folder"

    # The app first: on a machine where the program folder is not itself on the desktop, this
    # link and the menu entry are the only ways in. 1.3.0 shipped the launcher to the program
    # folder alone, where a .desktop file is just a file - found on the laptop before release.
    ln -sfn "$APPS/wheel-of-the-year.desktop"          "$SHORTCUTS/Wheel of the Year.desktop"
    ln -sfn "$APPS/wheel-of-the-year-settings.desktop" "$SHORTCUTS/Settings.desktop"

    # tidy away the loose icons older versions put straight on the desktop
    rm -f "$DESKTOP_DIR/Wheel of the Year Settings.desktop" "$DESKTOP_DIR/Wheel of the Year Update Now.desktop" \
          "$DESKTOP_DIR/Wheel of the Year Pictures.desktop"
fi

systemctl --user daemon-reload

# Show what THIS install drew, and nothing else. `tail -n 3` showed the last three lines of the
# log whatever they were, so on an upgrade the previous night's run appeared above our own and
# read as part of the install - the laptop's transcript opened with a "wallpaper set" from
# 00:01:48, hours earlier. Found by watching a real install, 20 December 2026. Counting first
# and printing only what was added says exactly as much as happened and no more.
log_was=0
if [[ -f "$DIR/build/log.txt" ]]; then log_was=$(wc -l < "$DIR/build/log.txt"); fi
systemctl --user enable --now "$NAME.timer"
systemctl --user start "$NAME.service" || true
if [[ -f "$DIR/build/log.txt" ]]; then tail -n +$((log_was + 1)) "$DIR/build/log.txt" || true; fi
echo
echo "Wheel of the Year @VERSION@"
echo "Installed. The wallpaper refreshes every night at 00:01 and shortly after you log in."
echo "If you move this folder, run ./install.sh again."
echo "On your desktop there is now a \"Wheel of the Year\" folder holding:"
echo "  Wheel of the Year - the app: today's wallpaper, the pictures and the settings"
echo "  Pictures          - Backgrounds, Wedges, Sabbat ring and Centre"
echo "  Settings          - change how it looks"
echo "  Program folder    - the install itself: README, log, install.sh"
echo "They are in the application menu too: search for \"Wheel of the Year\"."
offer PyQt6 "The app window needs PyQt6, which isn't installed. The wallpaper itself does not:
it changes every day either way, and config.toml can be edited by hand." \
      python3-pyqt6 python3-pyqt6 python-pyqt6 || true
offer_restart
