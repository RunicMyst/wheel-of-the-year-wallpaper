#!/usr/bin/env python3
"""Checks for the in-app picture folder view.

    python3 tools/test_folder_view.py

Exits 1 if anything fails, so it can be run before a release without reading the output.

This code is the only part of the whole project that writes to, moves, or removes somebody's
own photographs. So the checks here are mostly about what it must *never* do: a picture
brought in is copied, never taken from where it was; a name already in use is never written
over; and if the wastebasket can't be reached, nothing is deleted at all. A folder that draws
one day's wallpaper is worth less than the only copy of a photograph.

The Qt checks are skipped if PyQt6 isn't installed, so this still runs on a machine without it.
"""
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")   # before Qt is imported anywhere

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image                                   # noqa: E402

from wheel_of_year import folders                       # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(f"   {'PASS' if ok else 'FAIL'}  {name}{('  — ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def picture(path, colour=(90, 40, 20)):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (160, 90), colour).save(path)
    return path


def names(folder):
    return sorted(p.name for p in folders.pictures(folder))


def main():
    try:
        from PyQt6.QtWidgets import QApplication
    except ImportError:
        print("\nPyQt6 isn't installed — nothing here can be checked.")
        return 0
    from wheel_of_year import folder_ui

    app = QApplication.instance() or QApplication([])

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / "home"
        root = home / "backgrounds"
        library = Path(tmp) / "library"            # stands in for his own photo collection
        for n in ("a.jpg", "b.jpg", "c.png"):
            picture(library / n)
        (library / "notes.txt").write_text("not a picture")
        for n in ("one.jpg", "two.jpg"):
            picture(root / "10-October" / n)
        (root / "11-November").mkdir(parents=True)

        view = folder_ui.FolderView(home)

        # 1. the view shows what the wallpaper code would draw from — the same list, no other
        print("\n1. the view shows exactly the pictures the wallpaper would draw from")
        view.show_folder(root / "10-October")
        check("a tile for each picture and no more", len(view.tiles) == 2,
              f"{len(view.tiles)} tiles for 2 pictures")
        check("the tiles are those pictures",
              sorted(t.path.name for t in view.tiles) == ["one.jpg", "two.jpg"])
        check("the count agrees", "2 pictures" in view.count.text(), view.count.text())
        view.show_folder(root / "11-November")
        check("an empty folder says so and offers somewhere to drop pictures",
              not view.tiles and view.empty.isVisibleTo(view)
              and not view.area.isVisibleTo(view) and "empty" in view.count.text(),
              view.count.text())
        view.show_folder(root / "Any")
        check("a folder that doesn't exist yet is made, not an error",
              (root / "Any").is_dir() and not view.tiles)

        # 2. bringing pictures in must copy, never move
        print("\n2. adding pictures copies them — his own copies stay where they are")
        view.show_folder(root / "12-December")
        view.bring_in([library / "a.jpg", library / "b.jpg", library / "notes.txt"])
        check("the pictures arrived", names(root / "12-December") == ["a.jpg", "b.jpg"],
              str(names(root / "12-December")))
        check("the originals are still in his library",
              (library / "a.jpg").exists() and (library / "b.jpg").exists())
        check("a file that isn't a picture is left out",
              not (root / "12-December" / "notes.txt").exists())

        # 3. a name already in use is never written over
        print("\n3. a picture never writes over one that is already there")
        first = (root / "12-December" / "a.jpg").read_bytes()
        picture(library / "a.jpg", colour=(10, 90, 140))       # same name, different picture
        view.bring_in([library / "a.jpg"])
        check("the one already there is untouched",
              (root / "12-December" / "a.jpg").read_bytes() == first)
        check("the new one is kept under a name of its own",
              names(root / "12-December") == ["a (2).jpg", "a.jpg", "b.jpg"],
              str(names(root / "12-December")))
        check("and it really is the new picture",
              (root / "12-December" / "a (2).jpg").read_bytes() != first)

        # 4. moving takes pictures out of one folder and puts them in another
        print("\n4. moving a picture takes it out of one folder and puts it in the other")
        view.show_folder(root / "10-October")
        picture(root / "11-November" / "one.jpg", colour=(20, 120, 60))   # a name clash waiting
        view.chosen = [root / "10-October" / "one.jpg"]
        kept = (root / "11-November" / "one.jpg").read_bytes()
        view.move_to(root / "11-November")
        check("it has left the folder it was in", names(root / "10-October") == ["two.jpg"],
              str(names(root / "10-October")))
        check("it has arrived in the other one",
              names(root / "11-November") == ["one (2).jpg", "one.jpg"],
              str(names(root / "11-November")))
        check("and it did not write over the one already there",
              (root / "11-November" / "one.jpg").read_bytes() == kept)

        # 5. if the wastebasket can't be reached, nothing is deleted
        print("\n5. if the wastebasket can't be reached, nothing is deleted")
        view.show_folder(root / "12-December")
        view.chosen = list(folders.pictures(root / "12-December"))
        before = names(root / "12-December")
        real_run, real_box = folder_ui.subprocess.run, folder_ui.QMessageBox
        said = []

        class Quiet:                      # the warning, without a window to click
            StandardButton = real_box.StandardButton

            @staticmethod
            def warning(*a, **k):
                said.append(a[-1] if a else "")

        def refuses(*a, **k):
            raise OSError(2, "No such file or directory")

        folder_ui.subprocess.run, folder_ui.QMessageBox = refuses, Quiet
        try:
            view.remove_now()
        finally:
            folder_ui.subprocess.run, folder_ui.QMessageBox = real_run, real_box
        check("every picture is still there", names(root / "12-December") == before,
              str(names(root / "12-December")))
        check("and it said so rather than failing quietly", bool(said))

        # 6. thumbnails read the file and never write to it. The big picture matters: a
        #    wallpaper folder is full of 4K photographs, and decoding one of those whole, for
        #    every tile, is the difference between a window that opens and one that hangs.
        print("\n6. thumbnails are read-only, and a 4K picture is decoded small")
        big = root / "Big"
        Image.new("RGB", (3840, 2160), (40, 40, 60)).save(picture(big / "huge.jpg"))
        picture(big / "small.jpg")
        got = {}
        job = folder_ui.Thumbs(folders.pictures(big))
        job.one.connect(lambda i, img: got.__setitem__(i, img))
        stamp = {q.name: (q.stat().st_mtime_ns, q.stat().st_size)
                 for q in folders.pictures(big)}
        job.run()                                  # run it here, not on its own thread
        check("one thumbnail per picture", len(got) == 2, f"{len(got)} for 2")
        check("none of them is bigger than the tile",
              all(i.width() <= folder_ui.TILE_W and i.height() <= folder_ui.THUMB_H
                  for i in got.values()),
              ", ".join(f"{i.width()}x{i.height()}" for i in got.values()))
        huge = got.get(0)
        check("the 4K one was decoded down, not loaded whole",
              huge is not None and huge.width() <= folder_ui.TILE_W,
              f"{huge.width()}x{huge.height()}" if huge is not None else "no thumbnail")
        check("the pictures themselves were not touched",
              stamp == {q.name: (q.stat().st_mtime_ns, q.stat().st_size)
                        for q in folders.pictures(big)})

        # 7. choosing
        print("\n7. choosing pictures, and the buttons that act on them")
        view.show_folder(root / "11-November")
        check("nothing is chosen to begin with, so nothing can be acted on",
              not view.chosen and not view.drop_b.isEnabled() and not view.move_b.isEnabled())
        view.pick(view.tiles[0].path, False)
        check("clicking one chooses it and lights the buttons",
              view.chosen == [view.tiles[0].path] and view.drop_b.isEnabled())
        view.pick(view.tiles[1].path, True)
        check("ctrl-clicking another adds it", len(view.chosen) == 2)
        view.pick(view.tiles[1].path, True)
        check("ctrl-clicking it again takes it back out", len(view.chosen) == 1)
        view.pick(view.tiles[0].path, False)
        check("clicking the only chosen one lets go of it, and the buttons go dark",
              not view.chosen and not view.drop_b.isEnabled())

        if view.job:
            view.job.stop()
        view.deleteLater()
        app.processEvents()

    # The button says "Redraw the wallpaper now" and for a while it did not: it drew a preview
    # into build/work and left the desktop as it was, so pressing it looked like pressing nothing.
    print("\n8. the redraw button must actually redraw the wallpaper")
    from wheel_of_year.app_ui import Render                      # noqa: E402
    real = Render("/tmp/home", "/tmp/home/build/work/app-preview.jpg", set_wallpaper=True).command()
    prev = Render("/tmp/home", "/tmp/home/build/work/app-preview.jpg").command()
    bare = len(real) == 2 and real[1].endswith("wheel-of-the-year.py")
    check("the button runs the bare launcher — the same command the 00:01 timer runs", bare,
          "" if bare else " ".join(real[1:]))
    check("so it cannot say --no-set or divert the picture to a file",
          "--no-set" not in real and "--out" not in real,
          "" if bare else " ".join(real[1:]))
    quiet = "--no-set" in prev and "--out" in prev
    check("a preview still leaves the desktop alone", quiet,
          "" if quiet else " ".join(prev[1:]))

    print()
    if fails:
        print(f"FAILED: {len(fails)} check(s) — " + "; ".join(fails))
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
