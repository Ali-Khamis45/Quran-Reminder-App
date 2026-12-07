"""What is playing on the PC, and play/pause/next/previous for it.

Uses Windows' system media session (the same source as the volume flyout), so it
covers any app that reports to Windows: Spotify, browsers playing video or audio,
most media players. Runs on its own thread; results arrive as Qt signals.
"""
import asyncio
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone

from PySide6.QtCore import QObject, Signal

POLL_SECONDS = 1.0


@dataclass
class MediaState:
    available: bool = False       # a media session exists
    playing: bool = False
    title: str = ""
    artist: str = ""
    app_id: str = ""
    is_video: bool = False
    can_toggle: bool = False
    can_next: bool = False
    can_previous: bool = False
    position: float = 0.0         # seconds
    duration: float = 0.0         # seconds, 0 when unknown
    thumbnail: bytes = field(default=b"", repr=False, compare=False)
    track_key: tuple = ()         # changes when the track changes


class MediaService(QObject):
    """Polls the current media session and forwards control commands to it."""

    stateChanged = Signal(object)  # MediaState

    def __init__(self, parent=None):
        super().__init__(parent)
        self._loop = None
        self._stop = None
        self._thread = threading.Thread(target=self._run, name="media-session", daemon=True)
        self._session = None
        self._last = MediaState()
        self._last_error = None
        self._thumbnail_key = None
        self._thumbnail = b""

    def start(self):
        self._thread.start()

    def stop(self):
        if self._loop and self._stop:
            self._loop.call_soon_threadsafe(self._stop.set)

    # --- commands (safe to call from the GUI thread)
    def toggle(self):
        self._submit("try_toggle_play_pause_async")

    def next(self):
        self._submit("try_skip_next_async")

    def previous(self):
        self._submit("try_skip_previous_async")

    def _submit(self, method):
        if self._loop:
            asyncio.run_coroutine_threadsafe(self._command(method), self._loop)

    async def _command(self, method):
        session = self._session
        if session is None:
            return
        try:
            await getattr(session, method)()
        except Exception as e:
            print(f"Media command failed: {e}")
        await self._poll_once()

    # --- worker thread
    def _run(self):
        try:
            asyncio.run(self._main())
        except Exception as e:
            print(f"Media session service stopped: {e}")
            self.stateChanged.emit(MediaState())

    async def _main(self):
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager

        self._loop = asyncio.get_running_loop()
        self._stop = asyncio.Event()
        self._manager = await Manager.request_async()
        while not self._stop.is_set():
            await self._poll_once()
            try:
                await asyncio.wait_for(self._stop.wait(), POLL_SECONDS)
            except asyncio.TimeoutError:
                pass

    async def _poll_once(self):
        try:
            state = await self._read_state()
            self._last_error = None
        except Exception as e:
            # Sessions can vanish between calls; treat it as "nothing playing".
            # Log each distinct problem once, so a lasting fault is visible but does not flood the log.
            message = f"{type(e).__name__}: {e}"
            if message != self._last_error:
                self._last_error = message
                print(f"Media session read failed: {message}")
            state = MediaState()
        if state != self._last or state.thumbnail != self._last.thumbnail:
            self._last = state
            self.stateChanged.emit(state)

    async def _read_state(self):
        from winrt.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status,
        )

        session = self._manager.get_current_session()
        self._session = session
        if session is None:
            return MediaState()

        info = session.get_playback_info()
        controls = info.controls
        props = await session.try_get_media_properties_async()
        timeline = session.get_timeline_properties()

        title = props.title or ""
        artist = props.artist or ""
        app_id = session.source_app_user_model_id or ""
        track_key = (app_id, title, artist)

        if track_key != self._thumbnail_key:
            self._thumbnail = await self._read_thumbnail(props)
            # Some apps publish the cover a moment after the title: retry while it is empty
            self._thumbnail_key = track_key if self._thumbnail else None

        playing = info.playback_status == Status.PLAYING
        duration = max(timeline.end_time.total_seconds() - timeline.start_time.total_seconds(), 0.0)
        position = max(timeline.position.total_seconds(), 0.0)
        if playing and duration:
            # The reported position is only as fresh as its timestamp: move it forward to now
            elapsed = (datetime.now(timezone.utc) - timeline.last_updated_time).total_seconds()
            if 0 < elapsed < duration:
                position = min(position + elapsed, duration)

        return MediaState(
            available=True,
            playing=playing,
            title=title,
            artist=artist,
            app_id=app_id,
            is_video=self._is_video(info, props),
            can_toggle=bool(controls.is_play_pause_toggle_enabled or controls.is_play_enabled
                            or controls.is_pause_enabled),
            can_next=bool(controls.is_next_enabled),
            can_previous=bool(controls.is_previous_enabled),
            position=position,
            duration=duration,
            thumbnail=self._thumbnail,
            track_key=track_key,
        )

    @staticmethod
    def _is_video(info, props):
        """Music or video? Only decides which placeholder icon is drawn, so it must never fail the read."""
        try:
            playback_type = info.playback_type if info.playback_type is not None else props.playback_type
            return playback_type is not None and int(playback_type) == 2  # MediaPlaybackType.Video
        except Exception:
            return False

    async def _read_thumbnail(self, props):
        reference = props.thumbnail
        if reference is None:
            return b""
        try:
            from winrt.windows.storage.streams import DataReader

            stream = await reference.open_read_async()
            size = stream.size
            if not size or size > 8 * 1024 * 1024:
                return b""
            reader = DataReader(stream)
            await reader.load_async(size)
            data = bytearray(size)
            reader.read_bytes(data)
            return bytes(data)
        except Exception as e:
            print(f"Cover art could not be read: {e}")
            return b""
