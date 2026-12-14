"""Desktop Cat: run this file to let the cat out. Right-click the cat to make it sleep or to exit."""
import ctypes
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    # There is no console to print to, so say it in a window.
    ctypes.windll.user32.MessageBoxW(None, "Desktop Cat needs Pillow. Install it with:\n\npython -m pip install pillow",
                                     "Desktop Cat", 0x10)
    sys.exit(1)

import overlay
from cat import Cat, Pose, Screen

FADE_SECONDS, TURN_SECONDS = 0.05, 0.12
FAST = {Pose.WALK, Pose.RUN, Pose.JUMP, Pose.PLAY}  # blending these would leave ghosts


class Painter:
    """Turns the cat's pose into pixels, softening pose changes and turns."""

    def __init__(self, scale):
        sheet = Image.open(Path(__file__).parent / "assets" / "cat.png").convert("RGBA")
        width, height = sheet.width // 8, sheet.height // len(Pose)
        self.size = round(width * scale), round(height * scale)
        self._frames = {}
        for pose in Pose:
            for frame in range(8):
                cell = sheet.crop((frame * width, pose * height, (frame + 1) * width, (pose + 1) * height))
                red, green, blue, alpha = cell.convert("RGBa").resize(self.size, Image.LANCZOS).split()
                # Premultiplied and blue first, the way Windows wants it.
                self._frames[pose, frame] = Image.merge("RGBA", (blue, green, red, alpha))
        self._old = self._new = None
        self._fade = 1  # 0 shows the old frame, 1 the new one
        self._turn = 1  # 1 faces right, -1 left
        self._painted = None

    def paint(self, cat, seconds):
        """The pixels to show, or None if nothing changed."""
        frame = self._frames[cat.pose, cat.frame]
        if frame is not self._new:
            self._old, self._new = self._new, frame
            self._fade = 1 if cat.pose in FAST or self._old is None else 0
        self._fade = min(1, self._fade + seconds / FADE_SECONDS)
        turn = 2 * seconds / TURN_SECONDS
        self._turn = max(-1, self._turn - turn) if cat.facing_left else min(1, self._turn + turn)

        look = id(frame), self._fade, self._turn
        if look == self._painted:
            return None
        self._painted = look

        picture = frame if self._fade == 1 else Image.blend(self._old, frame, self._fade)
        if self._turn < 0:
            picture = picture.transpose(Image.FLIP_LEFT_RIGHT)
        if abs(self._turn) < 1:
            narrow = picture.resize((max(1, round(self.size[0] * abs(self._turn))), self.size[1]))
            picture = Image.new("RGBA", self.size)
            picture.paste(narrow, ((self.size[0] - narrow.width) // 2, 0))
        return picture.tobytes()


def main():
    scale = overlay.scale()
    cat, painter = Cat(), Painter(scale)
    width, height = painter.size

    def tick(seconds):
        seconds = min(seconds, 0.1)  # don't teleport after the PC sleeps or the menu was open
        cat.update(seconds, Screen(*(edge / scale for edge in overlay.desktop())),
                   tuple(c / scale for c in overlay.cursor()))
        pixels = painter.paint(cat, seconds)
        if pixels:
            window.draw(pixels)
        window.move(cat.x * scale - width / 2, cat.y * scale - height)

    window = overlay.Overlay("Desktop Cat", width, height, on_click=cat.click, menu={
        "Sleep on the taskbar": cat.sleep,
        "Exit": lambda: window.close(),
    })
    window.run(tick)


if __name__ == "__main__":
    main()
