"""Painting of the island's glass body: shadow, tint, gloss and rim light."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient


def rounded_path(rect, radius):
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    return path


def paint_shadow(painter, rect, radius):
    """Soft drop shadow outside the body only, so the translucent body stays clean."""
    painter.save()
    outside = QPainterPath()
    outside.addRect(rect.adjusted(-60, -60, 60, 80))
    painter.setClipPath(outside.subtracted(rounded_path(rect, radius)))
    painter.setPen(Qt.PenStyle.NoPen)
    layers = 12
    for i in range(layers):
        grow = (i + 1) * 1.6
        alpha = int(26 * (1 - i / layers) ** 2)
        painter.setBrush(QColor(0, 0, 0, alpha))
        painter.drawRoundedRect(rect.adjusted(-grow, -grow + 5, grow, grow + 5), radius + grow, radius + grow)
    painter.restore()


def paint_glass(painter, rect, radius, blurred_backdrop):
    """Draw the glass body into rect.

    blurred_backdrop: True when Windows is blurring what is behind the island, so the
    tint can stay light. Without it the tint is nearly opaque to keep the text readable.
    """
    body = rounded_path(rect, radius)
    # Without blur, anything sharper than a faint hint of the page behind competes with the text
    top_alpha, bottom_alpha = (172, 204) if blurred_backdrop else (241, 250)

    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)

    # 1. Dark tint, slightly lighter at the top
    tint = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    tint.setColorAt(0.0, QColor(36, 40, 54, top_alpha))
    tint.setColorAt(1.0, QColor(10, 12, 20, bottom_alpha))
    painter.fillPath(body, tint)

    painter.setClipPath(body)

    # 2. Coloured glints, as if light is refracted through the glass
    for cx, cy, colour in ((rect.left() + rect.width() * 0.12, rect.bottom(), QColor(70, 140, 255, 46)),
                           (rect.right() - rect.width() * 0.10, rect.top(), QColor(190, 130, 255, 40))):
        glint = QRadialGradient(QPointF(cx, cy), max(rect.width() * 0.42, 90))
        glint.setColorAt(0.0, colour)
        glint.setColorAt(1.0, QColor(colour.red(), colour.green(), colour.blue(), 0))
        painter.fillRect(rect, glint)

    # 3. Gloss: a bright band across the top with a curved lower edge
    gloss_h = min(rect.height() * 0.52, 46.0)
    gloss = QPainterPath()
    gloss.moveTo(rect.left(), rect.top())
    gloss.lineTo(rect.right(), rect.top())
    gloss.lineTo(rect.right(), rect.top() + gloss_h * 0.62)
    gloss.quadTo(rect.center().x(), rect.top() + gloss_h * 1.28, rect.left(), rect.top() + gloss_h * 0.62)
    gloss.closeSubpath()
    shine = QLinearGradient(QPointF(0, rect.top()), QPointF(0, rect.top() + gloss_h))
    shine.setColorAt(0.0, QColor(255, 255, 255, 52))
    shine.setColorAt(1.0, QColor(255, 255, 255, 6))
    painter.fillPath(gloss, shine)

    painter.setClipping(False)

    # 4. Rim light: bright on the top edge, faint at the bottom, with a dark hairline outside
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(QColor(0, 0, 0, 70), 1.0))
    painter.drawPath(rounded_path(rect.adjusted(-0.5, -0.5, 0.5, 0.5), radius + 0.5))
    rim = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    rim.setColorAt(0.0, QColor(255, 255, 255, 120))
    rim.setColorAt(0.45, QColor(255, 255, 255, 34))
    rim.setColorAt(1.0, QColor(255, 255, 255, 52))
    painter.setPen(QPen(rim, 1.1))
    painter.drawPath(rounded_path(rect.adjusted(0.6, 0.6, -0.6, -0.6), max(radius - 0.6, 0)))

    painter.restore()
