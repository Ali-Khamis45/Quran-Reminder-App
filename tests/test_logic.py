"""Logic tests (no window is opened). Run from the project folder:

    .venv\\Scripts\\python -m unittest discover tests
"""
import math
import os
import random
import sys
import tempfile
import unittest
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import adhkar, verses
from island.backdrop import MOVING_STRIPS_PER_CORNER, strip_rects
from island.services.fullscreen import WS_MAXIMIZE, WS_THICKFRAME, is_maximized_window
from island.services.hijri import hijri_text, to_arabic_digits
from island.services.scheduler import ayah_reminder, dhikr_reminder, repeat_text_ar
from island.widgets.calendar import week_of

CONFIG = {
    "morning_start_hour": 4, "morning_end_hour": 12,
    "evening_start_hour": 15, "evening_end_hour": 21,
    "translation_edition": "en.sahih", "selection_mode": "sequential",
}


class AdhkarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = adhkar.load_adhkar()

    def test_data_is_complete(self):
        self.assertGreaterEqual(len(self.items), 40)
        for item in self.items:
            self.assertIn(item["kind"], {"morning", "evening", "both", "tasbih"})
            self.assertTrue(item["ar"].strip() and item["en"].strip(), item["id"])
            self.assertGreaterEqual(item["count"], 1)
        self.assertEqual(len({item["id"] for item in self.items}), len(self.items))

    def test_period_by_hour(self):
        expected = {3: None, 4: "morning", 7: "morning", 11: "morning", 12: None, 13: None,
                    15: "evening", 18: "evening", 20: "evening", 21: None, 23: None}
        for hour, period in expected.items():
            self.assertEqual(adhkar.current_period(hour, CONFIG), period, hour)

    def test_kinds_offered_at_each_time(self):
        def kinds_at(hour):
            period = adhkar.current_period(hour, CONFIG)
            return {item["kind"] for item in adhkar.eligible_items(self.items, period)}

        self.assertEqual(kinds_at(7), {"morning", "both", "tasbih"})
        self.assertEqual(kinds_at(18), {"evening", "both", "tasbih"})
        self.assertEqual(kinds_at(13), {"tasbih"})
        self.assertEqual(kinds_at(23), {"tasbih"})

    def test_picker_labels_and_no_repeats(self):
        picker = adhkar.DhikrPicker(self.items, CONFIG, random.Random(7))
        night = datetime(2026, 12, 7, 23, 0)
        pool_size = len(adhkar.eligible_items(self.items, None))
        picks = [picker.pick(night) for _ in range(pool_size * 3)]
        self.assertTrue(all(p["kind"] == "tasbih" and p["label_en"] == "Tasbih" for p in picks))
        # Every tasbih is shown once before any is shown again, and never twice in a row
        self.assertEqual(len({p["id"] for p in picks[:pool_size]}), pool_size)
        self.assertTrue(all(a["id"] != b["id"] for a, b in zip(picks, picks[1:])))

        morning = picker.pick(datetime(2026, 12, 7, 7, 0))
        self.assertIn(morning["label_en"], {"Morning dhikr", "Tasbih"})
        evening_picker = adhkar.DhikrPicker([i for i in self.items if i["kind"] == "both"], CONFIG, random.Random(1))
        self.assertEqual(evening_picker.pick(datetime(2026, 12, 7, 18, 0))["label_ar"], "أذكار المساء")
        self.assertIsNone(evening_picker.pick(datetime(2026, 12, 7, 23, 0)))


class ReminderTextTests(unittest.TestCase):
    def test_repeat_text(self):
        self.assertEqual(repeat_text_ar(1), "")
        self.assertEqual(repeat_text_ar(2), "مرتان")
        self.assertEqual(repeat_text_ar(3), "٣ مرات")
        self.assertEqual(repeat_text_ar(10), "١٠ مرات")
        self.assertEqual(repeat_text_ar(100), "١٠٠ مرة")

    def test_dhikr_reminder(self):
        reminder = dhikr_reminder({"ar": "a", "en": "b", "count": 3, "label_ar": "x", "label_en": "y"})
        self.assertEqual((reminder["type"], reminder["ref_en"], reminder["ref_ar"]), ("dhikr", "Repeat 3 times", "٣ مرات"))
        self.assertEqual(dhikr_reminder({"ar": "a", "en": "b", "count": 1, "label_ar": "x", "label_en": "y"})["ref_en"], "")

    def test_ayah_reference(self):
        verse = {"text_ar": "a", "text_en": "b", "surah_name_roman": "Al-Baqarah", "surah_num": 2, "ayah_num": 255}
        from_csv = ayah_reminder(dict(verse, surah_name_ar="البقرة"))
        self.assertEqual(from_csv["ref_ar"], "سورة البقرة • ٢٥٥")
        self.assertEqual(from_csv["ref_en"], "Al-Baqarah 2:255")
        self.assertEqual(from_csv["url"], "https://quran.com/2/255")
        from_api = ayah_reminder(dict(verse, surah_name_ar="سُورَةُ البَقَرَةِ"))
        self.assertEqual(from_api["ref_ar"], "سُورَةُ البَقَرَةِ • ٢٥٥")
        self.assertEqual(ayah_reminder(verse)["ref_ar"], "")


class CalendarTests(unittest.TestCase):
    def test_hijri_known_dates(self):
        self.assertEqual(hijri_text(date(2024, 3, 11))[1], "1 Ramadan 1445")
        self.assertEqual(hijri_text(date(2024, 7, 7))[1], "1 Muharram 1446")
        self.assertEqual(hijri_text(date(2024, 7, 7), offset_days=-1)[1], "30 Dhu al-Hijjah 1445")
        self.assertEqual(hijri_text(date(2024, 7, 7))[0], "١ محرم ١٤٤٦")
        self.assertEqual(to_arabic_digits(1448), "١٤٤٨")

    def test_week_strip(self):
        monday_first = week_of(date(2026, 12, 9), 0)      # a Wednesday
        self.assertEqual((monday_first[0], monday_first[-1]), (date(2026, 12, 7), date(2026, 12, 13)))
        saturday_first = week_of(date(2026, 12, 9), 5)
        self.assertEqual((saturday_first[0], saturday_first[-1]), (date(2026, 12, 5), date(2026, 12, 11)))
        sunday_first = week_of(date(2026, 12, 6), 6)      # a Sunday starts its own week
        self.assertEqual(sunday_first[0], date(2026, 12, 6))
        for week in (monday_first, saturday_first, sunday_first):
            self.assertEqual(len(week), 7)


class BlurStripTests(unittest.TestCase):
    def test_strips_stay_inside_the_rounded_outline(self):
        shapes = [(267, 45, 22), (835, 125, 37), (835, 600, 37), (500, 200, 100), (40, 30, 15)]
        for (w, h, r), per_corner in [(s, n) for s in shapes for n in (6, MOVING_STRIPS_PER_CORNER)]:
            rects = strip_rects(100, 50, w, h, r, per_corner)
            self.assertTrue(rects)
            self.assertLessEqual(len(rects), per_corner * 2 + 1)
            covered = 0
            for (x, y, rw, rh) in rects:
                self.assertTrue(rw > 0 and rh > 0)
                covered += rw * rh
                for cx in (x, x + rw - 1):
                    for cy in (y, y + rh - 1):
                        self.assertTrue(self._inside(cx - 100 + 0.5, cy - 50 + 0.5, w, h, r), (w, h, r, x, y, rw, rh))
            # No overlaps and most of the shape is covered
            cells = set()
            for (x, y, rw, rh) in rects:
                rows = set(range(y, y + rh))
                self.assertFalse(rows & cells)
                cells |= rows
            exact_area = w * h - (4 - math.pi) * r * r
            self.assertGreater(covered / exact_area, 0.80 if per_corner == 6 else 0.70)

    def test_square_corners_use_one_rectangle(self):
        self.assertEqual(strip_rects(0, 0, 100, 40, 0), [(0, 0, 100, 40)])
        self.assertEqual(strip_rects(0, 0, 0, 40, 10), [])

    @staticmethod
    def _inside(px, py, w, h, r):
        """Is the point inside a w x h rectangle with corner radius r (with half a pixel of slack)?"""
        cx = min(max(px, r), w - r)
        cy = min(max(py, r), h - r)
        return math.hypot(px - cx, py - cy) <= r + 0.75


class MediaServiceTests(unittest.TestCase):
    """A real player must be reported even if an optional detail cannot be read."""

    class _Raises:
        def __get__(self, obj, owner):
            raise ModuleNotFoundError("No module named 'winrt.windows.media'")

    def _service_with_session(self, playback_type_fails):
        import asyncio
        from datetime import timedelta, timezone
        from types import SimpleNamespace
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status
        from island.services.media_session import MediaService

        class Info:
            playback_status = Status.PLAYING
            controls = SimpleNamespace(is_play_pause_toggle_enabled=True, is_play_enabled=True, is_pause_enabled=True,
                                       is_next_enabled=True, is_previous_enabled=False)
            playback_type = self._Raises() if playback_type_fails else 2

        async def properties():
            return SimpleNamespace(title="Song", artist="Artist", thumbnail=None, playback_type=None)

        session = SimpleNamespace(
            source_app_user_model_id="Spotify.exe",
            get_playback_info=lambda: Info(),
            try_get_media_properties_async=properties,
            get_timeline_properties=lambda: SimpleNamespace(
                position=timedelta(seconds=30), start_time=timedelta(0), end_time=timedelta(seconds=200),
                last_updated_time=datetime.now(timezone.utc) - timedelta(seconds=5)),
        )
        service = MediaService()
        service._manager = SimpleNamespace(get_current_session=lambda: session)
        return asyncio.run(service._read_state())

    def test_player_is_reported_when_type_cannot_be_read(self):
        state = self._service_with_session(playback_type_fails=True)
        self.assertTrue(state.available and state.playing)
        self.assertEqual((state.title, state.artist, state.app_id), ("Song", "Artist", "Spotify.exe"))
        self.assertTrue(state.can_toggle and state.can_next and not state.can_previous)
        self.assertFalse(state.is_video)
        self.assertAlmostEqual(state.position, 35, delta=1.5)   # moved forward to "now"
        self.assertEqual(state.duration, 200)

    def test_video_is_detected(self):
        self.assertTrue(self._service_with_session(playback_type_fails=False).is_video)

    def test_media_type_package_is_installed(self):
        import winrt.windows.media  # noqa: F401  (needed to read music/video from a real session)


class FullscreenTests(unittest.TestCase):
    def test_a_maximized_window_is_not_a_fullscreen_app(self):
        # With an auto-hiding taskbar a maximized window covers the whole monitor too
        self.assertTrue(is_maximized_window(WS_MAXIMIZE | WS_THICKFRAME | 0x10000000))
        self.assertFalse(is_maximized_window(0x90000000))               # borderless popup: video, game
        self.assertFalse(is_maximized_window(WS_MAXIMIZE | 0x90000000))  # fullscreen without a frame


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self._saved = verses.DEFAULT_CONFIG_FILE
        self._tmp = tempfile.TemporaryDirectory()
        verses.DEFAULT_CONFIG_FILE = os.path.join(self._tmp.name, "config.json")

    def tearDown(self):
        verses.DEFAULT_CONFIG_FILE = self._saved
        self._tmp.cleanup()

    def test_island_defaults(self):
        config = verses.load_config()
        self.assertEqual((config["ayah_interval_minutes"], config["dhikr_interval_minutes"]), (10, 15))
        self.assertFalse(config["glass_blur"])            # live blur loads the compositor: opt-in
        self.assertTrue(config["keep_reminders_open"])    # a reminder waits for its "done" button

    def test_save_setting_changes_one_key_only(self):
        verses.load_config()                               # writes the defaults
        verses.save_setting("ayah_interval_minutes", 3)
        self.assertTrue(verses.save_setting("keep_reminders_open", False))
        config = verses.load_config()
        self.assertFalse(config["keep_reminders_open"])
        self.assertEqual(config["ayah_interval_minutes"], 3)
        self.assertEqual(config["dhikr_interval_minutes"], 15)

    def test_save_setting_without_a_config_file(self):
        self.assertTrue(verses.save_setting("glass_blur", True))
        self.assertTrue(verses.load_config()["glass_blur"])


class VerseTests(unittest.TestCase):
    def setUp(self):
        self._saved = (verses.PROGRESS_FILE, verses.fetch_ayah_online, verses.DATA_FILE)
        self._tmp = tempfile.TemporaryDirectory()
        verses.PROGRESS_FILE = os.path.join(self._tmp.name, "last_read.txt")
        verses.fetch_ayah_online = lambda number, edition: None   # no network in tests

    def tearDown(self):
        verses.PROGRESS_FILE, verses.fetch_ayah_online, verses.DATA_FILE = self._saved
        self._tmp.cleanup()

    def _progress(self):
        with open(verses.PROGRESS_FILE) as f:
            return f.read()

    def test_sequential_uses_the_csv_and_advances(self):
        with open(verses.PROGRESS_FILE, "w") as f:
            f.write("7")
        verse = verses.get_verse(CONFIG)
        self.assertEqual((verse["surah_num"], verse["ayah_num"], verse["surah_name_ar"]), (2, 1, "البقرة"))
        self.assertEqual(self._progress(), "8")

    def test_wraps_after_the_last_verse(self):
        with open(verses.PROGRESS_FILE, "w") as f:
            f.write("6235")
        verse = verses.get_verse(CONFIG)
        self.assertEqual((verse["surah_num"], verse["ayah_num"]), (114, 6))
        self.assertEqual(self._progress(), "0")

    def test_random_override_leaves_progress_alone(self):
        with open(verses.PROGRESS_FILE, "w") as f:
            f.write("7")
        asked = []
        verses.fetch_ayah_online = lambda number, edition: asked.append(number) or None
        for _ in range(5):
            self.assertTrue(verses.get_verse(CONFIG, selection_mode="random")["text_ar"])
        self.assertEqual(self._progress(), "7")
        self.assertTrue(all(1 <= n <= verses.TOTAL_AYAHS for n in asked) and len(set(asked)) > 1)

    def test_static_fallback_when_nothing_is_available(self):
        with open(verses.PROGRESS_FILE, "w") as f:
            f.write("7")
        verses.DATA_FILE = os.path.join(self._tmp.name, "missing.csv")
        self.assertIn(verses.get_verse(CONFIG), verses.STATIC_FALLBACKS)
        self.assertEqual(self._progress(), "7")


if __name__ == "__main__":
    unittest.main()
