"""Volume section: a vertical glass slider, the level in percent and a mute button."""
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from island import theme
from island.widgets.controls import IconButton

WIDTH, HEIGHT = 54, 68
SLIDER_W = 22
WHEEL_STEP = 0.02


class VolumeWidget(QWidget):
    levelRequested = Signal(float)
    muteRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(WIDTH, HEIGHT)
        self._level = 0.0
        self._muted = False
        self._dragging = False
        self._font = theme.ui_font(11, QFont.Weight.DemiBold)
        self.btn_mute = IconButton("speaker", 26, icon_scale=0.70, parent=self)
        self.btn_mute.move(SLIDER_W + 6, HEIGHT - 27)
        self.btn_mute.clicked.connect(self.muteRequested)

    def set_volume(self, level, muted):
        self._level, self._muted = level, muted
        self.btn_mute.set_icon("speaker-muted" if muted or level <= 0 else "speaker")
        self.update()

    def _slider_rect(self):
        return QRectF(0, 0, SLIDER_W, HEIGHT)

    def _level_at(self, y):
        pad = 4
        return min(max(1 - (y - pad) / (HEIGHT - 2 * pad), 0.0), 1.0)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._slider_rect().contains(event.position()):
            self._dragging = True
            self.levelRequested.emit(self._level_at(event.position().y()))

    def mouseMoveEvent(self, event):
        if self._dragging:
            self.levelRequested.emit(self._level_at(event.position().y()))

    def mouseReleaseEvent(self, event):
        self._dragging = False

    def wheelEvent(self, event):
        steps = event.angleDelta().y() / 120
        if steps:
            self.levelRequested.emit(min(max(self._level + steps * WHEEL_STEP, 0.0), 1.0))
        event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = self._slider_rect()
        radius = SLIDER_W / 2
        shape = QPainterPath()
        shape.addRoundedRect(track, radius, radius)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.fillPath(shape, theme.CONTROL_BG)
        painter.save()
        painter.setClipPath(shape)
        fill_h = track.height() * self._level
        fill = QRectF(track.left(), track.bottom() - fill_h, track.width(), fill_h)
        if self._muted:
            painter.fillRect(fill, QColor(255, 255, 255, 70))
        else:
            gradient = QLinearGradient(fill.bottomLeft(), track.topLeft())
            gradient.setColorAt(0.0, theme.ACCENT)
            gradient.setColorAt(1.0, QColor(235, 246, 255))
            painter.fillRect(fill, gradient)
        painter.restore()

        painter.setFont(self._font)
        painter.setPen(theme.TEXT_DIM)
        painter.drawText(QRectF(SLIDER_W + 2, 2, WIDTH - SLIDER_W - 2, 18), Qt.AlignmentFlag.AlignCenter,
                         "Mute" if self._muted else str(round(self._level * 100)))
