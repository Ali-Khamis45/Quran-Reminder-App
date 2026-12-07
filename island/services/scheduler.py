"""Produces the reminders: a random ayah and a random dhikr, each on its own timer."""
import threading
import unicodedata

from PySide6.QtCore import QObject, QTimer, Signal

from core.adhkar import DhikrPicker, load_adhkar
from core.verses import get_verse
from island.services.hijri import to_arabic_digits

FIRST_AYAH_DELAY_MS = 4000


def _without_marks(text):
    return "".join(ch for ch in unicodedata.normalize("NFD", text) if not unicodedata.combining(ch))


def repeat_text_ar(count):
    if count <= 1:
        return ""
    if count == 2:
        return "مرتان"
    return f"{to_arabic_digits(count)} {'مرات' if count <= 10 else 'مرة'}"


def ayah_reminder(verse):
    """Turn a verse dict from core.verses into the reminder shown by the island."""
    name_ar = (verse.get("surah_name_ar") or "").strip()
    # The API already says "سورة ..."; the local dataset has the bare name
    if name_ar and not _without_marks(name_ar).startswith("سورة"):
        name_ar = "سورة " + name_ar
    ref_ar = f"{name_ar} • {to_arabic_digits(verse['ayah_num'])}" if name_ar else ""
    ref_en = f"{verse['surah_name_roman']} {verse['surah_num']}:{verse['ayah_num']}"
    return {
        "type": "ayah",
        "label_ar": "آية",
        "label_en": "Ayah",
        "ar": verse.get("text_ar", ""),
        "en": verse.get("text_en", ""),
        "ref_ar": ref_ar,
        "ref_en": ref_en,
        "url": f"https://quran.com/{verse['surah_num']}/{verse['ayah_num']}",
    }


def dhikr_reminder(item):
    count = item.get("count", 1)
    return {
        "type": "dhikr",
        "label_ar": item["label_ar"],
        "label_en": item["label_en"],
        "ar": item["ar"],
        "en": item["en"],
        "ref_ar": repeat_text_ar(count),
        "ref_en": f"Repeat {count} times" if count > 1 else "",
        "url": "",
    }


class ReminderScheduler(QObject):
    reminderReady = Signal(object)   # reminder dict
    _ayahFetched = Signal(object)    # verse dict, from the worker thread

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.picker = DhikrPicker(load_adhkar(), config)
        self._fetching = False
        self._ayahFetched.connect(self._on_ayah)

        self.ayah_timer = QTimer(self)
        self.ayah_timer.timeout.connect(self.request_ayah)
        self.dhikr_timer = QTimer(self)
        self.dhikr_timer.timeout.connect(self.request_dhikr)

    def start(self):
        self.ayah_timer.start(self._minutes_to_ms("ayah_interval_minutes", 10))
        self.dhikr_timer.start(self._minutes_to_ms("dhikr_interval_minutes", 15))
        QTimer.singleShot(FIRST_AYAH_DELAY_MS, self.request_ayah)

    def _minutes_to_ms(self, key, default):
        minutes = self.config.get(key) or default
        return int(max(1, minutes) * 60 * 1000)

    def request_ayah(self):
        """Fetch a random ayah off the GUI thread (the API call can take a few seconds)."""
        if self._fetching:
            return
        self._fetching = True
        threading.Thread(target=self._fetch_ayah, name="ayah-fetch", daemon=True).start()

    def _fetch_ayah(self):
        try:
            verse = get_verse(self.config, selection_mode="random")
        except Exception as e:
            print(f"Could not get a verse: {e}")
            verse = None
        self._ayahFetched.emit(verse)

    def _on_ayah(self, verse):
        self._fetching = False
        if verse:
            self.reminderReady.emit(ayah_reminder(verse))

    def request_dhikr(self):
        item = self.picker.pick()
        if item:
            self.reminderReady.emit(dhikr_reminder(item))
