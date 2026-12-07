"""The island window: a frameless, always-on-top glass shape with three states.

pill      small idle shape with the time
bar       opened by hovering: now playing, calendar, clock, volume
reminder  the bar plus a text panel, opened when an ayah or dhikr arrives

The window itself is a fixed transparent canvas at the top centre of the screen.
The island is painted inside it and animated; transparent pixels let clicks through.
"""
import math
import sys
import time

from PySide6.QtCore import QEasingCurve, QPoint, QRectF, Qt, QTimer
from PySide6.QtGui import QCursor, QGuiApplication, QPainter, QPixmap, QRegion
from PySide6.QtWidgets import QWidget

from island import glass, theme
from island.backdrop import BlurBackdrop
from island.services.fullscreen import foreground_is_fullscreen
from island.widgets.bar import BarContent
from island.widgets.pill import PillContent
from island.widgets.reminder import ReminderPanel

HOVER_POLL_MS = 16
OPEN_DWELL_S = 0.04       # the cursor must rest on the pill this long, so passing over it does not open it
CLOSE_DELAY_S = 0.22      # and stay away this long before the bar closes
REMINDER_LEAVE_S = 0.6    # a reminder held open by the cursor closes this long after the cursor leaves
OPEN_MS = 300             # pill -> bar
CLOSE_MS = 240            # back to the pill
REMINDER_MS = 380         # the reminder panel travels further
LAYERS = ("pill", "bar", "reminder")

if sys.platform == "win32":
    import ctypes

    _user32 = ctypes.windll.user32

    def primary_button_down():
        """The real state of the main mouse button, wherever the cursor is."""
        key = 0x02 if _user32.GetSystemMetrics(23) else 0x01   # SM_SWAPBUTTON: left-handed mouse
        return bool(_user32.GetAsyncKeyState(key) & 0x8000)
else:
    def primary_button_down():
        return bool(QGuiApplication.mouseButtons() & Qt.MouseButton.LeftButton)


def log(message):
    """One line per event; ends up in island.log when the app runs without a console."""
    print(f"{time.strftime('%H:%M:%S')}  {message}", flush=True)


def _lerp(a, b, t):
    return a + (b - a) * t


def _clamp01(value):
    return min(max(value, 0.0), 1.0)


class IslandWindow(QWidget):
    def __init__(self, config):
        super().__init__(None)
        self.config = config
        self.setWindowTitle("Quran Island")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                            | Qt.WindowType.Tool | Qt.WindowType.WindowDoesNotAcceptFocus
                            | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(theme.CANVAS_W, theme.CANVAS_H)

        # Content layers live in a clip widget that always matches the island's outline
        self.clip = QWidget(self)
        self.pill = PillContent(self.clip)
        self.bar = BarContent(config, self.clip)
        self.reminder = ReminderPanel(config.get("show_arabic", True), config.get("show_english", True), self.clip)
        self.reminder.dismissed.connect(self._finish_reminder)
        self._layers = {"pill": self.pill, "bar": self.bar, "reminder": self.reminder}
        # While the shape animates, the layers are hidden and pictures of them are painted
        # instead. Fading and moving a picture is cheap; laying out a long Arabic text again
        # on every frame is not, and at 120 frames a second there are 8 ms for each one.
        self._snapshots = {}
        self._painted_rect = None

        # Current (animated) shape and layer opacities
        self.state = "pill"
        self._w, self._h, self._r = float(theme.PILL_W), float(theme.PILL_H), theme.PILL_H / 2
        self._opacity = {"pill": 1.0, "bar": 0.0, "reminder": 0.0}
        self._from = self._to = None
        self._curve = QEasingCurve(QEasingCurve.Type.OutBack)
        # Own frame timer instead of Qt's animation clock, which is fixed near 60 fps:
        # this one follows the screen (120 frames a second on a 120 Hz screen)
        self._frame_timer = QTimer(self)
        self._frame_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._frame_timer.timeout.connect(self._on_frame)
        self._anim_started = 0.0
        self._anim_seconds = 0.3

        # Reminders
        self._current = None
        self._queue = []
        self._held_by_cursor = False   # reading time is over, the cursor keeps it open
        self._resting = False          # reading time is over, kept on screen until the next one
        self._reminder_timer = QTimer(self)
        self._reminder_timer.setSingleShot(True)
        self._reminder_timer.timeout.connect(self._on_reminder_timeout)

        # Hover tracking by polling the cursor: works without focus and over transparent pixels
        self._enter_at = None
        self._leave_at = None
        self._button_was_down = False
        self._pressed_on_island = False
        self._hover_timer = QTimer(self)
        self._hover_timer.timeout.connect(self._check_hover)
        self._hover_timer.start(HOVER_POLL_MS)

        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self._refresh_time)
        self._clock_timer.start(1000)

        self._hidden_for_fullscreen = False
        self._fullscreen_timer = QTimer(self)
        self._fullscreen_timer.timeout.connect(self._check_fullscreen)
        self._fullscreen_timer.start(1000)

        # Real blur behind the glass: optional, because it keeps Windows' compositor busy
        self.backdrop = BlurBackdrop() if config.get("glass_blur", False) else None
        self._prev_rect = None

        screen = QGuiApplication.primaryScreen()
        screen.geometryChanged.connect(self._place_on_screen)
        self._place_on_screen()
        self._apply_frame()

    # ------------------------------------------------------------------ geometry
    def _place_on_screen(self, *_):
        area = QGuiApplication.primaryScreen().geometry()
        self.move(area.x() + (area.width() - theme.CANVAS_W) // 2, area.y())
        self._sync_backdrop(settle=True)

    def island_rect(self):
        return QRectF((theme.CANVAS_W - self._w) / 2, theme.TOP_MARGIN, self._w, self._h)

    def _target_shape(self, state):
        if state == "pill":
            return float(theme.PILL_W), float(theme.PILL_H), theme.PILL_H / 2
        height = theme.BAR_H + (self.reminder.panel_height if state == "reminder" else 0)
        return float(theme.BAR_W), float(height), float(theme.BAR_RADIUS)

    def _layer_origin(self, name):
        """Top-left corner of a content layer inside the canvas."""
        if name == "pill":
            return QPoint((theme.CANVAS_W - theme.PILL_W) // 2, theme.TOP_MARGIN)
        bar_x = (theme.CANVAS_W - theme.BAR_W) // 2
        return QPoint(bar_x, theme.TOP_MARGIN + (theme.BAR_H if name == "reminder" else 0))

    def _apply_frame(self):
        """Repaint for the current shape; at rest, also put the real content layers in place."""
        if not self._snapshots:
            outline = self.island_rect().toAlignedRect()
            self.clip.setGeometry(outline)
            for name in LAYERS:
                self._layers[name].move(self._layer_origin(name) - outline.topLeft())
                self._layers[name].setVisible(self._opacity[name] > 0.5)
        # Repaint only where the island and its shadow are or just were, not the whole canvas
        area = self.island_rect().adjusted(-24, -24, 24, 30).toAlignedRect()
        self.update(area.united(self._painted_rect) if self._painted_rect is not None else area)
        self._painted_rect = area
        self._sync_backdrop()

    def _take_snapshots(self, names):
        ratio = self.devicePixelRatioF()
        for name in names:
            if name not in self._snapshots:
                layer = self._layers[name]
                picture = QPixmap(layer.size() * ratio)
                picture.setDevicePixelRatio(ratio)
                picture.fill(Qt.GlobalColor.transparent)
                # Children only: the window background must stay out of the picture
                layer.render(picture, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
                self._snapshots[name] = picture
        for widget in self._layers.values():
            widget.hide()

    def _frame_interval_ms(self):
        screen = self.screen() or QGuiApplication.primaryScreen()
        refresh = screen.refreshRate() if screen else 60.0
        return max(4, int(1000 / min(max(refresh, 60.0), 240.0)))

    def _sync_backdrop(self, settle=False):
        if self.backdrop is None or not self.backdrop.ok:
            return
        if not self.isVisible():
            self.backdrop.hide()
            return
        rect = self.island_rect()
        radius = self._r
        # While animating, keep the blur inside both the previous and the current frame,
        # so it can never show outside the painted island even if one frame arrives late
        if not settle and self._prev_rect is not None:
            rect = rect.intersected(self._prev_rect)
        self._prev_rect = self.island_rect()
        ratio = self.devicePixelRatioF()
        origin = self.mapToGlobal(QPoint(0, 0))
        left = math.ceil((origin.x() + rect.left()) * ratio) + 1
        top = math.ceil((origin.y() + rect.top()) * ratio) + 1
        right = math.floor((origin.x() + rect.right()) * ratio) - 1
        bottom = math.floor((origin.y() + rect.bottom()) * ratio) - 1
        self.backdrop.update(int(self.winId()), left, top, right - left, bottom - top,
                             max(round(min(radius, rect.height() / 2) * ratio) - 1, 0), moving=not settle)

    # ------------------------------------------------------------------ animation
    def _go(self, state):
        """Animate the island to the given state."""
        self.state = state
        target_w, target_h, target_r = self._target_shape(state)
        growing = target_w * target_h >= self._w * self._h
        self._from = (self._w, self._h, self._r, dict(self._opacity))
        self._to = (target_w, target_h, target_r,
                    {"pill": float(state == "pill"), "bar": float(state != "pill"),
                     "reminder": float(state == "reminder")})
        self._curve.setOvershoot(1.05 if growing else 0.7)
        self._take_snapshots([name for name in LAYERS if self._from[3][name] > 0.01 or self._to[3][name] > 0.01])
        duration = REMINDER_MS if state == "reminder" else OPEN_MS if growing else CLOSE_MS
        self._anim_seconds = duration / 1000
        self._anim_started = time.perf_counter()
        if not self._frame_timer.isActive():
            self._frame_timer.start(self._frame_interval_ms())

    def _on_frame(self):
        t = min((time.perf_counter() - self._anim_started) / self._anim_seconds, 1.0)
        self._on_animation_step(t)
        if t >= 1.0:
            self._frame_timer.stop()
            self._on_animation_finished()

    def _on_animation_step(self, t):
        if self._from is None:
            return
        from_w, from_h, from_r, from_op = self._from
        to_w, to_h, to_r, to_op = self._to
        eased = self._curve.valueForProgress(t)
        self._w = max(_lerp(from_w, to_w, eased), 1.0)
        self._h = max(_lerp(from_h, to_h, eased), 1.0)
        self._r = min(max(_lerp(from_r, to_r, eased), 0.0), self._h / 2)
        for name in LAYERS:
            start, end = from_op[name], to_op[name]
            # Old content leaves quickly; new content arrives once there is room for it
            progress = _clamp01((t - 0.18) / 0.6) if end > start else _clamp01(t / 0.3)
            self._opacity[name] = _lerp(start, end, progress)
        self._apply_frame()

    def _on_animation_finished(self):
        self._snapshots.clear()
        self._apply_frame()     # the real layers take over from their pictures
        QTimer.singleShot(30, self._settle_backdrop)

    def _settle_backdrop(self):
        if not self._frame_timer.isActive():   # a new animation may have started meanwhile
            self._sync_backdrop(settle=True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.island_rect()
        blurred = self.backdrop is not None and self.backdrop.ok
        glass.paint_shadow(painter, rect, self._r)
        glass.paint_glass(painter, rect, self._r, blurred)
        if self._snapshots:
            painter.setClipPath(glass.rounded_path(rect, self._r))
            for name, picture in self._snapshots.items():
                if self._opacity[name] > 0.01:
                    painter.setOpacity(self._opacity[name])
                    painter.drawPixmap(self._layer_origin(name), picture)

    # ------------------------------------------------------------------ hover
    def _cursor_inside(self):
        position = self.mapFromGlobal(QCursor.pos())
        return self.island_rect().adjusted(-6, -theme.TOP_MARGIN, 6, 8).contains(position)

    def _check_hover(self):
        if not self.isVisible():
            return
        inside = self._cursor_inside()
        now = time.monotonic()

        # A press that began on the island (dragging the volume slider) keeps it open until
        # the button is released, even if the cursor wanders off. The button is read from
        # Windows itself: Qt only hears about it while the cursor is over the island, and
        # could go on believing a button is held that was released somewhere else.
        down = primary_button_down()
        if not down:
            self._pressed_on_island = False
        elif not self._button_was_down and inside:
            self._pressed_on_island = True
        self._button_was_down = down
        staying = inside or self._pressed_on_island

        if self.state == "pill":
            if not inside:
                self._enter_at = None
            elif self._enter_at is None:
                self._enter_at = now
            elif now - self._enter_at >= OPEN_DWELL_S:
                self._enter_at = None
                self._leave_at = None
                self._go("bar")
        elif self.state == "bar" or self._held_by_cursor:
            if staying:
                self._leave_at = None
            elif self._leave_at is None:
                self._leave_at = now
            elif now - self._leave_at >= (REMINDER_LEAVE_S if self._held_by_cursor else CLOSE_DELAY_S):
                self._leave_at = None
                if self._held_by_cursor:
                    self._held_by_cursor = False
                    self._reading_time_over()
                else:
                    self._go("pill")

    def mousePressEvent(self, event):
        if self.state == "pill":
            self._enter_at = None
            self._go("bar")

    # ------------------------------------------------------------------ reminders
    def show_reminder(self, reminder):
        """Show a reminder now, or keep it until the island is free and visible."""
        busy = self._current is not None and not self._resting
        if busy or self._hidden_for_fullscreen:
            # Keep only the newest waiting reminder of each type
            self._queue = [r for r in self._queue if r["type"] != reminder["type"]] + [reminder]
            why = "a fullscreen app is in front" if self._hidden_for_fullscreen else "another reminder is on screen"
            log(f"{reminder['type']} is waiting: {why}")
            return
        self._present(reminder)

    def _present(self, reminder):
        self._current = reminder
        self._held_by_cursor = False
        self._resting = False
        self.reminder.set_reminder(reminder)
        self._snapshots.pop("reminder", None)   # a picture of the previous text is no use
        self._opacity["reminder"] = 0.0
        self._go("reminder")
        base = self.config.get("reminder_display_seconds", 25)
        seconds = self.reminder.reading_seconds(base)
        self._reminder_timer.start(int(seconds * 1000))
        log(f"showing {reminder['type']} ({reminder.get('ref_en') or reminder.get('label_en', '')}) for {seconds:.0f} s")

    def _on_reminder_timeout(self):
        if self._cursor_inside():
            # Stay while the cursor rests on it; _check_hover lets go once it leaves
            self._held_by_cursor = True
            self._leave_at = None
        else:
            self._reading_time_over()

    def _reading_time_over(self):
        if self._queue or not self.config.get("keep_reminders_open", True):
            self._finish_reminder()
        else:
            self._resting = True   # stays until the next reminder replaces it, or a click

    def set_keep_open(self, keep):
        self.config["keep_reminders_open"] = bool(keep)
        if not keep and self._resting:
            self._finish_reminder()

    def _finish_reminder(self):
        if self._current is None:
            return
        self._reminder_timer.stop()
        self._current = None
        self._held_by_cursor = False
        self._resting = False
        if self._queue:
            self._present(self._queue.pop(0))
            return
        self._leave_at = None
        self._go("bar" if self._cursor_inside() else "pill")

    # ------------------------------------------------------------------ data from services
    def set_media_state(self, state):
        self.pill.set_state(state)
        self.bar.media.set_state(state)

    def set_volume(self, level, muted):
        self.bar.volume.set_volume(level, muted)

    def _refresh_time(self):
        self.pill.refresh()
        self.bar.refresh_time()

    # ------------------------------------------------------------------ fullscreen apps
    def _own_window_handles(self):
        handles = {int(self.winId())}
        if self.backdrop is not None:
            handles.update(self.backdrop.windows)
        return handles

    def _check_fullscreen(self):
        if not self.config.get("hide_in_fullscreen", True):
            return
        fullscreen = foreground_is_fullscreen(self._own_window_handles())
        if fullscreen and not self._hidden_for_fullscreen:
            self._hidden_for_fullscreen = True
            if self._current is not None:
                # Show the interrupted reminder again once the island is back
                self._reminder_timer.stop()
                self._queue.insert(0, self._current)
                self._current = None
                self._held_by_cursor = False
                self._resting = False
            self._frame_timer.stop()
            self._snapshots.clear()
            self.state = "pill"
            self._w, self._h, self._r = self._target_shape("pill")
            self._opacity = {"pill": 1.0, "bar": 0.0, "reminder": 0.0}
            self.hide()
            if self.backdrop is not None:
                self.backdrop.hide()
        elif not fullscreen and self._hidden_for_fullscreen:
            self._hidden_for_fullscreen = False
            self.show()
            self._prev_rect = None
            self._apply_frame()
            if self._queue:
                self._present(self._queue.pop(0))

    def set_blur(self, enabled):
        """Switch the live blur behind the glass on or off while running."""
        self.config["glass_blur"] = bool(enabled)
        if enabled and self.backdrop is None:
            self.backdrop = BlurBackdrop()
            self._prev_rect = None
        elif not enabled and self.backdrop is not None:
            self.backdrop.destroy()
            self.backdrop = None
        self.update()
        self._sync_backdrop(settle=True)

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, lambda: self._sync_backdrop(settle=True))

    def shutdown(self):
        self._frame_timer.stop()
        if self.backdrop is not None:
            self.backdrop.destroy()
