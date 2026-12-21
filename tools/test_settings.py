#!/usr/bin/env python3
"""Checks for the Settings window and the config editing underneath it.

    python3 tools/test_settings.py

Exits 1 if anything fails, so it can be run before a release without reading the output.

Check 1 is the one that matters most. This code writes to a file somebody has been keeping
their own settings in, with their own comments in it, possibly for a year. Opening the window
and saving without touching a control must leave that file byte for byte as it was — not
"equivalent", not "parses the same", identical. Everything else here is a smaller version of
that promise.

The Qt checks are skipped if PyQt6 isn't installed, so this still runs on a machine without it.
"""
import os
import shutil
import sys
import tempfile
import tomllib
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")   # before Qt is imported anywhere

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wheel_of_year import configedit                   # noqa: E402

DEFAULT = ROOT / "tools" / "release_files" / "common" / "config.toml"
fails = []


def check(name, ok, detail=""):
    print(f"   {'PASS' if ok else 'FAIL'}  {name}{('  — ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def sample(tmp, text=None):
    p = Path(tmp) / "config.toml"
    p.write_text(text if text is not None
                 else DEFAULT.read_text(encoding="utf-8").replace("@VERSION@", "1.3.0-test"),
                 encoding="utf-8")
    return p


def main():
    with tempfile.TemporaryDirectory() as tmp:
        default = Path(tmp) / "config.default.toml"
        shutil.copy(DEFAULT, default)
        default.write_text(default.read_text(encoding="utf-8").replace("@VERSION@", "1.3.0-test"),
                           encoding="utf-8")

        # 1. writing nothing must change nothing
        print("\n1. a save that changes nothing must leave the file byte for byte as it was")
        p = sample(tmp)
        before = p.read_bytes()
        configedit.write(p, {}, default)
        check("no changes at all", p.read_bytes() == before)
        every = configedit.read(p)
        configedit.write(p, every, default)
        check("every setting rewritten to the value it already had", p.read_bytes() == before,
              f"{len(every)} settings")

        # 2. one change must touch one line
        print("\n2. changing one setting must change one line and nothing else")
        p = sample(tmp)
        was = p.read_text(encoding="utf-8").splitlines()
        configedit.write(p, {("look", "wheel_height"): "0.5"}, default)
        now = p.read_text(encoding="utf-8").splitlines()
        diff = [i for i, (a, b) in enumerate(zip(was, now)) if a != b]
        check("exactly one line differs", len(was) == len(now) and len(diff) == 1,
              f"{len(diff)} line(s) differ")
        check("and it is the right one and still carries its comment",
              len(diff) == 1 and "wheel_height = 0.5" in now[diff[0]] and "#" in now[diff[0]],
              now[diff[0]].strip() if diff else "")
        check("the comment stays in the column it was in",
              len(diff) == 1 and now[diff[0]].index("#") == was[diff[0]].index("#"))

        # 3. a '#' inside a value is not a comment
        print("\n3. a colour must survive, '#' and all")
        p = sample(tmp)
        check("the colour reads back whole",
              configedit.read(p)[("look", "norse_ring")] == '"#6a2c2c"',
              configedit.read(p)[("look", "norse_ring")])
        configedit.write(p, {("look", "norse_ring"): '"#123456"'}, default)
        t = tomllib.loads(p.read_text(encoding="utf-8"))
        check("and a new one is written whole", t["look"]["norse_ring"] == "#123456",
              t["look"]["norse_ring"])
        check("the comment beside it is untouched",
              "oxblood" in [l for l in p.read_text(encoding="utf-8").splitlines()
                            if l.startswith("norse_ring")][0])

        # 4. a setting the file doesn't have
        print("\n4. a setting the file has never had must arrive, in its own section, explained")
        p = sample(tmp, "\n".join(l for l in sample(tmp).read_text(encoding="utf-8").splitlines()
                                  if not l.startswith("moon_shadow")
                                  and "0 = invisible" not in l) + "\n")
        check("it really is missing to start with", ("look", "moon_shadow") not in configedit.read(p))
        configedit.write(p, {("look", "moon_shadow"): "0.25"}, default)
        lines = p.read_text(encoding="utf-8").splitlines()
        t = tomllib.loads(p.read_text(encoding="utf-8"))
        check("it reads back under [look]", t.get("look", {}).get("moon_shadow") == 0.25,
              "" if "moon_shadow" in t.get("look", {}) else "it is not under [look] at all")
        at = next((i for i, l in enumerate(lines) if l.startswith("moon_shadow")), len(lines) - 1)
        section = max(i for i, l in enumerate(lines[:at]) if l.strip().startswith("["))
        check("it landed inside [look], not in the next section",
              lines[section].strip() == "[look]", lines[section].strip())
        # Inside the section is not enough: landing under the next section's banner comment is
        # still technically [look] and still looks wrong to anyone reading the file.
        above = [l for l in lines[:at] if l.strip()][-1]
        check("it follows the last setting of [look], not a banner for the next section",
              not above.startswith("#"), f"the line above it is {above.strip()[:60]!r}")
        check("it brought its explanation with it", "#" in lines[at] and "invisible" in lines[at + 1],
              lines[at].strip())

        # 5. a section the file doesn't have
        print("\n5. a setting whose whole section is missing must still land somewhere valid")
        p = sample(tmp, '[panel]\nclock = "24h"\n')
        configedit.write(p, {("output", "keep"): "9"}, default)
        t = tomllib.loads(p.read_text(encoding="utf-8"))
        check("the new section parses and holds the value", t["output"]["keep"] == 9)
        check("and the section that was there is untouched", t["panel"]["clock"] == "24h")

        # 6. nothing written can break the file
        print("\n6. after any number of edits the file must still be valid TOML")
        p = sample(tmp)
        for value in ('"12h"', '"24h"'):
            for h in ("0.5", "0.78", "1.0"):
                configedit.write(p, {("panel", "clock"): value, ("look", "wheel_height"): h,
                                     ("panel", "show_sun_times"): "true"}, default)
        t = tomllib.loads(p.read_text(encoding="utf-8"))
        check("still parses after six rounds of edits",
              t["panel"]["clock"] == "24h" and t["look"]["wheel_height"] == 1.0
              and t["panel"]["show_sun_times"] is True)
        check("and it did not grow a duplicate line",
              sum(1 for l in p.read_text(encoding="utf-8").splitlines()
                  if l.startswith("clock")) == 1)

        # 7. the window's schema must match the real file
        print("\n7. every control in the window must stand for a setting that exists")
        try:
            from wheel_of_year import settings_ui
        except ImportError:
            print("   SKIP  PyQt6 isn't installed here")
        else:
            known = configedit.read(default)
            want = [(s, k) for _, s, spec in settings_ui.TABS for k, _, _ in spec]
            want += [("screen", "width"), ("screen", "height"), ("output", "keep")]
            missing = [f"{s}.{k}" for s, k in want if (s, k) not in known]
            check("no control points at a setting the config file doesn't have", not missing,
                  "; ".join(missing))
            unlabelled = [k for _, _, spec in settings_ui.TABS for k, _, _ in spec
                          if k not in settings_ui.LABELS]
            check("every control has a plain-English label", not unlabelled, "; ".join(unlabelled))
            helps = configedit.help_text(default)
            nohelp = [f"{s}.{k}" for s, k in want if not helps.get((s, k))]
            check("every setting in the file has a comment to show as help", not nohelp,
                  "; ".join(nohelp))

            # A slider that can reach a number the wallpaper refuses is worse than no slider:
            # the file is written, the window says it saved, and the drawing quietly uses the
            # default instead. The wheel size slider did exactly that — it went down to 0.20
            # while config.py accepts nothing under 0.30. Ask the real validator, not a second
            # copy of the numbers, so the two can never drift apart again.
            from wheel_of_year import config as rules
            rejected = []
            for _, section, spec in settings_ui.TABS:
                for key, kind, opts in spec:
                    if kind != "number":
                        continue
                    lo, hi = opts[0], opts[1]
                    fallback = rules.DEFAULTS[section][key]
                    for edge in (lo, hi):
                        if rules._check(section, key, edge, fallback, []) != edge:
                            rejected.append(f"{section}.{key} at {edge}")
            check("no slider can reach a number the wallpaper would throw away", not rejected,
                  "; ".join(rejected))

            # Dragging a slider must tell the window something moved. It didn't: NumberBox
            # blocked the number box's signal while the slider drove it, and that signal is
            # the only thing the window listens to — so Save and Apply stayed dead for every
            # slider in the window, on every tab. Typing in the box beside it always worked,
            # which is what made it look like the wheel size setting in particular.
            try:
                from PyQt6.QtWidgets import QApplication
            except ImportError:
                print("   SKIP  PyQt6 isn't installed here")
            else:
                qt = QApplication.instance() or QApplication([])   # keep it: no name, no app
                silent = []
                for _, section, spec in settings_ui.TABS:
                    for key, kind, opts in spec:
                        if kind != "number":
                            continue
                        lo, hi, step, places = opts
                        box = settings_ui.NumberBox(lo, lo, hi, step, places)
                        heard = []
                        box.changed.connect(lambda: heard.append(1))
                        box.slider.setValue(box.slider.value() + 1)   # a nudge of the slider
                        if not heard or box.value() == lo:
                            silent.append(f"{section}.{key}")
                check("dragging a slider tells the window it moved", not silent,
                      "; ".join(silent))

                # The places automatic may use. Same lesson as the sliders: a control that
                # does not tell the window it moved leaves Save and Apply dead, and the person
                # concludes the setting does not work. Checked here rather than trusted.
                box = settings_ui.PlacesBox('["bottom-right", "top-right"]')
                check("the tick boxes come up showing what the file says",
                      box.value() == ["top-right", "bottom-right"], str(box.value()))
                heard = []
                box.changed.connect(lambda: heard.append(1))
                box.boxes["bottom-left"].setChecked(True)
                check("ticking a place tells the window it moved", len(heard) == 1,
                      f"heard {len(heard)} time(s)")
                check("and the new place is in the value",
                      "bottom-left" in box.value(), str(box.value()))
                box.boxes["top-right"].setChecked(False)
                check("unticking one takes it out again",
                      "top-right" not in box.value() and len(heard) == 2, str(box.value()))

                # What gets written must be a TOML list, not a string that looks like one.
                written = configedit.toml_value(box.value())
                check("it is written as a list the file can hold",
                      written.startswith("[") and written.endswith("]") and '"' in written,
                      written)
                check("and reading that back gives the same places",
                      configedit.toml_list(written) == box.value(), written)

                # Every place offered must be one the wallpaper will actually accept, and
                # every place the wallpaper accepts must be offered - neither list may drift.
                from wheel_of_year import compose as drawing
                offered = [v for v, _ in settings_ui.PlacesBox.PLACES]
                check("every place offered is one the panel can sit in",
                      sorted(offered) == sorted(drawing.PANEL_SPOTS),
                      f"offered {sorted(offered)}")
                kept = rules._check("panel", "auto_corners", offered,
                                    rules.DEFAULTS["panel"]["auto_corners"], [])
                check("ticking all six is accepted whole", sorted(kept) == sorted(offered),
                      str(kept))

                # Empty is allowed to happen - it must not wipe the setting or crash.
                for b in box.boxes.values():
                    b.setChecked(False)
                check("unticking everything gives an empty list, not an error",
                      box.value() == [], str(box.value()))
                note = []
                fell_back = rules._check("panel", "auto_corners", [],
                                         rules.DEFAULTS["panel"]["auto_corners"], note)
                check("which the wallpaper turns back into the default, and says so",
                      fell_back == rules.DEFAULTS["panel"]["auto_corners"] and note,
                      note[0] if note else "no note written")

    # ---------------------------------------------------------------- windows fit the screen
    # Both windows used to ask for 820 pixels of height outright. On a laptop at 150% display
    # scaling, 1920x1080 is only 720 logical pixels high, so Save and Apply sat below the
    # bottom edge of the screen with no way to reach them. Reported from a Windows laptop.
    print("\nWindows fit on the screen they open on")
    from PyQt6.QtCore import QRect
    from wheel_of_year import theme

    class FakeScreen:
        def __init__(self, w, h):
            self._r = QRect(0, 0, w, h)

        def availableGeometry(self):
            return self._r

    class FakeWindow:
        def __init__(self, screen):
            self._screen, self.size = screen, None

        def screen(self):
            return self._screen

        def resize(self, w, h):
            self.size = (w, h)

    for label, (sw, sh), asked, expect in (
            ("a big desktop monitor", (3072, 1728), (760, 820), (760, 820)),
            ("a 1080p laptop", (1920, 1032), (760, 820), (760, 820)),
            ("the same laptop at 150% scaling", (1280, 672), (760, 820), (760, 592)),
            ("a very small screen", (800, 400), (1040, 820), (740, 320)),
    ):
        w = FakeWindow(FakeScreen(sw, sh))
        theme.fit_to_screen(w, *asked)
        check(f"{label} ({sw}x{sh}): asked {asked[0]}x{asked[1]}, opens "
              f"{w.size[0]}x{w.size[1]}",
              w.size == expect, f"expected {expect}")
        check(f"  and it is not taller than the screen", w.size[1] <= sh or sh < 400,
              f"{w.size[1]} > {sh}")

    # A window that has not been shown yet may report no screen of its own. It must then fall
    # back to the primary screen rather than ignoring the limit - that is the first-open case,
    # which is exactly when getting it wrong puts the buttons off the bottom.
    space = QApplication.instance().primaryScreen().availableGeometry()
    w = FakeWindow(None)
    theme.fit_to_screen(w, 760, 820)
    check("a window with no screen of its own falls back to the primary screen",
          w.size[1] <= space.height() and w.size[0] <= space.width(),
          f"{w.size} against {space.width()}x{space.height()}")

    print()
    if fails:
        print(f"FAILED: {len(fails)} check(s) — " + "; ".join(fails))
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
