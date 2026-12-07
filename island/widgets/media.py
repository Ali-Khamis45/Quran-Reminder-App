"""Now-playing section: cover art, title, artist, transport buttons and progress."""
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from island import theme
from island.services.media_session import MediaState
from island.widgets.controls import IconButton, draw_icon

WIDTH, HEIGHT = 248, 68
COVER = 60
TEXT_X = COVER + 12


class MediaWidget(QWidget):
    toggleRequested = Signal()
    nextRequested = Signal()
    previousRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(WIDTH, HEIGHT)
        self._state = MediaState()
        self._cover = None
        self._cover_bytes = b""
        self._title_font = theme.ui_font(14, QFont.Weight.DemiBold)
        self._artist_font = theme.ui_font(12, QFont.Weight.Normal)

        self.btn_previous = IconButton("previous", 26, parent=self)
        self.btn_toggle = IconButton("play", 28, parent=self)
        self.btn_next = IconButton("next", 26, parent=self)
        self.btn_previous.move(TEXT_X - 5, 41)
        self.btn_toggle.move(TEXT_X + 23, 40)
        self.btn_next.move(TEXT_X + 53, 41)
        self.btn_previous.clicked.connect(self.previousRequested)
        self.btn_toggle.clicked.connect(self.toggleRequested)
        self.btn_next.clicked.connect(self.nextRequested)
        self.set_state(self._state)

    def set_state(self, state):
        self._state = state
        if state.thumbnail != self._cover_bytes:
            self._cover_bytes = state.thumbnail
            self._cover = self._make_cover(state.thumbnail)
        self.btn_toggle.set_icon("pause" if state.playing else "play")
        self.btn_toggle.setEnabled(state.available and state.can_toggle)
        self.btn_next.setEnabled(state.available and state.can_next)
        self.btn_previous.setEnabled(state.available and state.can_previous)
        self.update()

    def _make_cover(self, data):
        """Square, centre-cropped cover at the screen's pixel density, or None."""
        if not data:
            return None
        source = QPixmap()
        if not source.loadFromData(data) or source.isNull():
            return None
        ratio = self.devicePixelRatioF()
        side = round(COVER * ratio)
        scaled = source.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                               Qt.TransformationMode.SmoothTransformation)
        cropped = scaled.copy((scaled.width() - side) // 2, (scaled.height() - side) // 2, side, side)
        cropped.setDevicePixelRatio(ratio)
        return cropped

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        state = self._state

        # Cover art (or a placeholder icon)
        cover_rect = QRectF(0, (HEIGHT - COVER) / 2, COVER, COVER)
        clip = QPainterPath()
        clip.addRoundedRect(cover_rect, 13, 13)
        painter.save()
        painter.setClipPath(clip)
        if self._cover is not None:
            painter.drawPixmap(cover_rect.topLeft(), self._cover)
        else:
            painter.fillRect(cover_rect, theme.CONTROL_BG)
            draw_icon(painter, "video" if state.is_video else "note", cover_rect.adjusted(15, 15, -15, -15),
                      theme.TEXT_DIM if state.available else theme.TEXT_FAINT)
        painter.restore()
        painter.setPen(QPen(QColor(255, 255, 255, 46), 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(cover_rect.adjusted(0.5, 0.5, -0.5, -0.5), 13, 13)

        # Title and artist
        text_w = WIDTH - TEXT_X
        if state.available:
            title = state.title or "Unknown title"
            artist = state.artist or ("Video" if state.is_video else "")
        else:
            title, artist = "Nothing playing", "Play music or a video"
        painter.setFont(self._title_font)
        painter.setPen(theme.TEXT if state.available else theme.TEXT_DIM)
        elided = QFontMetrics(self._title_font).elidedText(title, Qt.TextElideMode.ElideRight, text_w)
        painter.drawText(QRectF(TEXT_X, 1, text_w, 20), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided)
        painter.setFont(self._artist_font)
        painter.setPen(theme.TEXT_DIM if state.available else theme.TEXT_FAINT)
        elided = QFontMetrics(self._artist_font).elidedText(artist, Qt.TextElideMode.ElideRight, text_w)
        painter.drawText(QRectF(TEXT_X, 21, text_w, 17), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided)

        # Progress line to the right of the buttons
        line_x = TEXT_X + 88
        line = QRectF(line_x, 52.5, WIDTH - line_x - 2, 3)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.CONTROL_BG)
        painter.drawRoundedRect(line, 1.5, 1.5)
        if state.available and state.duration > 0:
            fraction = min(max(state.position / state.duration, 0.0), 1.0)
            painter.setBrush(theme.ACCENT)
            painter.drawRoundedRect(QRectF(line.left(), line.top(), max(line.width() * fraction, 3), 3), 1.5, 1.5)
