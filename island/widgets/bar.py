"""The expanded bar: now playing | calendar | clock | volume."""
from PySide6.QtCore import QPointF
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import QWidget

from island import theme
from island.widgets.calendar import CalendarWidget
from island.widgets.clock import ClockWidget
from island.widgets.media import MediaWidget
from island.widgets.volume import VolumeWidget

PAD_X = 20
SECTION_H = 68


class BarContent(QWidget):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.setFixedSize(theme.BAR_W, theme.BAR_H)
        self.media = MediaWidget(self)
        self.calendar = CalendarWidget(config.get("hijri_offset_days", 0), self)
        self.clock = ClockWidget(self)
        self.volume = VolumeWidget(self)

        sections = [self.media, self.calendar, self.clock, self.volume]
        free = theme.BAR_W - 2 * PAD_X - sum(section.width() for section in sections)
        gap = free / (len(sections) - 1)
        y = (theme.BAR_H - SECTION_H) // 2
        x = float(PAD_X)
        self._dividers = []
        for index, section in enumerate(sections):
            section.move(round(x), y)
            x += section.width()
            if index < len(sections) - 1:
                self._dividers.append(x + gap / 2)
                x += gap

    def refresh_time(self):
        self.calendar.refresh()
        self.clock.refresh()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(QPen(theme.DIVIDER, 1))
        for x in self._dividers:
            painter.drawLine(QPointF(round(x) + 0.5, 24), QPointF(round(x) + 0.5, theme.BAR_H - 24))
