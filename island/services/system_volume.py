"""System master volume and mute (Windows Core Audio through pycaw)."""
from PySide6.QtCore import QObject, QTimer, Signal

POLL_MS = 400            # how often outside changes (keyboard keys, other apps) are picked up
REACQUIRE_EVERY = 8      # polls between checks for a new default output device


class SystemVolume(QObject):
    changed = Signal(float, bool)  # level 0..1, muted

    def __init__(self, parent=None):
        super().__init__(parent)
        self._endpoint = None
        self._level = 0.0
        self._muted = False
        self._polls = 0
        self.available = False
        self._acquire()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll)
        self._timer.start(POLL_MS)

    def _acquire(self):
        try:
            from pycaw.pycaw import AudioUtilities

            self._endpoint = AudioUtilities.GetSpeakers().EndpointVolume
            self.available = True
        except Exception as e:
            if self.available or self._endpoint is None:
                print(f"Volume control unavailable: {e}")
            self._endpoint = None
            self.available = False

    def _poll(self):
        self._polls += 1
        if self._endpoint is None or self._polls % REACQUIRE_EVERY == 0:
            self._acquire()
        if self._endpoint is None:
            return
        try:
            level = float(self._endpoint.GetMasterVolumeLevelScalar())
            muted = bool(self._endpoint.GetMute())
        except Exception:
            self._endpoint = None
            return
        if abs(level - self._level) > 0.004 or muted != self._muted:
            self._level, self._muted = level, muted
            self.changed.emit(level, muted)

    @property
    def level(self):
        return self._level

    @property
    def muted(self):
        return self._muted

    def set_level(self, level):
        level = min(max(level, 0.0), 1.0)
        if self._endpoint is None:
            return
        try:
            self._endpoint.SetMasterVolumeLevelScalar(level, None)
            if level > 0 and self._muted:
                self._endpoint.SetMute(0, None)
                self._muted = False
            self._level = level
            self.changed.emit(self._level, self._muted)
        except Exception as e:
            print(f"Could not set volume: {e}")
            self._endpoint = None

    def toggle_mute(self):
        if self._endpoint is None:
            return
        try:
            self._endpoint.SetMute(0 if self._muted else 1, None)
            self._muted = not self._muted
            self.changed.emit(self._level, self._muted)
        except Exception as e:
            print(f"Could not change mute: {e}")
            self._endpoint = None
