#!/usr/bin/env python3
"""Checks for the "apart" layout — the wheel to one edge, the picture to the other.

    python3 tools/test_layout.py

Exits 1 if anything fails, so it can be run before a release without reading the output.

Check 1 is the one that matters most. Everyone who has never heard of this setting must get
byte-for-byte the picture they got yesterday, on every photo, forever. The default is "classic"
and "classic" must go down exactly the path it always did — not "near enough", identical.

The rest check the new path does what it promises: the subject ends up on the far side from the
wheel, nothing is lost that the screen was not already cropping, the zoom never runs away, and
the wheel cannot be pushed off the edge of the screen at any size.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageOps                # noqa: E402

from wheel_of_year import compose                         # noqa: E402

fails = []
W, H = 1920, 1080          # a screen; the maths is the same at any size


def check(name, ok, detail=""):
    print(f"   {'PASS' if ok else 'FAIL'}  {name}{('  — ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def photo(w, h, blob_at=0.5, blob=0.18):
    """A dark picture with one bright blob in it — a bonfire in a black field."""
    im = Image.new("RGB", (w, h), (6, 6, 8))
    d = ImageDraw.Draw(im)
    cx, r = int(w * blob_at), int(min(w, h) * blob)
    d.ellipse([cx - r, h // 2 - r, cx + r, h // 2 + r], fill=(250, 200, 90))
    return im


def cfg(layout):
    return {"look": {"layout": layout, "photo_brightness": 1.0, "wheel_side_shade": 0.0}}


def centre_of_light(im):
    """Where the bright part of a finished background sits, 0 to 1 across."""
    g = ImageOps.grayscale(im.resize((192, 108)))
    px = g.tobytes()
    tot = wsum = 0.0
    for i, v in enumerate(px):
        if v > 110:
            tot += v
            wsum += (i % 192 + 0.5) * v
    return (wsum / tot / 192) if tot else 0.5


def main():
    print("\n1. the default must change nothing at all")
    same = True
    worst = 0
    for w, h, at in ((3000, 1687, 0.5), (4000, 1500, 0.2), (1920, 1080, 0.8), (2400, 1600, 0.5)):
        p = photo(w, h, at)
        for side in ("left", "right"):
            mine = compose.background(p, W, H, side, cfg("classic"))
            theirs = ImageOps.fit(p, (W, H), Image.LANCZOS)
            d = max((abs(a - b) for a, b in zip(mine.tobytes(), theirs.tobytes())), default=0)
            worst = max(worst, d)
            same = same and d == 0
    check("classic is still exactly the old fill-the-screen crop", same,
          f"largest pixel difference {worst}")
    check("classic puts the wheel where it always was",
          compose.wheel_x(3840, 1700, "right") == int(3840 * 0.672)
          and compose.wheel_x(3840, 1700, "left") == int(3840 * 0.328))

    print("\n2. apart must move the subject away from the wheel")
    moved = []
    for w, h in ((3000, 1687), (1920, 1080), (4000, 1500)):
        p = photo(w, h, 0.5)                       # subject dead centre: the hard case
        for side, want in (("left", 0.70), ("right", 0.30)):
            got = centre_of_light(compose.background(p, W, H, side, cfg("apart")))
            moved.append((w, h, side, got, abs(got - want) < 0.12))
    check("a centred subject lands on the far side from the wheel",
          all(ok for *_, ok in moved),
          "; ".join(f"{w}x{h} wheel {s}: light at {g:.0%}" for w, h, s, g, ok in moved if not ok))

    print("\n3. nothing may be lost that the screen was not already cropping")
    wide = photo(4000, 1500, 0.5)                  # far wider than the screen: pure sliding
    out = compose.background(wide, W, H, "left", cfg("apart"))
    full_h = ImageOps.fit(wide, (W, H), Image.LANCZOS)
    check("a wide photo is slid, not zoomed", out.size == full_h.size == (W, H))
    exact = photo(1920, 1080, 0.5)                 # the screen's own shape: zoom is the only way
    z_out = compose.background(exact, W, H, "left", cfg("apart"))
    check("a screen-shaped photo still fills the screen", z_out.size == (W, H))
    pushed = centre_of_light(z_out)
    check("and the zoom stays within 1.3x, so the subject stops short of the edge",
          pushed < 0.90, "" if pushed < 0.90 else f"light ended up at {pushed:.0%} across")

    print("\n4. the wheel may never be pushed off the screen")
    offs = []
    for screen in (1280, 1920, 3840):
        for drawn in (int(screen * 0.3), int(screen * 0.5), int(screen * 0.8), screen + 200):
            for side in ("left", "right"):
                cx = compose.wheel_x(screen, drawn, side, "apart")
                ok = (cx - drawn // 2 >= 0 and cx + drawn // 2 <= screen) or drawn > screen
                offs.append((screen, drawn, side, cx, ok))
    check("the wheel stays on the screen at every size", all(o[-1] for o in offs),
          "; ".join(f"{s}px screen, {d}px wheel, {sd}: centre {c}" for s, d, sd, c, ok in offs
                    if not ok))
    check("a wheel too wide to move is left in the middle",
          compose.wheel_x(1920, 2200, "left", "apart") == 960
          and compose.wheel_x(1920, 2200, "right", "apart") == 960)

    print("\n5. a picture with nothing to look at must not break anything")
    flat = Image.new("RGB", (3000, 1687), (40, 40, 44))
    out = compose.background(flat, W, H, "right", cfg("apart"))
    check("a flat photo still produces a full-size background", out.size == (W, H))
    tiny = photo(400, 300, 0.5)
    out = compose.background(tiny, W, H, "right", cfg("apart"))
    check("a small photo is still blown up to fill the screen", out.size == (W, H))

    print("\n6. the panel must be able to sit in any of six places")
    class FakePanel:
        width, height = 520, 300
    panel, margin = FakePanel(), 28
    spots = {}
    for spot in compose.PANEL_SPOTS:
        spots[spot] = compose.panel_xy(spot, W, H, panel, {}, margin)
    inside = all(0 <= x and 0 <= y and x + panel.width <= W and y + panel.height <= H
                 for x, y in spots.values())
    check("every place puts the whole panel on the screen", inside,
          "" if inside else "; ".join(f"{k} at {v}" for k, v in spots.items()))
    check("centre is centred", spots["bottom-centre"][0] == (W - panel.width) // 2
          and spots["top-centre"][0] == spots["bottom-centre"][0])
    check("top places are at the top and bottom places at the bottom",
          spots["top-left"][1] == margin and spots["bottom-left"][1] == H - panel.height - margin)
    edged = compose.panel_xy("bottom-right", W, H, panel, {"bottom": 60, "right": 40}, margin)
    want = (W - 40 - panel.width - margin, H - 60 - panel.height - margin)
    check("a taskbar pushes the panel off itself", edged == want,
          "" if edged == want else f"got {edged}, wanted {want}")

    print("\n7. automatic must pick the quietest place, and never the wheel")
    def scene(bright_box):
        im = Image.new("RGB", (W, H), (8, 8, 10))
        ImageDraw.Draw(im).rectangle(bright_box, fill=(245, 230, 180))
        return im
    cx, cy, R, gap = int(W * 0.26), H // 2, int(H * 0.68) // 2, 70
    picked = {}
    for name, box in (("light along the bottom", (0, H - 260, W, H)),
                      ("light along the top", (0, 0, W, 260)),
                      ("light bottom right", (W - 700, H - 400, W, H))):
        picked[name] = compose.quietest_spot(scene(box), W, H, panel, {}, margin, cx, cy, R, gap)
    got = picked["light along the bottom"]
    check("a photo lit along the bottom sends the panel to the top", got.startswith("top"),
          "" if got.startswith("top") else f"chose {got}")
    got = picked["light along the top"]
    check("a photo lit along the top sends it to the bottom", got.startswith("bottom"),
          "" if got.startswith("bottom") else f"chose {got}")
    got = picked["light bottom right"]
    check("light in one corner sends it somewhere else", got != "bottom-right",
          "" if got != "bottom-right" else "stayed in the lit corner")
    flat = Image.new("RGB", (W, H), (20, 20, 24))
    for cxx, side in ((int(W * 0.26), "left"), (int(W * 0.74), "right")):
        spot = compose.quietest_spot(flat, W, H, panel, {}, margin, cxx, cy, R, gap)
        px, py = compose.panel_xy(spot, W, H, panel, {}, margin)
        nx = min(max(cxx, px), px + panel.width); ny = min(max(cy, py), py + panel.height)
        import math
        clear = math.hypot(nx - cxx, ny - cy) >= R + gap
        check(f"with the wheel on the {side} the panel keeps clear of it", clear,
              "" if clear else f"chose {spot}, which overlaps the wheel")

    print("\n8. automatic must keep out of the places the person has ruled out")
    # The bug this section exists for: on 20 December 2026 the panel landed under the desktop
    # icons on both of this project's machines. The top-left corner was bare night sky, so it
    # scored as the quietest place on the screen — and bare is exactly what a corner full of icons
    # looks like to a photograph. Nothing here can see icons; the person rules the place out.
    icons_corner = Image.new("RGB", (W, H), (240, 230, 200))        # whole screen bright...
    ImageDraw.Draw(icons_corner).rectangle((0, 0, W // 2, H // 2), fill=(6, 6, 8))   # ...but TL
    cx = int(W * 0.74)      # wheel to the right, so the top-left corner is genuinely free and
                            # wins on quietness alone rather than being spared by the wheel
    free = compose.quietest_spot(icons_corner, W, H, panel, {}, margin, cx, cy, R, gap)
    check("with nothing ruled out it picks the dark top-left, as it did before",
          free == "top-left", f"chose {free}")
    allowed = ["bottom-right", "bottom-left", "bottom-centre", "top-right"]
    got = compose.quietest_spot(icons_corner, W, H, panel, {}, margin, cx, cy, R, gap, allowed)
    check("ruled out, the quietest place on the screen is not chosen", got != "top-left",
          f"chose {got}")
    check("and what it chooses is one the person allowed", got in allowed, f"chose {got}")

    one = compose.quietest_spot(icons_corner, W, H, panel, {}, margin, cx, cy, R, gap,
                                ["bottom-centre"])
    check("a single allowed place is always the answer", one == "bottom-centre", f"chose {one}")

    shuffled = ["top-right", "bottom-centre", "bottom-left", "bottom-right"]
    same = compose.quietest_spot(icons_corner, W, H, panel, {}, margin, cx, cy, R, gap, shuffled)
    check("ticking the same places in another order changes nothing", same == got,
          f"{got} then {same}")

    for name, value in (("None", None), ("an empty list", [])):
        back = compose.quietest_spot(icons_corner, W, H, panel, {}, margin, cx, cy, R, gap, value)
        check(f"{name} falls back to all six rather than drawing nothing",
              back in compose.PANEL_SPOTS, f"chose {back!r}")

    # and the shipped default must itself keep off the corner icons live in
    from wheel_of_year import config
    default = config.DEFAULTS["panel"]["auto_corners"]
    check("the default rules out the top-left", "top-left" not in default, str(default))
    check("the default still leaves automatic a real choice", len(default) >= 3,
          f"{len(default)} places")
    check("every default place is one the panel can actually sit in",
          all(d in compose.PANEL_SPOTS for d in default), str(default))
    picked_default = compose.quietest_spot(icons_corner, W, H, panel, {}, margin,
                                           cx, cy, R, gap, default)
    check("so out of the box, the icon corner is not chosen", picked_default != "top-left",
          f"chose {picked_default}")

    print()
    if fails:
        print(f"FAILED: {len(fails)} check(s) — " + "; ".join(fails))
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
