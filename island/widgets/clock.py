"""Clock section: the time, with the weekday and date under it."""
from datetime import datetime

from PySide6.QtCore import QLocale, QRectF, Qt
from PySide6.QtGui import QFont, QPainter
from PySide6.QtWidgets import QWidget

from island import theme

WIDTH, HEIGHT = 86, 68
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def system_uses_12_hour_clock():
    return "a" in QLocale.system().timeFormat(QLocale.FormatType.ShortFormat).lower()


def time_text(now, twelve_hour):
    if twelve_hour:
        return f"{now.hour % 12 or 12}:{now.minute:02d}"
    return f"{now.hour:02d}:{now.minute:02d}"


class ClockWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(WIDTH, HEIGHT)
        self._twelve_hour = system_uses_12_hour_clock()
        self._time_font = theme.ui_font(27, QFont.Weight.DemiBold)
        self._date_font = theme.ui_font(12, QFont.Weight.Normal)
        self._shown = None
        self.refresh()

    def refresh(self, now=None):
        now = now or datetime.now()
        key = (now.hour, now.minute, now.day)
        if key != self._shown:
            self._shown = key
            self._now = now
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        now = self._now
        center = Qt.AlignmentFlag.AlignCenter
        painter.setFont(self._time_font)
        painter.setPen(theme.TEXT)
        painter.drawText(QRectF(0, 5, WIDTH, 36), center, time_text(now, self._twelve_hour))
        weekday = WEEKDAYS[now.weekday()]
        if self._twelve_hour:
            line = f"{'AM' if now.hour < 12 else 'PM'} · {weekday} {now.day}"
        else:
            line = f"{weekday}, {now.day} {MONTHS[now.month - 1]}"
        painter.setFont(self._date_font)
        painter.setPen(theme.TEXT_DIM)
        painter.drawText(QRectF(0, 42, WIDTH, 18), center, line)
