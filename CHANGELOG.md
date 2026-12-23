# What's changed

Newest first. Version numbers appear in the zip name, at the top of the README, and on every
line of `build/log.txt`, so you can always tell which copy someone is running.

## 1.4.0-rc6 — 23 December 2026  (Windows test build, not a finished release)

- **Updating no longer loses your settings when the new copy lands in a new folder.** The
  download is named after its version, so the folder Windows suggests when you extract it is
  named after that zip — and the new copy appears *beside* the old install rather than on top
  of it. Following the instructions to the letter still gave you two installs and a fresh
  settings file.

  The installer now notices: the scheduled task from the version you were running says which
  folder it lives in, so your settings are brought across for you and it tells you where the
  old folder is. **Your pictures are not moved** — they stay in the old folder, and the install
  says so, because they would otherwise go quietly unused.

- **It also says plainly which it did** — kept your settings, carried them over, or started
  from the defaults — and names the settings file, so this never has to be worked out
  afterwards.

- The README's updating section now warns about the folder Windows suggests.

## 1.4.0-rc5 — 20 December 2026  (Windows test build, not a finished release)

- **Fixed: setting the wheel to "left" could draw it on the right.** The wheel slides clear of
  the information panel rather than shrinking, and that slide was bounded only by the edges of
  the screen — so a panel standing in its way could push it the whole width of the screen. With
  the panel at the bottom centre, a left-hand wheel ended up hard against the right edge, and
  the log still said "wheel left", because what it reports is the setting rather than where the
  wheel actually went.

  **A side you choose is now an instruction.** The wheel stays where you put it and the panel
  sits beside it, or a little over it, which is what an overlay is for. "Automatic" may still
  be nudged out of the panel's way — it is a guess rather than an instruction — but never past
  the middle of the screen.

- The installer's list of what lands in the desktop folder never mentioned the app itself.

## 1.4.0-rc4 — 20 December 2026  (Windows test build, not a finished release)

rc3 installed cleanly and the app window opened on Windows for the first time. Four things came
out of watching it work.

- **It will no longer install from inside the zip.** Windows lets you open a .zip and run things
  straight out of it, unpacking to a temporary folder that Windows later deletes. Everything
  looked right — the task registered, the shortcuts appeared, the wallpaper was drawn and set —
  and the whole install would have quietly evaporated within days, leaving a scheduled task
  pointing at nothing. It now stops before registering anything and explains how to extract the
  folder first.

- **The wallpaper is drawn at the screen's real size again.** On a 1920x1080 laptop at 150%
  scaling, Windows told the program the screen was 1280x720, so the wallpaper was drawn small
  and stretched back up — soft, on a screen that could have had every pixel. It now asks the
  display directly, which answers in true pixels whatever Windows thinks the program knows.

- **The Today page can tell you when the next redraw is due on Windows.** It used to ask systemd,
  which does not exist there, and reported "Could not ask about the daily timer" — true, useless,
  and alarming when the task was registered and working. It now asks Task Scheduler.

- **No more "Samhain Â·" and "MÃ¶rsugur".** The log is UTF-8; the installer was printing it as
  though it were not.

## 1.4.0-rc3 — 20 December 2026  (Windows test build, not a finished release)

- **Fixed: the window could open with its buttons below the bottom of the screen.** Both windows
  asked for 820 pixels of height outright. On a laptop at 150% display scaling a 1920x1080
  screen is only 720 logical pixels high, so Save and Apply sat under the taskbar with no way to
  reach them. They now open at the size asked for or at what the screen can show, whichever is
  smaller. Every tab already scrolls, so nothing is lost. Found on a Windows laptop; it would
  have happened on any small or scaled screen, Linux included.

- **A failed install now says something useful.** rc1 stopped partway and showed only a .NET
  exception and a stack trace. It now says the install did not finish, that nothing was damaged,
  and that running `Install.cmd` again is safe and finishes the job — then the technical detail,
  for reporting.

- **It mentions OneDrive.** A new picture is drawn every day, and inside a OneDrive-backed folder
  — which on Windows 11 often includes the Desktop — every one is uploaded. The README always
  said to install elsewhere; by the time anyone reads that, the folder is already where it is.
  The installer now says so at the end. It is a note, not a refusal.

## 1.4.0-rc2 — 20 December 2026  (Windows test build, not a finished release)

- **Fixed: rc1's installer stopped partway with a red InvalidCastException.** Found within the
  hour by the first person ever to run it on Windows.

  The new shortcut was built in a variable called `$app`, and the install folder was already in
  `$App`. **PowerShell variable names are case-insensitive, so those are one variable**: making
  the shortcut destroyed the folder path, and the next line but one threw. Renamed to `$win`.

  `tools/test_windows_scripts.py` is new and refuses that outright, along with any variable read
  but never assigned. It runs here, without PowerShell, because there is no Windows machine to
  run the real thing on - which is exactly how rc1 got out.

  If you installed rc1: unzip rc2 over the same folder and run `Install.cmd` again. Re-running
  is safe, and it finishes what rc1 left half-done.

## 1.4.0-rc1 — 20 December 2026  (Windows test build, not a finished release)

**This one is for Windows, and it has not been run on Windows.** It is published as a
pre-release so that it can be tested before anyone is offered it as the current version. If you
have found it by accident, the finished version is 1.3.0.

- **Windows gets the app window.** Until now Windows had only the settings file and the
  scheduled task: there was no window, because PyQt6 — what the window is built from — was not
  in the download. It is now, along with Qt itself, so Windows gets the same three pages Linux
  has (Today, Pictures, Settings) and the same moon in the system tray.

  Nothing is fetched while it installs and nothing needs the internet afterwards. The whole
  thing rides inside the folder, the way Python and Pillow already did.

  **The download is much larger because of it: about 4 MB before, about 108 MB now.** Qt is
  78 MB of that. There is no way to have the window without carrying Qt, and no package manager
  on Windows to fetch it from, so this is the trade: a bigger download once, and a window.

  Settings now opens the Settings page rather than Notepad, the same as on Linux. **Update
  Wallpaper Now stays** — it redraws without opening anything, and it still works if the window
  ever will not. Nothing that worked before has been taken away.

  If anything about the window is wrong, the wallpaper itself is unaffected: the part that draws
  it never loads PyQt6 at all.

- **Fixed on Windows: the installer showed you a line from a previous day.** It printed the last
  three lines of the log after drawing, but a normal run writes two — so the third always came
  from an earlier run. The same fault was found and fixed on Linux for 1.3.0; nobody had looked
  at the Windows side. It now prints only the lines this install actually added.

- **Said plainly in both READMEs and on the project page: what each platform does and does not
  have.** The difference between Windows and Linux had never been written down anywhere a
  Windows user would read it.

## 1.3.0 — 20 December 2026

- **Backgrounds can now follow the months, not only the Sabbats.** `backgrounds/` gains a folder
  for each month alongside the Sabbat ones. Put photos in `12-December` and December's background
  comes from there; leave it empty and the Sabbat folder is used exactly as before.

  A Sabbat can run for seven weeks. Samhain begins on 31 October and does not end until Yule on
  21 December, so the first three weeks of December showed Samhain photos. Three of the eight
  Sabbats run past fifty days. A month folder gives a shorter stretch, and lets the two kinds of
  photo live apart — a Samhain altar belongs to the Sabbat, snow belongs to December.

  **Nothing changes for anyone who ignores this.** The month folders ship empty, an empty folder
  is skipped, and the order is month, then Sabbat, then `Any`. Checked by replaying 400
  consecutive days against the old rule written out longhand: with no month folders filled, every
  single day picks the same photo it always did.

  Name the folder `December` or `12-December`, in any capitalisation — whichever you reach for.

- **The installer offers to install what's missing, instead of telling you to go and find it.**
  If Pillow or PyQt6 isn't there, `install.sh` now says what it is for, shows the exact command
  for your machine — `apt`, `dnf` or `pacman`, chosen by which one you actually have — and asks.

  It does nothing unless you answer yes, and nothing at all runs as root otherwise. Say no and
  you get the command printed, exactly as before. Saying yes runs the command in front of you —
  your package manager then shows what it would change and asks you itself, because one small
  library can pull a great deal else with it and that is not a decision this installer should
  make for you. Nothing is bundled: the library comes from
  your own distribution, signed and updated along with everything else, so the download stays
  the size it has always been.

  An installer must never sit waiting on a question nobody can answer. There's no prompt when
  there's no terminal to answer it, so scripted installs print and carry on; an unrecognised
  package manager prints advice rather than asking; and the question itself times out after two
  minutes and reads as no.

- **The "Update Wallpaper Now" icon is gone on Linux.** The app redraws the wallpaper from its
  Today page and from the tray menu, so a separate icon pointing at a script was one way in too
  many. **Windows keeps it**, and should: there is no app window there yet, so the icon is still
  the way to redraw. (1.3.0 said this without naming the platform, which was wrong for Windows.)
  Upgrading removes it — from the desktop folder, the application menu and the install folder —
  rather than leaving it behind pointing at something the README no longer mentions.
  `update-now.sh` is still there for anyone who prefers a terminal, and still takes `--date`,
  `--no-set` and `--out` for previewing another day.

- **The README now describes the app.** It had not been rewritten since the app was added: it
  still said Settings opens a text file, and listed an icon this version removes. It now covers
  the three pages, the tray, PyQt6 (and that the wallpaper works without it), the new `layout`
  setting, the six places the panel can sit and the range the wheel size accepts.

- **The installer offers to close the app if it is still running from before the update.**
  A running program keeps the code it started with, so an update never reaches an app already
  sitting in your tray — and opening it from the tray or the icon brings that same old window
  back, which looks exactly like an update that worked. It is now pointed out and offered,
  rather than left for you to work out. Say no and nothing is touched; quit it from the tray
  whenever suits you.

- **Fixed: automatic could put the panel underneath your desktop icons.** It scores the
  photograph, and your icons are not in the photograph — so a clear corner reads as the
  quietest place on the screen for the very reason that makes it the worst one. It landed under
  a row of icons on both machines here.

  A new setting, **Places automatic may use**, lists the six places with a tick each.
  Automatic only chooses among the ones you leave ticked, and the top-left and top-centre start
  unticked, because that is where desktop icons begin on very nearly every desktop there is.
  Untick wherever yours live, tick them back where they are clear. The boxes grey out if you
  pin the panel to one place yourself, since automatic is then not choosing anything.

  Nothing can see your icons, and nothing pretends to. Reading them out of the desktop's own
  settings was tried and rejected: it works only on KDE, only at some display scalings, and
  when it stops working it does so silently — leaving the panel on your icons again with no
  sign anything had failed.

- **Fixed: opening the app twice left two moons in the system tray.** Closing the window only
  hides it — the app waits in the tray on purpose, so the Today page stays one click away. But
  the desktop icon, clicked again, started a whole second app: two tray icons, two of
  everything, and no way to tell which was which.

  Opening it again now brings the window you already have to the front, which is what clicking
  an icon should do. The second copy never builds a window at all; it bows out in under a tenth
  of a second. A copy that was killed rather than quitted leaves nothing in the way — the next
  one simply takes the name back.

- **Fixed: "Redraw the wallpaper now" did not redraw the wallpaper.** The button on the Today
  page — and the same entry in the tray menu — drew the picture into a preview file and left the
  desktop exactly as it was. Pressing it looked like pressing nothing. It now runs the same
  command the 00:01 timer runs, so the picture on your screen changes there and then.

- **Fixed: dragging a slider in Settings did nothing.** Every slider in the window moved its
  number on screen but told the window nothing had changed, so **Save and Apply stayed switched
  off** and clicking Apply did not redraw. Typing in the number box beside a slider always
  worked, which is what made it look like one particular setting was broken rather than all
  eleven of them. The slider was silencing the number box while it drove it, and that box's
  signal is the one the window listens to.

- **Fixed: the wheel size slider could be set to a size the wallpaper refuses.** It ran from
  0.20, but a wheel smaller than 0.30 of the screen height is rejected when the wallpaper is
  drawn — and a rejected setting falls back to the default rather than being trimmed to fit. So
  anything from 0.20 to 0.29 was written to `config.toml`, reported as saved, and then quietly
  ignored. The slider now stops at 0.30, and the setting's own line in `config.toml` says the
  range out loud, so hand-editing the file hits the same wall knowingly.

- **The information panel can sit in six places, and "automatic" now earns its name.** Top and
  bottom centre join the four corners, under **Where the panel sits** on the panel tab.

  Before, "automatic" meant one fixed rule — the bottom corner on the wheel's side — so the top
  of the screen was somewhere the panel only ever went if you put it there yourself. It now looks
  at the day's finished background and picks whichever of the six places disturbs the picture
  least, while keeping clear of the wheel. A photo lit along the bottom sends the panel to the
  top; a bright corner sends it elsewhere; a dark corner keeps it.

  **If you had chosen a place yourself, nothing changes** — your choice is still your choice. It
  is only "automatic" that got better at its job, and the old behaviour is still there by name as
  "Bottom left" and "Bottom right".

- **The wheel can now stand aside for the photo.** A new setting, **How the wheel and the photo
  share the screen**, on the wheel tab — or `layout` in `config.toml`.

  `"classic"`, the default, is exactly what you have always had: the wheel over the picture,
  nothing moved. `"apart"` pushes the wheel out towards one edge and slides the picture the other
  way, overlapping a little so the two still read as one background rather than two blocks.

  It is for photos whose subject sits in the middle, where the wheel lands squarely on it and
  moving the wheel to the other side does not help. Measured across one library of 33 landscape
  photos: the wheel covered **34%** of what was worth looking at on average, and more than 40% of
  it in six of them; with `"apart"` that falls to **19%** on average and no photo over 40%.

  Nothing is thrown away that the screen was not already cropping — a photo wider than your
  screen is simply slid, since those edges were being cut anyway. Only a photo the exact shape of
  your screen has no slack, and there the picture is zoomed by at most 1.3x to make room.
  Portrait and square photos already stepped aside and are untouched.

  **Nothing changes unless you ask for it.** The default is `"classic"`, and it goes down the
  same code path it always did — checked pixel for pixel on photos of four different shapes, both
  sides of the screen.

- **There is an app now.** It is in your application menu and in the "Wheel of the Year" folder
  on your desktop, alongside the shortcuts that were already there. It opens one window with
  three pages, and sits in the system tray while it is open.

  **Today** shows the wallpaper that is on the screen, what it chose and why, when the next
  automatic redraw is due, and a button to redraw straight away.

  **Pictures** lists every folder and how full it is — and, more to the point, works out which
  days of the year ahead have no picture at all and would draw plain black. An empty January
  that falls back to Yule is marked as exactly that, not as a fault.

  **Settings** is config.toml with dropdowns, sliders and colour pickers instead of quotation
  marks. The help under each control is that setting's own comment, read from
  `config.default.toml` as the window opens, so the file and the window can never disagree
  about what something does. **Apply** saves and redraws there and then.

  Saving changes only the lines it has to: comments, blank lines and the column the comments
  are lined up in all survive, and hand-editing the file still works exactly as before. A
  setting your file has never had arrives with its explanation beside it. Opening the window
  and saving without touching a control leaves the file byte for byte as it was.

  It needs PyQt6 — `sudo apt install python3-pyqt6` on Debian/Ubuntu/Kubuntu/Mint,
  `sudo dnf install python3-pyqt6` on Fedora, `sudo pacman -S python-pyqt6` on Arch. Without it
  the icon says so and opens the text file instead, and the installer tells you at the end
  rather than leaving you to find out. **The wallpaper does not need any of this**: the daily redraw is still the
  timer's job and keeps working whether the app is installed, opened or closed.

  Save and Apply stay dark until something has actually changed. Not "until you touch a
  control" — until the controls say something different from the file. Move a slider and put it
  back and they go dark again. A lit button that does nothing teaches people to ignore lit
  buttons.

- **The picture folders open inside the app**, not in a file manager. Pressing **Open** on the
  Pictures page shows the folder's photographs as thumbnails, in the app's own window, with the
  one that is on the screen today marked. Drag photographs onto the window to add them, or
  choose some and move them to another month or take them out.

  Adding **copies**: the photograph you dragged in stays where it was. A name already in use is
  never written over — the new one arrives as `beach (2).jpg`. **Remove** means the wastebasket,
  through the same `gio trash` the desktop itself uses, so the desktop's own "put back" works;
  if the wastebasket cannot be reached nothing is deleted at all and it says so. **Open in file
  manager** is still there for everything else.

  Thumbnails are decoded small, so a folder of 4K photographs opens as fast as any other.

- **The look is Iron and Ember**, the same theme Seiðr 3D uses, so the two look like a pair.
  The app's icon is the full moon from the wheel itself — the very picture that
  `moon_light = "real"` lights to make every phase — rather than a drawing of one.

- **The zip no longer carries the four launchers from the machine that built it.** Every
  release until now shipped `Settings.desktop`, `Pictures.desktop`, `Update Now.desktop` and
  `Wheel of the Year.desktop` with the maintainer's own folder path written inside them.
  `install.sh` always overwrote them with yours, so nothing was ever broken — but anyone who
  clicked one before installing was clicking a launcher pointing at a folder that does not exist
  on their computer. They are written at install time now, and only then.

- **The log now says which folder the background came from**, e.g. `background: 12-December/snow.jpg`
  instead of `background: snow.jpg`, so you can tell at a glance which rule won today.

- **Fixed: eight misspelled words on the wheel itself.** They were typed into the drawing before
  the first release, so they have been on every wallpaper ever drawn. Gemini had no end date at
  all: the line meant to hold `20` was left empty, and the wheel read `May 21-June`.

  | the wheel said | it now says |
  |---|---|
  | `May 21-June` | `May 21-June 20` |
  | `Winter Soltice` | `Winter Solstice` |
  | `Autum Equinox` | `Autumn Equinox` |
  | `AQUAIUS` · `Jan20-Feb 18` | `AQUARIUS` · `Jan 20-Feb 18` |
  | `Skerla-May` | `Skerpla-May` |
  | `Sturgeon Mon` | `Sturgeon Moon` |
  | `Góa-Feburary` | `Góa-February` |
  | `Apr 20-May20` | `Apr 20-May 20` |

  `Skerla-May` and `Góa-Feburary` only ever appeared with `month_names = "both"` — the Norse-only
  and modern-only month labels were spelled correctly already.

  Two of these labels are set from their left edge rather than their middle, so gaining a letter
  shoved them sideways in their wedge; both were nudged back by half the width they gained and
  now sit within a pixel of where they were. Nothing else in the drawing moved: of the 204
  prepared pictures, 173 came out byte-identical, 19 differ only by rounding inside the moon
  photographs, and the rest are the eight corrected labels and the one southern-hemisphere copy.

## 1.2.0 — 8 December 2026

- **New setting `moon_light`.** Left alone (`"icons"`) nothing changes at all: today's moon is
  drawn as one of four stock pictures, as it always has been, and each one is held for about a
  week before the next takes over. Set to `"real"` and today's moon is instead lit from where
  the moon actually is, so the shadow creeps across it a little each day. The moon in the
  information panel follows the same setting, so the two can never disagree.

  Near full moon and near new moon it barely changes from one day to the next. That is the moon
  itself and not a fault — nobody can tell a real moon apart two days either side of full.

  It is built from the full-moon picture rather than the four separate ones, which is the more
  truthful way round: the moon always turns the same face to us, so a real crescent shows the
  same craters as the full moon, just mostly unlit.

- **New setting `moon_shadow`** — how visible the unlit part is, from `0` for invisible up to
  `1`. The default `0.1` leaves the dark side faintly there, the way earthshine looks.

- **Southern hemisphere is handled.** The moon is seen upside down south of the equator, so the
  shadow falls on the other side. Checked as an exact mirror at every stage of the cycle.

- As always, a new setting does not appear in a config file that already exists. Both are listed
  in `config.default.toml` and in the README, and leaving them out keeps the old behaviour.

- **Fixed: today's moon was being sliced off square at the edge of the wheel.** Today's moon is
  drawn larger than the slot it sits in, and the ring of moons runs right to the rim of the
  wheel, so at eight of the forty-eight slots the enlarged moon hung over the edge of the
  picture and the overhang was simply thrown away — a straight cut instead of a round rim, up to
  13 pixels deep. On 27 November 2026 it took 66 pixels off the top of a 112-pixel moon.

  **This is not new in this version** and it is not caused by `moon_light`: it has been there
  since today's moon was first enlarged, and it shows exactly the same with the stock pictures.
  The wheel is now drawn with a margin wide enough for the overhang, and that margin is extra
  space outside the wheel rather than taken out of it, so the wheel is still laid out at exactly
  the size and place it always was — checked pixel by pixel against the old code.

  The eight slots are the ones at the very top, bottom, left and right of the ring: for a full
  moon those fall in November, February, May and August.

## 1.1.3 — 22 November 2026

Windows only, and Uninstall again. Nothing about the wallpaper changed; Linux is unaffected
apart from the version number.

- **Fixed: Uninstall could leave a shortcut behind with a confusing error.** It removed its
  shortcuts without `-Force`, so a read-only or hidden one — which a managed or synced desktop
  can produce — would print a red error and stay where it was. It now removes them the same way
  it removes the folder.
- **The Windows uninstall logic is now actually tested.** It had been written, reviewed and
  shipped without ever being run, because there is no PowerShell on the machines it was written
  on. `uninstall.ps1` now keeps that cleanup in a function, and `tools/test_windows_uninstall.ps1`
  runs the real function against a sandbox folder: a clean folder is removed, a folder holding
  your own files keeps them, and `desktop.ini` alone doesn't keep an empty one alive. The test
  drives the shipped code rather than a copy of it, so the two can't drift apart.

## 1.1.2 — 22 November 2026

- **Fixed: Uninstall could delete a launcher of your own.** It cleared its applications-menu
  entries with the wildcard `wheel-of-the-year-*.desktop`, which also matches any launcher you
  made yourself whose filename happens to start the same way — it would have been removed
  without a word. Uninstall now names its own three entries instead, and leaves everything else
  alone. Same principle as 1.1.1: remove only what we put there.

## 1.1.1 — 21 November 2026

Both of these are about **Uninstall**. Nothing about the wallpaper itself changed, and you only
need this version if you ever intend to remove the program.

- **Fixed: Uninstall stopped halfway on Linux, without saying so.** It cleared the daily timer
  and the desktop folder's links, then hit a line meant to tidy up a leftover from 1.0.0 and
  quit with no message at all. Left behind: the entries in your applications menu, any loose
  desktop icons, and the "Removed." confirmation — so it looked like nothing had happened, and
  running it again changed nothing. If you have uninstalled since 1.0.1 and still have a
  "Wheel of the Year" entry in your menu, this is why; installing and uninstalling this version
  clears it.
- **Fixed: Uninstall on Windows deleted the whole "Wheel of the Year" desktop folder**, including
  anything you had put in it yourself. It now removes only the shortcuts it created, and removes
  the folder only if that leaves it empty — which is what the Linux side has done since 1.0.1
  and what it always should have done on both.

## 1.1.0 — 21 November 2026

- **The day of the week can now be written in Old Norse.** Set `day_names = "norse"` under
  `[panel]` and the panel reads **þórsdagr** where it used to read Thursday. The week
  runs mánadagr, týsdagr, óðinsdagr, þórsdagr, frjádagr, laugardagr, sunnudagr — four of them
  named for Máni, Týr, Óðinn and Þórr, which is where the English Tuesday, Wednesday, Thursday
  and Friday get their names too. These are the older forms: Iceland later swapped the four
  god-named days for neutral numbered ones, so modern Icelandic no longer uses them. Pairs with
  `month_names = "norse"` if you want the whole panel in the older names.
  `day_names = "modern"` is the default, so nothing changes unless you ask for it.
- **Fixed: both READMEs said Yule defaults to 12 days.** It defaults to 3 — the three-night
  midwinter feast — exactly as the 1.0.0 notes and the comments in `config.toml` say. The wrong
  number was only ever in those two settings tables; the program itself has always used 3, and
  `Yule = 12` is still yours to set if you keep the twelve nights.

## 1.0.1 — 7 November 2026

- **The Pictures shortcut now opens all four picture folders**, not just the backgrounds. It was
  a folder called "Pictures" that hid three quarters of your pictures — the wedges, the ring
  symbols and the centre were one level up with nothing pointing at them. It now holds
  **Backgrounds**, **Wedges**, **Sabbat ring** and **Centre** side by side. The ring symbols
  matter more than they used to: with `festival_only` they are what lights between Sabbats.
- **Fixed: the desktop shortcuts showed as "...desktop" and asked what to do when opened.** A
  launcher only counts as one where the desktop trusts it, which on KDE means an applications
  directory. The old fix used `gio set metadata::trusted`, a GNOME convention that KDE answers
  "not supported" to — so it had never worked. The shortcuts are now links to the trusted copies
  and open straight away.
- **Added a "Program folder" link** to the same desktop folder, so the install itself — the
  README, the CHANGELOG, `install.sh` and `build/log.txt` (the file to send if something goes
  wrong) — is one click away instead of something to go hunting for.
- **Settings gets its gear icon back** in the desktop folder, instead of a plain `Settings.toml`.

## 1.0.0 — 5 November 2026

First public release.

- **A Sabbat can now light only on the days it is actually kept.** Set `festival_only = true`
  and Samhain lights for its three nights, Yule for its three, and so on. In between,
  the symbol slot drawn in that gap lights instead — which finally gives the four Sabbat-ring
  symbols something to do, about 170 days of the year. In the four gaps where the wheel has no
  slot drawn, the Sabbat ring simply rests until the next Sabbat arrives. The month ring, moon
  ring, zodiac and inner wedge carry on lighting every day as before.
  Off by default: the wheel keeps working exactly as it did unless you turn this on.
- **How long each Sabbat is kept** is yours to set, under `[festival_days]`. The defaults follow
  how each is actually kept rather than treating them all alike: **Samhain 3 nights** (the
  Gaulish "three nights of Samonios", and the three-day assembly at Tara), **Yule 3 nights**
  (jól as a three-night midwinter feast — the familiar twelve nights are a modern
  reconstruction, so set `Yule = 12` if that is how you keep it), **Litha 3 days** (Midsummer in
  Scandinavia runs about three days around the Eve), and one day each for the rest.
- **Fixed: the panel never said "Samhain today".** On a Sabbat it skipped straight to counting
  down the next one, because the moment a Sabbat arrives it becomes the current one. The day
  itself now gets its own line.
- **The countdown can show the date**, not just the number of days: `countdown_style` takes
  `"days"`, `"date"` (Mabon · 22 September) or `"both"`.
- **Your background photos and the seasonal accent colour are unaffected** by any of this. They
  still follow the Sabbat's whole season, so your Samhain pictures stay up until Yule.

## 0.9.8 — 10 October 2026

- **The panel's colour can now follow the year.** `accent = "season"` gives each Sabbat its own
  colour — oxblood at Samhain, deep blue at Yule, bone at Imbolc, green at Ostara, fire red at
  Beltane, gold at Litha, wheat at Lughnasadh, russet at Mabon. Change any of them under
  `[accents]`. `accent = "rotate"` picks a different named colour each day instead.

## 0.9.7 — 10 October 2026

- **The whole panel now takes its colour from the accent**, not just the border and two lines.
  The text keeps the colour as it brightens instead of fading to cream.
- **"night" is a deeper blue** — the old one was so pale it looked like grey.
- **Very dark accents stay readable**: the dimmer lines are lifted to a minimum brightness.

## 0.9.6 — 10 October 2026

- **The panel's colour is now a setting.** `accent` takes a name — oxblood, gold, iron, bone,
  forest, night — or any colour code you like. It colours the panel's border and the words it
  highlights, and the Settings and Update icons match.
- **The default is now oxblood**, matching the wheel's Norse month ring, instead of gold.

## 0.9.5 — 10 October 2026

- **All the shortcuts now live in one "Wheel of the Year" folder on your desktop** instead of
  three loose icons: Settings, Update Wallpaper Now, and Pictures (which opens the folders the
  wallpaper reads). Older loose icons are tidied away when you install.
- **Added a Pictures shortcut**, so there's no hunting for the right folder.

## 0.9.4 — 26 September 2026

- **Fixed: a crash report after starting the computer.** If the PC was switched on and the
  wallpaper ran before the desktop had finished loading, it asked the system for the screen
  size too early and left a crash report behind. The wallpaper itself was always fine. It now
  waits for the desktop before asking, so nothing crashes.
- **Fixed:** the program could report success when setting the wallpaper had in fact failed.

## 0.9.3 — 23 September 2026

- **Fixed: one bad file could stop the wallpaper updating.** A file that isn't really a picture
  (a phone photo renamed to `.jpg`, or a half-copied download) used to stop the whole thing,
  and the wallpaper would quietly stay on yesterday's. Now it's skipped, the next picture is
  used, and the log says which file was ignored.
- **Fixed: sunrise, sunset, moonrise and moonset were an hour out** around daylight-saving
  changes. (Arizona never sees this; everywhere with clock changes does.)
- **Fixed:** a very large photo (50+ megapixels) used far more memory than it needed to.
- **Added:** a note in the log when a wedge folder is misnamed — `October` instead of
  `10-October` was being ignored silently.

## 0.9.2 — 21 September 2026

- **Fixed: "Update now" appeared to do nothing.** The new picture was drawn correctly, but the
  desktop kept showing the old one because the file name hadn't changed. Each redraw now gets
  its own name.
- **Fixed:** the "Update now" launcher didn't work when the folder path contained spaces.
- **Added: an "Update now" icon** (the arrow) on the desktop and in the folder, so you don't
  need a terminal after adding pictures or changing settings. It shows a brief notification
  when it's done.

## 0.9.1 — 20 September 2026

- **Removed the lock screen feature.** The lock screen and login screen became their own
  project, so this one now only sets the desktop wallpaper.

## 0.9.0 — 20 September 2026

First version given to other people.

- The wheel redraws itself every day and highlights what's current: the Sabbat, zodiac sign,
  Old Norse month, almanac moon name, today's moon phase, and — on the day itself — the
  solstice or equinox.
- A panel in the corner shows the date, moon phase and how much of the moon is lit, plus
  optional moonrise/moonset, sunrise/sunset, a countdown to the next Sabbat, and your own
  dates such as birthdays or anniversaries.
- **Your pictures, your wheel:** folders for background photos (one per Sabbat), art for the
  12 inner wedges, symbols for the 4 unnamed Sabbat-ring slots, and the centre.
- **Settings** in a plain text file with a gear icon to open it. A mistake in it never stops
  the wallpaper: the default is used and the log explains what wasn't understood.
- **North or south of the equator**, worked out from your time zone or set by hand.
- **Windows 10/11 and Linux** (KDE Plasma, GNOME). The Windows copy brings its own Python, so
  there's nothing else to install.
