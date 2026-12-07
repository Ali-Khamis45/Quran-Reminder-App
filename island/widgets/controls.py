"""Small shared pieces: vector icons and a round icon button."""
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from island import theme


def _at(rect, fx, fy):
    return QPointF(rect.left() + rect.width() * fx, rect.top() + rect.height() * fy)


def _box(rect, x0, y0, x1, y1):
    return QRectF(_at(rect, x0, y0), _at(rect, x1, y1))


def draw_icon(painter, name, rect, color):
    """Draw one of the built-in icons into rect (a square QRectF)."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color)
    size = rect.width()
    round_r = size * 0.05

    if name == "play":
        painter.drawPolygon(QPolygonF([_at(rect, 0.31, 0.20), _at(rect, 0.31, 0.80), _at(rect, 0.80, 0.50)]))
    elif name == "pause":
        painter.drawRoundedRect(_box(rect, 0.26, 0.21, 0.43, 0.79), round_r, round_r)
        painter.drawRoundedRect(_box(rect, 0.57, 0.21, 0.74, 0.79), round_r, round_r)
    elif name in ("next", "previous"):
        if name == "previous":
            # Mirror the "next" shape around the vertical centre line
            painter.translate(rect.center().x() * 2, 0)
            painter.scale(-1, 1)
        painter.drawPolygon(QPolygonF([_at(rect, 0.20, 0.24), _at(rect, 0.20, 0.76), _at(rect, 0.64, 0.50)]))
        painter.drawRoundedRect(_box(rect, 0.68, 0.24, 0.80, 0.76), round_r, round_r)
    elif name in ("speaker", "speaker-muted"):
        body = QPainterPath()
        body.addPolygon(QPolygonF([_at(rect, 0.14, 0.39), _at(rect, 0.29, 0.39), _at(rect, 0.50, 0.21),
                                   _at(rect, 0.50, 0.79), _at(rect, 0.29, 0.61), _at(rect, 0.14, 0.61)]))
        body.closeSubpath()
        painter.drawPath(body)
        pen = QPen(color, size * 0.085)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if name == "speaker":
            painter.drawArc(_box(rect, 0.40, 0.33, 0.70, 0.67), -55 * 16, 110 * 16)
            painter.drawArc(_box(rect, 0.34, 0.19, 0.90, 0.81), -50 * 16, 100 * 16)
        else:
            painter.drawLine(_at(rect, 0.64, 0.38), _at(rect, 0.88, 0.62))
            painter.drawLine(_at(rect, 0.88, 0.38), _at(rect, 0.64, 0.62))
    elif name == "note":
        painter.drawEllipse(_box(rect, 0.20, 0.60, 0.46, 0.82))
        painter.drawEllipse(_box(rect, 0.56, 0.52, 0.82, 0.74))
        painter.drawRect(_box(rect, 0.38, 0.22, 0.46, 0.72))
        painter.drawRect(_box(rect, 0.74, 0.16, 0.82, 0.64))
        painter.drawPolygon(QPolygonF([_at(rect, 0.38, 0.22), _at(rect, 0.82, 0.14), _at(rect, 0.82, 0.30),
                                       _at(rect, 0.38, 0.38)]))
    elif name == "video":
        frame = QPainterPath()
        frame.addRoundedRect(_box(rect, 0.14, 0.24, 0.86, 0.76), size * 0.10, size * 0.10)
        hole = QPainterPath()
        hole.addPolygon(QPolygonF([_at(rect, 0.42, 0.37), _at(rect, 0.42, 0.63), _at(rect, 0.64, 0.50)]))
        hole.closeSubpath()
        painter.drawPath(frame.subtracted(hole))
    elif name == "check":
        pen = QPen(color, size * 0.13)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolyline(QPolygonF([_at(rect, 0.20, 0.53), _at(rect, 0.41, 0.74), _at(rect, 0.81, 0.28)]))
    painter.restore()


class IconButton(QWidget):
    """A round, flat button that shows one icon."""

    clicked = Signal()

    def __init__(self, icon, diameter=30, icon_scale=0.62, parent=None, accent=None):
        super().__init__(parent)
        self._icon = icon
        self._icon_scale = icon_scale
        self._accent = accent      # a colour: the button is always drawn as a tinted disc
        self._hover = False
        self._pressed = False
        self.setFixedSize(diameter, diameter)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def set_icon(self, icon):
        if icon != self._icon:
            self._icon = icon
            self.update()

    def enterEvent(self, event):
        self._hover = True
        self.update()

    def leaveEvent(self, event):
        self._hover = False
        self._pressed = False
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._pressed = True
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._pressed:
            self._pressed = False
            self.update()
            if self.rect().contains(event.position().toPoint()):
                self.clicked.emit()

    def changeEvent(self, event):
        self.update()
        super().changeEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect())
        if self._accent is not None:
            disc = QColor(self._accent)
            disc.setAlpha(120 if self._pressed else 88 if self._hover else 46)
            painter.setPen(QPen(QColor(self._accent.red(), self._accent.green(), self._accent.blue(), 150), 1))
            painter.setBrush(disc)
            painter.drawEllipse(rect.adjusted(0.5, 0.5, -0.5, -0.5))
        elif self.isEnabled() and (self._hover or self._pressed):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 70) if self._pressed else theme.CONTROL_BG_HOVER)
            painter.drawEllipse(rect)
        inset = rect.width() * (1 - self._icon_scale) / 2
        color = self._accent if self._accent is not None else theme.TEXT if self.isEnabled() else theme.TEXT_FAINT
        draw_icon(painter, self._icon, rect.adjusted(inset, inset, -inset, -inset), color)
