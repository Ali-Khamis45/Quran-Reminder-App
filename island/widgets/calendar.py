"""Calendar section: month, the current week strip and the Hijri date."""
from datetime import date, timedelta

from PySide6.QtCore import QLocale, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QWidget

from island import theme
from island.services.hijri import hijri_text

WIDTH, HEIGHT = 190, 68
MONTH_W = 48
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAY_LETTERS = ["M", "T", "W", "T", "F", "S", "S"]  # Monday first, as date.weekday()
FRIDAY = 4


def week_of(day, first_weekday):
    """The seven dates of the week containing day; first_weekday uses date.weekday() numbering."""
    start = day - timedelta(days=(day.weekday() - first_weekday) % 7)
    return [start + timedelta(days=i) for i in range(7)]


class CalendarWidget(QWidget):
    def __init__(self, hijri_offset_days=0, parent=None):
        super().__init__(parent)
        self.setFixedSize(WIDTH, HEIGHT)
        self._offset = hijri_offset_days
        # Qt numbers days Monday=1..Sunday=7; date.weekday() is Monday=0..Sunday=6
        self._first_weekday = (QLocale.system().firstDayOfWeek().value - 1) % 7
        self._today = None
        self._hijri = ""
        self._month_font = theme.ui_font(21, QFont.Weight.DemiBold)
        self._year_font = theme.ui_font(11, QFont.Weight.Normal)
        self._letter_font = theme.ui_font(10, QFont.Weight.DemiBold)
        self._day_font = theme.ui_font(13, QFont.Weight.Medium)
        self._today_font = theme.ui_font(13, QFont.Weight.Bold)
        self._hijri_font = theme.arabic_font(15)
        self.refresh()

    def refresh(self, today=None):
        """Call regularly; repaints only when the day has changed."""
        today = today or date.today()
        if today != self._today:
            self._today = today
            self._hijri = hijri_text(today, self._offset)[0]
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        today = self._today
        center = Qt.AlignmentFlag.AlignCenter

        # Month and year
        painter.setFont(self._month_font)
        painter.setPen(theme.TEXT)
        painter.drawText(QRectF(0, 0, MONTH_W, 28), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         MONTHS[today.month - 1])
        painter.setFont(self._year_font)
        painter.setPen(theme.TEXT_FAINT)
        painter.drawText(QRectF(1, 27, MONTH_W, 15), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         str(today.year))

        # Week strip
        column_w = (WIDTH - MONTH_W) / 7
        for index, day in enumerate(week_of(today, self._first_weekday)):
            x = MONTH_W + index * column_w
            is_today = day == today
            is_friday = day.weekday() == FRIDAY
            if is_today:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(theme.ACCENT.red(), theme.ACCENT.green(), theme.ACCENT.blue(), 56))
                painter.drawRoundedRect(QRectF(x + 0.5, 1, column_w - 1, 41), 8, 8)
            painter.setFont(self._letter_font)
            painter.setPen(theme.GOLD if is_friday else (theme.ACCENT if is_today else theme.TEXT_FAINT))
            painter.drawText(QRectF(x, 3, column_w, 15), center, DAY_LETTERS[day.weekday()])
            painter.setFont(self._today_font if is_today else self._day_font)
            painter.setPen(theme.TEXT if is_today else (theme.GOLD if is_friday else theme.TEXT_DIM))
            painter.drawText(QRectF(x, 18, column_w, 22), center, str(day.day))

        # Hijri date
        if self._hijri:
            painter.setFont(self._hijri_font)
            painter.setPen(QColor(theme.GOLD.red(), theme.GOLD.green(), theme.GOLD.blue(), 215))
            painter.drawText(QRectF(0, 43, WIDTH, 26), center, self._hijri)
