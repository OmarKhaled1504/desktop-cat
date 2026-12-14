"""Cut the cats out of assets/spritesheet.webp into the aligned grid assets/cat.png, plus the icon assets/cat.ico.

The cats are unevenly spaced on the sheet, so each one is found by its outline and then
shifted until it overlaps the pose before it; a plain grid crop would make the cat jitter.

Usage: pip install pillow && python tools/extract_frames.py
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageStat

ASSETS = Path(__file__).resolve().parent.parent / "assets"
IDLE, WALK, RUN, SIT, LIE, JUMP, PLAY, STRETCH = range(8)
FRAMES_PER_ROW = [6, 8, 8, 6, 6, 8, 8, 8]
CELL_W, CELL_H = 240, 124
SOLID = 200  # alpha above this is cat; below is halo noise or a soft edge


def find_cats(sheet):
    """(box, image) for every solid blob, without its halo or any neighbour inside its box."""
    alpha = sheet.getchannel("A")
    w, h = sheet.size
    solid = bytearray(alpha.point(lambda a: 255 if a > SOLID else 0).tobytes())
    cats = []
    for start in range(w * h):
        if not solid[start]:
            continue
        solid[start], blob = 0, [start]
        for i in blob:  # grows while we walk it
            y, x = divmod(i, w)
            for ny in range(max(y - 1, 0), min(y + 2, h)):
                for nx in range(max(x - 1, 0), min(x + 2, w)):
                    n = ny * w + nx
                    if solid[n]:
                        solid[n] = 0
                        blob.append(n)
        mask = bytearray(w * h)
        for i in blob:
            mask[i] = 255
        # One pixel wider than the solid part, to keep the soft edge.
        mask = Image.frombytes("L", (w, h), bytes(mask)).filter(ImageFilter.MaxFilter(3))
        box = mask.getbbox()
        cat = sheet.crop(box)
        edge = cat.getchannel("A").point(lambda a: max(0, min(255, (a - 90) * 255 // 150)))
        cat.putalpha(ImageChops.multiply(edge, mask.crop(box)))
        # Blank the colour noise under fully clear pixels; it quadruples the PNG size.
        cat = Image.composite(cat, Image.new("RGBA", cat.size), cat.getchannel("A").point(lambda a: a and 255))
        cats.append((box, cat))
    return cats


def place(cat, x, bottom):
    cell = Image.new("RGBA", (CELL_W, CELL_H))
    cell.paste(cat, (x, bottom - cat.height))
    return cell


def mismatch(a, b):
    back = Image.new("RGBA", a.size, (255, 0, 255, 255))
    a, b = (Image.alpha_composite(back, c).convert("RGB") for c in (a, b))
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).sum)


def best_x(cat, bottom, neighbour):
    return min(range(CELL_W - cat.width + 1), key=lambda x: mismatch(place(cat, x, bottom), neighbour))


def main():
    # Sort by centre, not feet: the jump row mixes airborne and grounded cats.
    cats = sorted(find_cats(Image.open(ASSETS / "spritesheet.webp").convert("RGBA")),
                  key=lambda c: c[0][1] + c[0][3])
    assert len(cats) == sum(FRAMES_PER_ROW), f"expected {sum(FRAMES_PER_ROW)} cats, found {len(cats)}"
    rows = []
    for count in FRAMES_PER_ROW:
        rows.append(sorted(cats[:count], key=lambda c: c[0][0]))
        cats = cats[count:]

    cells = {}

    def align_row(r, neighbour=None):
        ground = max(box[3] for box, _ in rows[r])
        # The app supplies the jump's height itself; other rows keep their drawn lift.
        bottoms = [CELL_H - (0 if r == JUMP else ground - box[3]) for box, _ in rows[r]]
        images = [cat for _, cat in rows[r]]
        xs = []
        for cat, bottom in zip(images, bottoms):
            xs.append(best_x(cat, bottom, neighbour) if neighbour else (CELL_W - cat.width) // 2)
            neighbour = place(cat, xs[-1], bottom)
        if r in (JUMP, PLAY, STRETCH):
            # These end standing, so spread the drift: the cat must finish where it started.
            drift = xs[-1] - best_x(images[-1], bottoms[-1], cells[WALK][0])
            print(f"row {r}: removed {drift}px drift")
            xs = [x - round(drift * i / (len(xs) - 1)) for i, x in enumerate(xs)]
        assert all(0 <= x <= CELL_W - cat.width for x, cat in zip(xs, images)), f"row {r} overflows its cells"
        cells[r] = [place(*c) for c in zip(images, xs, bottoms)]

    align_row(WALK)
    for r in (RUN, SIT, JUMP, PLAY, STRETCH):
        align_row(r, cells[WALK][0])
    align_row(IDLE, cells[SIT][4])
    align_row(LIE, cells[IDLE][0])

    atlas = Image.new("RGBA", (CELL_W * max(FRAMES_PER_ROW), CELL_H * len(rows)))
    for r, row in cells.items():
        for c, cell in enumerate(row):
            atlas.paste(cell, (c * CELL_W, r * CELL_H))
    atlas.save(ASSETS / "cat.png", optimize=True)
    cells[IDLE][0].crop((100, 4, 216, 120)).save(ASSETS / "cat.ico", sizes=[(s, s) for s in (16, 32, 48, 64)])
    print(f"wrote cat.png {atlas.size} and cat.ico")


if __name__ == "__main__":
    main()
