"""The reminder panel under the bar: an ayah or a dhikr in Arabic with its English meaning."""
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget

from island import theme
from island.widgets.controls import IconButton

SIDE_MARGIN = 30
DONE_SIZE = 30
ARABIC_COLOR = "rgb(255, 246, 222)"


def arabic_pixel_size(text):
    """Shorter texts get larger type; long passages stay readable without filling the screen."""
    length = len(text)
    if length <= 90:
        return 27
    if length <= 220:
        return 24
    if length <= 420:
        return 21
    return 19


class _ScrollHint(QWidget):
    """A soft fade with a small arrow at the bottom while there is more text below."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFixedHeight(34)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        fade = QLinearGradient(0, 0, 0, self.height())
        fade.setColorAt(0.0, QColor(14, 16, 24, 0))
        fade.setColorAt(1.0, QColor(14, 16, 24, 215))
        # Follow the island's rounded bottom corners so the fade never shows outside the glass
        w, h, r = float(self.width()), float(self.height()), float(theme.BAR_RADIUS)
        shape = QPainterPath()
        shape.moveTo(0, 0)
        shape.lineTo(w, 0)
        shape.lineTo(w, h - r)
        shape.quadTo(w, h, w - r, h)
        shape.lineTo(r, h)
        shape.quadTo(0, h, 0, h - r)
        shape.closeSubpath()
        painter.fillPath(shape, fade)
        cx, cy = self.width() / 2, self.height() - 12
        pen = QPen(theme.TEXT_DIM, 1.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.drawPolyline(QPolygonF([QPointF(cx - 6, cy - 3), QPointF(cx, cy + 3), QPointF(cx + 6, cy - 3)]))


class ReminderPanel(QWidget):
    dismissed = Signal()

    def __init__(self, show_arabic=True, show_english=True, parent=None):
        super().__init__(parent)
        self._show_arabic = show_arabic
        self._show_english = show_english
        self._press_pos = None
        self.setFixedWidth(theme.BAR_W)

        self.scroll = QScrollArea(self)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidgetResizable(False)
        self.scroll.setStyleSheet("QScrollArea { background: transparent; }")
        self.scroll.viewport().setStyleSheet("background: transparent;")

        self.content = QWidget()
        self.content.setStyleSheet("background: transparent;")
        self.content.setFixedWidth(theme.BAR_W)
        layout = QVBoxLayout(self.content)
        layout.setContentsMargins(SIDE_MARGIN, 14, SIDE_MARGIN, 16)
        layout.setSpacing(9)

        self.chip = QLabel()
        self.chip.setFont(theme.ui_font(12, QFont.Weight.DemiBold))
        self.chip.setStyleSheet("color: rgb(240, 208, 140); background: rgba(240, 208, 140, 30);"
                                "border-radius: 11px; padding: 3px 12px;")
        layout.addWidget(self.chip, 0, Qt.AlignmentFlag.AlignHCenter)

        self.arabic = QLabel()
        self.arabic.setWordWrap(True)
        self.arabic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.arabic.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.arabic.setTextFormat(Qt.TextFormat.PlainText)
        self.arabic.setStyleSheet(f"color: {ARABIC_COLOR}; background: transparent;")
        layout.addWidget(self.arabic)

        self.english = QLabel()
        self.english.setWordWrap(True)
        self.english.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.english.setTextFormat(Qt.TextFormat.PlainText)
        self.english.setFont(theme.ui_font(13, QFont.Weight.Normal))
        self.english.setStyleSheet("color: rgba(255, 255, 255, 178); background: transparent;")
        layout.addWidget(self.english)

        self.reference = QLabel()
        self.reference.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.reference.setTextFormat(Qt.TextFormat.PlainText)
        self.reference.setFont(theme.ui_font(12, QFont.Weight.Medium))
        self.reference.setStyleSheet("color: rgba(240, 208, 140, 205); background: transparent;")
        layout.addWidget(self.reference)

        self.scroll.setWidget(self.content)
        self.hint = _ScrollHint(self)
        self.scroll.verticalScrollBar().valueChanged.connect(self._update_hint)

        # "I have read it": closes the reminder. It stays in place while the text scrolls
        self.done = IconButton("check", DONE_SIZE, 0.56, self, accent=theme.GOLD)
        self.done.setToolTip("Done reading")
        self.done.move(theme.BAR_W - SIDE_MARGIN - DONE_SIZE + 8, 10)
        self.done.clicked.connect(self.dismissed.emit)
        self.panel_height = 0

    def set_reminder(self, reminder):
        """Show a reminder and return the height the panel needs for it."""
        is_ayah = reminder["type"] == "ayah"
        self.chip.setText(f"{reminder['label_ar']}  ·  {reminder['label_en']}")

        arabic = reminder["ar"] if self._show_arabic else ""
        english = reminder["en"] if self._show_english else ""
        self.arabic.setFont(theme.arabic_font(arabic_pixel_size(arabic), quran=is_ayah))
        self.arabic.setText(arabic)
        self.arabic.setVisible(bool(arabic))
        self.english.setText(english)
        self.english.setVisible(bool(english))

        parts = [part for part in (reminder.get("ref_ar") if self._show_arabic else "", reminder.get("ref_en")) if part]
        self.reference.setText("   ·   ".join(parts))
        self.reference.setVisible(bool(parts))

        content_h = self.content.layout().totalHeightForWidth(theme.BAR_W)
        self.content.setFixedHeight(content_h)
        self.panel_height = min(content_h, theme.REMINDER_MAX_H)
        self.setFixedHeight(self.panel_height)
        self.scroll.setGeometry(0, 0, theme.BAR_W, self.panel_height)
        self.scroll.verticalScrollBar().setValue(0)
        self.hint.setGeometry(0, self.panel_height - self.hint.height(), theme.BAR_W, self.hint.height())
        self.hint.raise_()
        self.done.raise_()
        self._update_hint()
        return self.panel_height

    def reading_seconds(self, base_seconds):
        """Longer texts stay on screen longer."""
        length = len(self.arabic.text()) + len(self.english.text())
        return min(base_seconds + length / 22.0, max(base_seconds, 120))

    def _update_hint(self):
        # Uses our own sizes: the scroll bar's range is only updated after the next layout pass
        hidden_below = self.content.height() - self.panel_height - self.scroll.verticalScrollBar().value()
        self.hint.setVisible(hidden_below > 2)

    # A plain click dismisses the reminder
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.position()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._press_pos is not None:
            moved = (event.position() - self._press_pos).manhattanLength()
            self._press_pos = None
            if moved < 6:
                self.dismissed.emit()

    def paintEvent(self, event):
        # Hairline between the bar and the reminder text
        painter = QPainter(self)
        painter.setPen(QPen(theme.DIVIDER, 1))
        painter.drawLine(QPointF(SIDE_MARGIN - 8, 0.5), QPointF(self.width() - SIDE_MARGIN + 8, 0.5))
