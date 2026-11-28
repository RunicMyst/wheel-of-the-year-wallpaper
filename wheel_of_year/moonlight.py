"""Lighting the moon from where it actually is, rather than picking one of four pictures.

Lives in its own file because both the wheel and the information panel draw a moon, and
wheel.py already imports from compose.py - putting this in either of them would make the two
import each other in a circle.
"""
import math

from PIL import Image, ImageDraw, ImageOps


def brightness(im, f):
    """Scale an RGBA image's colour (not its transparency) by f."""
    r, g, b, a = im.split()
    r, g, b = (c.point(lambda v: min(255, int(v * f))) for c in (r, g, b))
    return Image.merge("RGBA", (r, g, b, a))


def lit_mask(size, elong, south=False, supersample=8):
    """White where the sun lights the moon's disc, black where it does not.

    The terminator is the edge of a ball seen side-on, so it is half an ellipse rather than a
    straight line: at each row of the disc the lit part begins at cos(elongation) times the
    half-width of that row. That gives a straight edge at the quarters and a thin crescent near
    new and full, which is what the moon actually does. South of the equator the moon is seen
    upside down, so the whole thing is mirrored.

    Drawn big and shrunk down, which is what softens the terminator; at 86 px a hard edge shows
    its stair-steps. `size` is a (width, height) pair, because several of the moon pictures are
    not perfectly square and the mask has to match its picture exactly.
    """
    W, H = (size, size) if isinstance(size, int) else size
    m = Image.new("L", (W * supersample, H * supersample), 0)
    dr = ImageDraw.Draw(m)
    a, b = W * supersample / 2.0, H * supersample / 2.0
    c = math.cos(math.radians(elong))
    waxing = elong < 180
    for iy in range(m.height):
        y = (iy + 0.5 - b) / b
        # Only the terminator is worked out here. The lit side then runs off the edge of the
        # picture, so the moon's rim is whatever the picture's own transparency says it is
        # rather than a circle we assumed. On the moons we ship this makes no visible
        # difference - it is belt and braces for art that is not perfectly round.
        w = a * math.sqrt(1 - y * y) if abs(y) < 1 else 0.0
        xt = c * w                                # where the terminator crosses this row
        lo, hi = (xt, a) if waxing else (-a, -xt)
        if hi > lo:
            dr.line([(a + lo, iy), (a + hi, iy)], fill=255)
    m = m.resize((W, H), Image.LANCZOS)
    return ImageOps.mirror(m) if south else m


def phase_moon(full_im, elong, lift, shadow, south=False):
    """Today's moon lit from its real position, instead of one of the four stock photos.

    Built from the full-moon picture because the moon always turns the same face to us: a real
    crescent shows the same craters as the full moon, just mostly unlit. The dark part is dimmed
    rather than cut away, so the whole disc stays faintly visible, the way earthshine looks.
    """
    im = Image.composite(brightness(full_im, lift), brightness(full_im, shadow),
                         lit_mask(full_im.size, elong, south))
    im.putalpha(full_im.getchannel("A"))
    return im
