"""Renders the screenshots and GIFs used in the README into docs/images.

The island is painted off screen and composed over a generated wallpaper, so nothing
from the real desktop (other windows, the track you are playing) ends up in the images.

    .venv\\Scripts\\python -m pip install pillow     (only needed for this script)
    .venv\\Scripts\\python tools\\render_readme_media.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PIL import Image
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient
from PySide6.QtWidgets import QApplication

from core import adhkar, verses
from island import theme
from island.app import build_tray, make_app_icon
from island.services.media_session import MediaState
from island.services.scheduler import ReminderScheduler, ayah_reminder, dhikr_reminder
from island.window import CLOSE_DELAY_S, CLOSE_MS, OPEN_DWELL_S, OPEN_MS, REMINDER_MS, IslandWindow

OUT = os.path.join(ROOT, "docs", "images")
FRAME_MS = 30                 # GIF frame time
STAGE_W = 780                 # logical width of every image
ISLAND_Y = 12                 # gap between the top of the image and the island's canvas
AYAH_NUMBER = 1735            # Ar-Ra'd 13:28, counted from the start of the Quran
DHIKR_ID = "me-27"


def wallpaper(width, height, ratio):
    """An abstract desktop background, painted once at the tallest size and cropped per image."""
    image = QImage(int(width * ratio), int(height * ratio), QImage.Format.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(ratio)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    base = QLinearGradient(0, 0, width, height)
    base.setColorAt(0.0, QColor(24, 44, 78))
    base.setColorAt(0.55, QColor(46, 88, 122))
    base.setColorAt(1.0, QColor(214, 148, 112))
    painter.fillRect(QRectF(0, 0, width, height), base)
    for cx, cy, radius, colour in ((0.16, 0.10, 0.50, QColor(120, 92, 214, 150)),
                                   (0.88, 0.22, 0.46, QColor(64, 190, 196, 130)),
                                   (0.62, 0.95, 0.60, QColor(250, 176, 104, 150)),
                                   (0.05, 0.92, 0.42, QColor(40, 70, 150, 140))):
        glow = QRadialGradient(QPointF(width * cx, height * cy), width * radius)
        glow.setColorAt(0.0, colour)
        glow.setColorAt(1.0, QColor(colour.red(), colour.green(), colour.blue(), 0))
        painter.fillRect(QRectF(0, 0, width, height), glow)
    painter.end()
    return image


def cover_art():
    """PNG bytes for the demo track's cover."""
    image = QImage(160, 160, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    shade = QLinearGradient(0, 0, 160, 160)
    shade.setColorAt(0.0, QColor(22, 78, 99))
    shade.setColorAt(1.0, QColor(13, 20, 43))
    painter.fillRect(image.rect(), shade)
    painter.setPen(QPen(QColor(244, 201, 122), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    for index, height in enumerate((34, 70, 96, 58, 82, 40)):
        x = 35 + index * 18
        painter.drawLine(QPointF(x, 80 - height / 2), QPointF(x, 80 + height / 2))
    painter.end()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(data)


def cursor_arrow(painter, x, y):
    shape = QPolygonF([QPointF(0, 0), QPointF(0, 17), QPointF(4.4, 13.2), QPointF(7.6, 20.2),
                       QPointF(10.4, 19), QPointF(7.3, 12.2), QPointF(12.6, 12.2)])
    path = QPainterPath()
    path.addPolygon(shape)
    path.closeSubpath()
    painter.save()
    painter.translate(x, y)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(20, 20, 20), 1.2))
    painter.setBrush(QColor(255, 255, 255))
    painter.drawPath(path)
    painter.restore()


class Stage:
    def __init__(self):
        config = verses.load_config()
        config.update(hide_in_fullscreen=False, glass_blur=False, keep_reminders_open=True)
        self.config = config
        self.window = IslandWindow(config)
        for timer in (self.window._hover_timer, self.window._fullscreen_timer, self.window._clock_timer):
            timer.stop()
        self.window.set_media_state(MediaState(
            available=True, playing=True, title="Night Drive", artist="Demo track", can_toggle=True,
            can_next=True, can_previous=True, position=74, duration=212, thumbnail=cover_art()))
        self.window.set_volume(0.62, False)
        self.ratio = self.window.devicePixelRatioF()
        self.x_offset = (STAGE_W - theme.CANVAS_W) // 2
        self.background = wallpaper(STAGE_W, ISLAND_Y + theme.CANVAS_H + 40, self.ratio)
        self._bar_ticks = 0

    # ---- driving the island without a running event loop
    def go(self, state, reminder=None):
        if reminder is not None:
            self.window._present(reminder)
            self.window._reminder_timer.stop()
        else:
            self.window._current = None
            self.window._go(state)
        self.window._frame_timer.stop()

    def settle(self):
        self.window._on_animation_step(1.0)
        self.window._on_animation_finished()

    def island_bottom(self, state):
        return ISLAND_Y + theme.TOP_MARGIN + self.window._target_shape(state)[1]

    # ---- images
    def frame(self, height, cursor=None):
        image = QImage(int(STAGE_W * self.ratio), int(height * self.ratio), QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(self.ratio)
        painter = QPainter(image)
        painter.drawImage(QPoint(0, 0), self.background)
        painter.drawPixmap(QPoint(self.x_offset, ISLAND_Y), self.window.grab())
        if cursor is not None:
            cursor_arrow(painter, *cursor)
        painter.end()
        image = image.convertToFormat(QImage.Format.Format_RGBA8888)
        return Image.frombuffer("RGBA", (image.width(), image.height()), bytes(image.constBits()), "raw", "RGBA",
                                image.bytesPerLine(), 1).convert("RGB")

    def still(self, name, height):
        path = os.path.join(OUT, name)
        self.frame(height).save(path, optimize=True)
        print(f"{name:14s} {os.path.getsize(path) / 1024:7.0f} KB")

    def animate(self, frames, height, seconds, cursor=None):
        """Append the frames of the animation that go() has just prepared."""
        count = max(int(round(seconds * 1000 / FRAME_MS)), 1)
        for index in range(1, count + 1):
            self.window._on_animation_step(index / count)
            if index == count:
                self.window._on_animation_finished()
            self.tick_equalizer()
            frames.append(self.frame(height, cursor(index / count) if cursor else None))

    def hold(self, frames, height, seconds, cursor=None):
        count = max(int(round(seconds * 1000 / FRAME_MS)), 1)
        for index in range(1, count + 1):
            self.tick_equalizer()
            frames.append(self.frame(height, cursor(index / count) if cursor else None))

    def tick_equalizer(self):
        self._bar_ticks += 1
        if self._bar_ticks % 3 == 0:
            self.window.pill._animate_bars()


def save_gif(name, frames):
    # One palette for the whole clip, so colours do not flicker. It is built mostly from the
    # island itself: the wallpaper is a smooth gradient that would otherwise use up the palette
    # and leave nothing for the gold and blue accents. Dithering takes care of the gradient.
    scale = STAGE_W / frames[0].width      # GIFs at 1x: a third of the file size of the full-resolution frames
    frames = [frame.resize((STAGE_W, round(frame.height * scale)), Image.Resampling.LANCZOS) for frame in frames]
    samples = frames[::max(len(frames) // 10, 1)][:10]
    width, height = samples[0].size
    island = (int(width * 0.06), 0, int(width * 0.94), height)
    crops = [sample.crop(island) for sample in samples]
    small = samples[0].resize((width // 4, height // 4))
    strip = Image.new("RGB", (crops[0].width, crops[0].height * len(crops) + small.height))
    for index, crop in enumerate(crops):
        strip.paste(crop, (0, index * crop.height))
    strip.paste(small, (0, crops[0].height * len(crops)))
    palette = strip.quantize(colors=255, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
    converted = [frame.quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG) for frame in frames]
    path = os.path.join(OUT, name)
    converted[0].save(path, save_all=True, append_images=converted[1:], duration=FRAME_MS, loop=0, optimize=False)
    print(f"{name:14s} {os.path.getsize(path) / 1024:7.0f} KB  {len(frames)} frames")


def load_reminders():
    verse = verses.fetch_ayah_online(AYAH_NUMBER, "en.sahih") or verses.fetch_ayah_offline(AYAH_NUMBER - 1)
    item = next(item for item in adhkar.load_adhkar() if item["id"] == DHIKR_ID)
    label_ar, label_en = adhkar.LABELS["morning"]
    return ayah_reminder(verse), dhikr_reminder(dict(item, label_ar=label_ar, label_en=label_en))


def main():
    os.makedirs(OUT, exist_ok=True)
    app = QApplication(sys.argv[:1])
    theme.load_fonts()
    ayah, dhikr = load_reminders()
    stage = Stage()
    centre_x = STAGE_W / 2
    pill_y = ISLAND_Y + theme.TOP_MARGIN + theme.PILL_H / 2

    # ---- stills
    stage.go("pill"); stage.settle()
    stage.still("pill.png", stage.island_bottom("pill") + 34)
    stage.go("bar"); stage.settle()
    stage.still("bar.png", stage.island_bottom("bar") + 40)
    stage.go("reminder", ayah); stage.settle()
    ayah_height = stage.island_bottom("reminder") + 44
    stage.still("ayah.png", ayah_height)
    stage.go("reminder", dhikr); stage.settle()
    stage.still("dhikr.png", stage.island_bottom("reminder") + 44)

    # ---- the tray menu, as Windows draws it
    scheduler = ReminderScheduler(stage.config)
    tray, menu = build_tray(app, make_app_icon(), scheduler, stage.window)
    menu.ensurePolished()
    menu.adjustSize()
    menu.grab().save(os.path.join(OUT, "tray-menu.png"))
    tray.hide()
    print("tray-menu.png")

    # ---- hover: the cursor arrives, the bar opens, the cursor leaves, the bar closes
    stage.go("pill"); stage.settle()
    height = stage.island_bottom("bar") + 40
    away = (centre_x + 250, height - 26)
    on_pill = (centre_x + 18, pill_y + 2)
    on_bar = (centre_x - 150, pill_y + 34)

    def glide(start, end):
        def at(t):
            eased = t * t * (3 - 2 * t)
            return (start[0] + (end[0] - start[0]) * eased, start[1] + (end[1] - start[1]) * eased)
        return at

    frames = []
    stage.hold(frames, height, 0.5, glide(away, away))
    stage.hold(frames, height, 0.55, glide(away, on_pill))
    stage.hold(frames, height, OPEN_DWELL_S, glide(on_pill, on_pill))
    stage.go("bar")
    stage.animate(frames, height, OPEN_MS / 1000, glide(on_pill, on_pill))
    stage.hold(frames, height, 0.7, glide(on_pill, on_bar))
    stage.hold(frames, height, 1.0, glide(on_bar, on_bar))
    stage.hold(frames, height, 0.45, glide(on_bar, away))
    stage.hold(frames, height, CLOSE_DELAY_S, glide(away, away))
    stage.go("pill")
    stage.animate(frames, height, CLOSE_MS / 1000, glide(away, away))
    stage.hold(frames, height, 0.8, glide(away, away))
    save_gif("hover.gif", frames)

    # ---- reminder: an ayah opens by itself, stays, and the island shrinks back
    frames = []
    stage.hold(frames, ayah_height, 0.8)
    stage.go("reminder", ayah)
    stage.animate(frames, ayah_height, REMINDER_MS / 1000)
    stage.hold(frames, ayah_height, 3.2)
    stage.go("pill")
    stage.animate(frames, ayah_height, CLOSE_MS / 1000)
    stage.hold(frames, ayah_height, 0.9)
    save_gif("reminder.gif", frames)


if __name__ == "__main__":
    main()
