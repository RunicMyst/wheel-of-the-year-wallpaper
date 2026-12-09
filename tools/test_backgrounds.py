#!/usr/bin/env python3
"""Checks for the background folders — a month folder wins, the Sabbat folder carries the rest.

    python3 tools/test_backgrounds.py

Exits 1 if anything fails, so it can be run before a release without reading the output.

Check 1 is the one that matters most. A Sabbat runs up to 51 days, so Samhain still picks the
background three weeks into December, which is what this change is for. But the change is only
worth having if it costs nothing to people who have never heard of it: anyone who has filled
only the Sabbat folders must get byte-for-byte the same picture on the same day as before. That
check compares against the old rule written out longhand, not against the new code's own idea
of itself.
"""
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image                                    # noqa: E402

from wheel_of_year import calendar, folders              # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(f"   {'PASS' if ok else 'FAIL'}  {name}{('  — ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def put(folder, *names):
    """Make a folder and drop real, readable pictures in it."""
    folder.mkdir(parents=True, exist_ok=True)
    for i, n in enumerate(names):
        Image.new("RGB", (8, 8), (i * 20 % 256, 40, 60)).save(folder / n)
    return folder


def chosen(root, day):
    """What the app would use as today's background, for a day in the northern hemisphere."""
    st = calendar.state_for(day, hemisphere="north")
    return folders.pick(day, folders.month_folder(root, st.month),
                        root / st.sabbat, root / "Any")


def old_rule(root, day):
    """The rule as it stood before month folders existed: the Sabbat folder, then Any."""
    st = calendar.state_for(day, hemisphere="north")
    pics = folders.pictures(root / st.sabbat) or folders.pictures(root / "Any")
    return pics[day.toordinal() % len(pics)] if pics else None


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "backgrounds"

        # 1. nothing changes for someone who has only filled the Sabbat folders
        print("\n1. with no month folders, every day must pick exactly what it always did")
        put(root / "Samhain", "a.jpg", "b.jpg", "c.jpg", "d.jpg", "e.jpg")
        put(root / "Yule", "y1.jpg", "y2.jpg")
        put(root / "Mabon", "m1.jpg")
        put(root / "Any", "any.jpg")
        day, bad = date(2026, 1, 1), []
        for _ in range(400):
            a, b = chosen(root, day), old_rule(root, day)
            if a != b:
                bad.append(f"{day}: {a and a.name} vs {b and b.name}")
            day += timedelta(days=1)
        check("400 days running, new code matches the old rule", not bad,
              "identical every day" if not bad else "; ".join(bad[:3]))

        # 2. a month folder with pictures in it wins
        print("\n2. a month folder must take over for its month")
        put(root / "12-December", "dec1.jpg", "dec2.jpg")
        got = chosen(root, date(2026, 12, 8))
        check("8 December uses the December folder", got is not None and got.parent.name == "12-December",
              f"picked {got.parent.name}/{got.name}" if got else "picked nothing")
        got = chosen(root, date(2026, 11, 8))
        check("8 November still uses Samhain", got is not None and got.parent.name == "Samhain",
              f"picked {got.parent.name}/{got.name}" if got else "picked nothing")
        got = chosen(root, date(2026, 12, 28))
        check("28 December uses December, not Yule", got is not None and got.parent.name == "12-December",
              f"picked {got.parent.name}/{got.name}" if got else "picked nothing")

        # 3. an empty month folder must fall straight through
        print("\n3. an empty month folder must change nothing")
        (root / "11-November").mkdir()
        got = chosen(root, date(2026, 11, 8))
        check("an empty November folder falls back to Samhain",
              got is not None and got.parent.name == "Samhain",
              f"picked {got.parent.name}/{got.name}" if got else "picked nothing")

        # 4. however it is named
        print("\n4. the folder may be named either way, in any capitalisation")
        for name in ("December", "12-December", "DECEMBER", "12-december", "dEcEmBeR"):
            with tempfile.TemporaryDirectory() as t2:
                r2 = Path(t2) / "backgrounds"
                put(r2 / "Samhain", "s.jpg")
                put(r2 / name, "d.jpg")
                got = chosen(r2, date(2026, 12, 8))
                check(f'"{name}" is recognised', got is not None and got.parent.name == name,
                      f"picked {got.parent.name}" if got else "picked nothing")

        # 5. a month folder must not leak into another month
        print("\n5. a month folder must be used for its own month only")
        with tempfile.TemporaryDirectory() as t2:
            r2 = Path(t2) / "backgrounds"
            put(r2 / "Samhain", "s.jpg")
            put(r2 / "07-July", "j.jpg")
            wrong = [d for d in (date(2026, 11, 8), date(2026, 12, 8), date(2026, 1, 8))
                     if (g := chosen(r2, d)) is not None and g.parent.name == "07-July"]
            check("a July folder is never used outside July", not wrong,
                  "" if not wrong else f"used in {wrong}")
            got = chosen(r2, date(2026, 7, 8))
            check("and it is used in July", got is not None and got.parent.name == "07-July",
                  f"picked {got.parent.name}" if got else "picked nothing")

        # 6. the daily rotation must still be a rotation
        print("\n6. a month folder must still rotate one picture a day")
        with tempfile.TemporaryDirectory() as t2:
            r2 = Path(t2) / "backgrounds"
            put(r2 / "12-December", "d1.jpg", "d2.jpg", "d3.jpg")
            seen = [chosen(r2, date(2026, 12, d)).name for d in range(1, 10)]
            check("nine days give three pictures, each in turn, repeating every three",
                  len(set(seen)) == 3 and seen[:3] == seen[3:6] == seen[6:9], " ".join(seen))

        # 7. a folder nobody filled must never leave the screen black
        print("\n7. with nothing to show, the fallbacks must still work")
        with tempfile.TemporaryDirectory() as t2:
            r2 = Path(t2) / "backgrounds"
            (r2 / "12-December").mkdir(parents=True)
            (r2 / "Samhain").mkdir()
            put(r2 / "Any", "any.jpg")
            got = chosen(r2, date(2026, 12, 8))
            check("empty month and empty Sabbat fall through to Any",
                  got is not None and got.parent.name == "Any",
                  f"picked {got.parent.name}" if got else "picked nothing")
            check("and with nothing at all it returns None, rather than raising",
                  chosen(Path(t2) / "nothing-here", date(2026, 12, 8)) is None)

    print()
    if fails:
        print(f"FAILED: {len(fails)} check(s) — " + "; ".join(fails))
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
