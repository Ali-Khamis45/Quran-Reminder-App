"""Quran Island application: creates the window, the services and the tray icon."""
import faulthandler
import os
import signal
import sys

from PySide6.QtCore import QDir, QLockFile, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPainterPath, QPixmap, QRadialGradient
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from core import paths
from core.verses import save_setting
from island import autostart, theme
from island.services.media_session import MediaService
from island.services.scheduler import ReminderScheduler
from island.services.system_volume import SystemVolume
from island.window import IslandWindow, log


def make_app_icon(size=64):
    """A gold crescent on a dark glass disc."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    disc = QRectF(2, 2, size - 4, size - 4)
    shade = QRadialGradient(QPointF(size * 0.35, size * 0.28), size * 0.8)
    shade.setColorAt(0.0, QColor(58, 64, 86))
    shade.setColorAt(1.0, QColor(14, 16, 24))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(shade)
    painter.drawEllipse(disc)
    outer = QPainterPath()
    outer.addEllipse(QRectF(size * 0.20, size * 0.20, size * 0.60, size * 0.60))
    inner = QPainterPath()
    inner.addEllipse(QRectF(size * 0.34, size * 0.17, size * 0.52, size * 0.52))
    painter.fillPath(outer.subtracted(inner), theme.GOLD)
    painter.end()
    return QIcon(pixmap)


def build_tray(app, icon, scheduler, window):
    tray = QSystemTrayIcon(icon, app)
    tray.setToolTip("Quran Island")
    menu = QMenu()

    show_ayah = QAction("Show an ayah now", menu)
    show_ayah.triggered.connect(scheduler.request_ayah)
    menu.addAction(show_ayah)
    show_dhikr = QAction("Show a dhikr now", menu)
    show_dhikr.triggered.connect(scheduler.request_dhikr)
    menu.addAction(show_dhikr)
    menu.addSeparator()

    keep_open = QAction("Keep reminders on screen", menu)
    keep_open.setCheckable(True)
    keep_open.setChecked(bool(window.config.get("keep_reminders_open", True)))

    def toggle_keep_open(checked):
        window.set_keep_open(checked)
        save_setting("keep_reminders_open", bool(checked))

    keep_open.toggled.connect(toggle_keep_open)
    menu.addAction(keep_open)

    live_blur = QAction("Live blur behind the glass (heavier)", menu)
    live_blur.setCheckable(True)
    live_blur.setChecked(bool(window.config.get("glass_blur", False)))

    def toggle_blur(checked):
        window.set_blur(checked)
        save_setting("glass_blur", bool(checked))

    live_blur.toggled.connect(toggle_blur)
    menu.addAction(live_blur)

    start_with_windows = QAction("Start with Windows", menu)
    start_with_windows.setCheckable(True)
    start_with_windows.setChecked(autostart.is_enabled())

    def toggle_autostart(checked):
        if not autostart.set_enabled(checked):
            start_with_windows.setChecked(autostart.is_enabled())

    start_with_windows.toggled.connect(toggle_autostart)
    menu.addAction(start_with_windows)
    menu.addSeparator()

    quit_action = QAction("Quit", menu)
    quit_action.triggered.connect(lambda: log("Quit chosen in the tray menu"))
    quit_action.triggered.connect(app.quit)
    menu.addAction(quit_action)

    tray.setContextMenu(menu)
    tray.show()
    return tray, menu


def log_to_file_when_windowless():
    """Without a console (pythonw or the .exe) messages would vanish: keep them in island.log."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    try:
        log_file = open(os.path.join(paths.APP_DIR, "island.log"), "w", encoding="utf-8", buffering=1)
    except OSError:
        return
    sys.stdout = sys.stderr = log_file
    faulthandler.enable(log_file)   # a crash inside Qt or Windows leaves its trace here too


def run_island(config):
    log_to_file_when_windowless()
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Quran Island")
    app.setQuitOnLastWindowClosed(False)

    # Only one island at a time
    lock = QLockFile(os.path.join(QDir.tempPath(), "quran-island.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        print("Quran Island is already running.")
        return 0

    theme.load_fonts()
    icon = make_app_icon()
    app.setWindowIcon(icon)

    window = IslandWindow(config)
    media = MediaService()
    volume = SystemVolume()
    scheduler = ReminderScheduler(config)

    media.stateChanged.connect(window.set_media_state)
    window.bar.media.toggleRequested.connect(media.toggle)
    window.bar.media.nextRequested.connect(media.next)
    window.bar.media.previousRequested.connect(media.previous)

    volume.changed.connect(window.set_volume)
    window.bar.volume.levelRequested.connect(volume.set_level)
    window.bar.volume.muteRequested.connect(volume.toggle_mute)

    scheduler.reminderReady.connect(window.show_reminder)

    tray = build_tray(app, icon, scheduler, window)  # keep a reference so the icon stays alive

    def shutdown():
        log("Quran Island stopped")
        media.stop()
        window.shutdown()
        lock.unlock()

    app.aboutToQuit.connect(shutdown)

    # Let Ctrl+C in a console stop the app: Python only sees the signal while its own code runs
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    keep_python_awake = QTimer()
    keep_python_awake.timeout.connect(lambda: None)
    keep_python_awake.start(250)

    window.show()
    media.start()
    scheduler.start()
    log(f"Quran Island started: an ayah every {scheduler.ayah_timer.interval() // 60000} min, "
        f"a dhikr every {scheduler.dhikr_timer.interval() // 60000} min")
    exit_code = app.exec()
    del tray
    return exit_code
