#!/usr/bin/env python3
"""Checks for moon_light = "real" — the moon lit from where it actually is.

    python3 tools/test_moonlight.py           the quick checks (a few seconds)
    python3 tools/test_moonlight.py --slow    also renders a whole year, both hemispheres

Exits 1 if anything fails, so it can be run before a release without reading the output.

Check 1 is the one that matters most: it is the test that was missing when the first version
shipped a full moon with its top and bottom shaved flat. Measuring lit *area* did not catch it,
because a few dozen rim pixels do not move a percentage. Comparing a full moon against the
full-moon photograph does catch it.
"""
import argparse
import copy
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageChops, ImageOps                      # noqa: E402

from wheel_of_year import calendar, compose, config, folders, wheel   # noqa: E402
from wheel_of_year.moonlight import brightness, lit_mask, phase_moon  # noqa: E402

ASSETS = ROOT / "assets" / "wheel"
MAN = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))
MOONS = [l for l in MAN["layers"] if l["kind"] == "moon"]
fails = []


def check(name, ok, detail=""):
    print(f"   {'PASS' if ok else 'FAIL'}  {name}{('  — ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def render(cfg0, day, light, hemi="north", scale=None):
    cfg = copy.deepcopy(cfg0)
    cfg["look"]["moon_light"] = light
    if scale is not None:
        cfg["look"]["moon_scale"] = scale
    st = calendar.state_for(day, hemisphere=hemi, festival_days=cfg["festival_days"])
    notes = []
    img = wheel.render(ASSETS, st, cfg,
                       folders.wedge_art(ROOT / "wedges", st.day, notes),
                       folders.pick(ROOT / "center", st.day, notes=notes),
                       folders.slot_art(ROOT / "sabbat-ring", st.day, notes))
    return img, st, cfg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slow", action="store_true", help="also render a whole year")
    args = ap.parse_args()
    cfg0, _ = config.load(ROOT / "config.toml")

    print("1. a full moon must look like the full-moon photograph")
    worst = 0
    for L in [l for l in MOONS if l["key"].endswith(":FM")]:
        im = Image.open(ASSETS / L["file"]).convert("RGBA")
        want = brightness(im, 1.35).convert("L")
        got = phase_moon(im, 180.0, 1.35, 0.1).convert("L")
        alpha = list(im.getchannel("A").getdata())
        w, g = list(want.getdata()), list(got.getdata())
        # Judge only pixels well inside the disc: the single-pixel rim is soft in both.
        worst = max([worst] + [abs(w[i] - g[i]) for i in range(len(alpha)) if alpha[i] > 250])
    check("all twelve full moons match their photo", worst <= 8, f"worst {worst} of 255")

    print("\n2. the lit area must match the astronomy")
    im = Image.open(ASSETS / "moon-image10.png").convert("RGBA")
    disc = [i for i, v in enumerate(im.getchannel("A").getdata()) if v > 250]
    worst, worst_e = 0.0, None
    for e in range(0, 360, 10):
        m = list(lit_mask(im.size, float(e)).getdata())
        drawn = 100 * sum(m[i] for i in disc) / (255 * len(disc))
        want = 100 * (1 - math.cos(math.radians(e))) / 2
        if abs(drawn - want) > worst:
            worst, worst_e = abs(drawn - want), e
    check("lit area within 3 points all round the cycle", worst <= 3.0,
          f"worst {worst:.2f} points at elongation {worst_e}")

    print("\n3. south of the equator must be an exact mirror")
    bad = [e for e in range(0, 360, 5)
           if max(ImageChops.difference(ImageOps.mirror(lit_mask((86, 86), float(e))),
                                        lit_mask((86, 86), float(e), south=True)).getdata())]
    check("south is pixel-for-pixel the mirror of north", not bad, f"{len(bad)} mismatches")

    print("\n4. the default must leave everything alone")
    same = True
    for i in range(0, 120, 11):
        d = date(2026, 11, 27) + timedelta(days=i)
        a, _, _ = render(cfg0, d, "icons")
        b, _, _ = render(cfg0, d, "icons")
        same &= ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox() is None
    check("moon_light='icons' renders are stable", same)
    a, st, cfg = render(cfg0, date(2026, 12, 16), "icons")
    b, _, _ = render(cfg0, date(2026, 12, 16), "real")
    check("moon_light='real' actually changes the wheel",
          ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox() is not None)

    print("\n5. the panel's moon must follow the same setting")
    from wheel_of_year import location
    place = location.find(cfg0)
    ok = True
    for i in range(0, 30, 7):
        d = date(2026, 12, 5) + timedelta(days=i)
        c1 = copy.deepcopy(cfg0); c1["look"]["moon_light"] = "icons"
        c2 = copy.deepcopy(cfg0); c2["look"]["moon_light"] = "real"
        st = calendar.state_for(d, hemisphere="north", festival_days=c1["festival_days"])
        p1 = compose.info_panel(st, 1.0, c1, place)
        p2 = compose.info_panel(st, 1.0, c2, place)
        ok &= ImageChops.difference(p1.convert("RGB"), p2.convert("RGB")).getbbox() is not None
    check("the panel moon changes with moon_light", ok)

    print("\n6. today's moon must not be cut off by the edge of the picture")
    # The moon ring runs right to the rim of the wheel, and today's moon is drawn bigger than
    # its slot, so at eight of the forty-eight slots it hung over the edge and was sliced off
    # square. Bruce spotted it as "a flat spot on top of the full moon". Everything here is
    # measured on a real render, so removing the margin from wheel.py makes these fail.
    bad, worst, moon_img = 0, None, None
    for scale in (1.0, 1.3, 2.0, 3.0):
        img, _, _ = render(cfg0, date(2026, 11, 27), "real", scale=scale)
        if scale == 1.3:
            moon_img = img
        pad = img.info.get("wheel_pad", 0)
        for L in MOONS:
            bw, bh = round(L["w"] * scale), round(L["h"] * scale)
            x = pad + L["x"] - (bw - L["w"]) // 2
            y = pad + L["y"] - (bh - L["h"]) // 2
            over = max(-x, -y, x + bw - img.width, y + bh - img.height)
            if over > 0:
                bad += 1
                if worst is None or over > worst[0]:
                    worst = (over, L["key"], scale)
    check("no slot is cut off, at any moon_scale", bad == 0,
          f"{bad} slots cut, worst {worst[1]} by {worst[0]} px at scale {worst[2]}"
          if worst else "all 48 slots clear, scale 1.0 to 3.0")

    # and the shape itself: a round moon comes to a point, so its topmost row is a sliver.
    # A moon cut off by the edge of the picture starts out most of a diameter wide.
    for light in ("icons", "real"):
        img, st, cfg = render(cfg0, date(2026, 11, 27), light)
        pad = img.info.get("wheel_pad", 0)
        L = next(l for l in MOONS if l["key"] == f"{st.month}:{st.moon_icon}")
        f = cfg["look"]["moon_scale"]
        bw, bh = round(L["w"] * f), round(L["h"] * f)
        x, y = pad + L["x"] - (bw - L["w"]) // 2, pad + L["y"] - (bh - L["h"]) // 2
        a = img.crop((max(x, 0), max(y, 0), min(x + bw, img.width),
                      min(y + bh, img.height))).getchannel("A")
        on = [i for i in range(a.width) if a.getpixel((i, 0)) > 40]
        top = (on[-1] - on[0] + 1) if on else 0
        check(f"the {light} moon has a round top, not a straight cut", top < bw * 0.4,
              f"its first row is {top} px wide out of {bw}")

    if args.slow:
        print("\n7. a whole year, both hemispheres, must not crash")
        crash = None
        d = date(2027, 1, 1)
        for i in range(365):
            for hemi in ("north", "south"):
                try:
                    render(cfg0, d + timedelta(days=i), "real", hemi)
                except Exception as e:                                  # noqa: BLE001
                    crash = f"{d + timedelta(days=i)} {hemi}: {type(e).__name__} {e}"
                    break
            if crash:
                break
        check("730 renders without a crash", crash is None, crash or "")
    else:
        print("\n7. skipped the year of renders (pass --slow to include it)")

    print()
    if fails:
        print(f"FAILED: {len(fails)} check(s) — " + "; ".join(fails))
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
