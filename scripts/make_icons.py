"""Generate PWA icons for the WCRF recipe app.

Produces, in static/icons/:
  icon-192.png, icon-512.png  (rounded brand tile, transparent corners)
  icon-maskable-512.png       (full-bleed so the OS can mask it to any shape)

Design: a burgundy (#7a1f2b) tile with a white soup-bowl and a green sprout,
evoking healthy cooking. No font dependency — pure vector primitives.
"""

import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(__file__)
OUT = os.path.normpath(os.path.join(HERE, "..", "static", "icons"))

BRAND = (122, 31, 43, 255)      # #7a1f2b
WHITE = (255, 255, 255, 255)
LEAF = (124, 178, 96, 255)      # fresh green
LEAF_DARK = (96, 148, 74, 255)


def sprout(size, w):
    """A small two-leaf sprout on a transparent layer, centered at (size/2, size/2)."""
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx = cy = size / 2
    # stem
    d.line([cx, cy + size * 0.30, cx, cy - size * 0.10], fill=LEAF_DARK, width=max(2, w))
    # left leaf: ellipse tilted ~ -35deg
    leaf = int(size * 0.34)
    for (angle, flip) in ((-35, 0), (35, 1)):
        ll = Image.new("RGBA", (leaf, leaf), (0, 0, 0, 0))
        ld = ImageDraw.Draw(ll)
        ld.ellipse([0, 0, leaf - 1, leaf - 1], fill=LEAF)
        ll = ll.rotate(angle * (-1 if flip else 1), resample=Image.BICUBIC)
        # place leaf so its base sits near the stem top
        lx = int(cx - leaf / 2)
        ly = int(cy - leaf * 0.75)
        layer.paste(ll, (lx, ly), ll)
    return layer


def make_icon(size, maskable=False):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    if maskable:
        # Full bleed: the OS masks to a circle/squircle, so keep content in the safe zone.
        d.rectangle([0, 0, size, size], fill=BRAND)
        content_scale = 0.70
    else:
        radius = int(size * 0.22)
        d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=BRAND)
        content_scale = 0.92

    cx = cy = size / 2
    s = content_scale

    # Soup bowl: a white half-circle sitting on a flat base line.
    bowl_r = size * 0.30 * s
    base_y = cy + size * 0.14 * s
    # bowl body (lower half of a circle)
    d.pieslice(
        [cx - bowl_r, base_y - bowl_r, cx + bowl_r, base_y + bowl_r],
        start=0, end=180, fill=WHITE,
    )
    # rim (a thin white ellipse on top of the bowl opening)
    rim_h = max(2, int(size * 0.028))
    d.ellipse(
        [cx - bowl_r - rim_h, base_y - rim_h, cx + bowl_r + rim_h, base_y + rim_h],
        fill=WHITE,
    )
    # little steam arcs rising from the bowl
    for dx in (-bowl_r * 0.35, 0, bowl_r * 0.35):
        top = base_y - bowl_r * 0.9
        d.arc(
            [cx + dx - bowl_r * 0.16, top - bowl_r * 0.5, cx + dx + bowl_r * 0.16, top + bowl_r * 0.5],
            start=200, end=340, fill=WHITE, width=max(2, int(size * 0.018)),
        )

    # green sprout rising from the bowl
    sprout_size = int(size * 0.42 * s)
    spr = sprout(sprout_size, max(2, int(size * 0.022)))
    img.paste(spr, (int(cx - sprout_size / 2), int(cy - sprout_size * 0.55)), spr)

    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, size, maskable in (
        ("icon-192.png", 192, False),
        ("icon-512.png", 512, False),
        ("icon-maskable-512.png", 512, True),
    ):
        img = make_icon(size, maskable=maskable)
        img.save(os.path.join(OUT, name))
        print(f"wrote {name} ({size}x{size}, maskable={maskable})")


if __name__ == "__main__":
    main()
