"""The idle pill: a now-playing indicator, a short line of text and the time."""
import random
from datetime import datetime

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QWidget

from island import theme
from island.services.media_session import MediaState
from island.widgets.clock import MONTHS, WEEKDAYS, system_uses_12_hour_clock, time_text

BARS = 4
BAR_W, BAR_GAP = 3, 2.5
EQ_X = 15


class PillContent(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(theme.PILL_W, theme.PILL_H)
        self._state = MediaState()
        self._twelve_hour = system_uses_12_hour_clock()
        self._now = datetime.now()
        self._levels = [0.3] * BARS
        self._targets = [0.3] * BARS
        self._text_font = theme.ui_font(12, QFont.Weight.Normal)
        self._time_font = theme.ui_font(13, QFont.Weight.DemiBold)
        self._eq_timer = QTimer(self)
        self._eq_timer.setInterval(90)
        self._eq_timer.timeout.connect(self._animate_bars)

    def set_state(self, state):
        self._state = state
        self._sync_timer()
        self.update()

    def refresh(self, now=None):
        now = now or datetime.now()
        if (now.hour, now.minute, now.day) != (self._now.hour, self._now.minute, self._now.day):
            self.update()
        self._now = now

    def showEvent(self, event):
        self._sync_timer()

    def hideEvent(self, event):
        self._eq_timer.stop()

    def _sync_timer(self):
        if self._state.playing and self.isVisible():
            if not self._eq_timer.isActive():
                self._eq_timer.start()
        else:
            self._eq_timer.stop()
            self._levels = [0.28, 0.5, 0.36, 0.22]

    def _animate_bars(self):
        for i in range(BARS):
            if abs(self._levels[i] - self._targets[i]) < 0.08:
                self._targets[i] = random.uniform(0.2, 1.0)
            self._levels[i] += (self._targets[i] - self._levels[i]) * 0.45
        self.update(QRectF(EQ_X - 2, 0, BARS * (BAR_W + BAR_GAP) + 4, self.height()).toRect())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        state = self._state
        h = self.height()

        # Equalizer bars: accent while playing, faint otherwise
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.ACCENT if state.playing else theme.TEXT_FAINT)
        max_bar = 15.0
        for i, level in enumerate(self._levels):
            bar_h = max(3.0, max_bar * level)
            x = EQ_X + i * (BAR_W + BAR_GAP)
            painter.drawRoundedRect(QRectF(x, (h - bar_h) / 2, BAR_W, bar_h), 1.5, 1.5)

        # Time on the right
        clock = time_text(self._now, self._twelve_hour)
        painter.setFont(self._time_font)
        painter.setPen(theme.TEXT)
        time_w = QFontMetrics(self._time_font).horizontalAdvance(clock)
        right = self.width() - 15
        painter.drawText(QRectF(right - time_w, 0, time_w, h - 1), Qt.AlignmentFlag.AlignCenter, clock)

        # Track title while something is loaded, otherwise the date
        if state.available and state.title:
            text = state.title
        else:
            text = f"{WEEKDAYS[self._now.weekday()]} {self._now.day} {MONTHS[self._now.month - 1]}"
        left = EQ_X + BARS * (BAR_W + BAR_GAP) + 7
        text_w = right - time_w - 10 - left
        painter.setFont(self._text_font)
        painter.setPen(theme.TEXT_DIM)
        elided = QFontMetrics(self._text_font).elidedText(text, Qt.TextElideMode.ElideRight, int(text_w))
        painter.drawText(QRectF(left, 0, text_w, h - 1), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         elided)
