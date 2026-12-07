"""Configuration and Quran verse retrieval (online API, local CSV, static fallback)."""
import os
import csv
import json
import random
import urllib.request

from core import paths

# Constants
DEFAULT_CONFIG_FILE = paths.CONFIG_FILE
PROGRESS_FILE = paths.PROGRESS_FILE
DATA_FILE = paths.QURAN_CSV
API_BASE_URL = "https://api.alquran.cloud/v1"
ARABIC_EDITION = "quran-uthmani"
TOTAL_AYAHS = 6236

# Standard fallbacks if offline and CSV is missing
STATIC_FALLBACKS = [
    {
        "text_ar": "أَلَا بِذِكْرِ اللَّهِ تَطْمَئِنُّ الْقُلُوبُ",
        "text_en": "Verily, in the remembrance of Allah do hearts find rest.",
        "surah_name_roman": "Ar-Ra'd",
        "surah_name_en": "The Thunder",
        "surah_num": 13,
        "ayah_num": 28
    },
    {
        "text_ar": "فَاذْكُرُونِي أَذْكُرْكُمْ وَاشْكُرُوا لِي وَلَا تَكْفُرُون",
        "text_en": "So remember Me; I will remember you. And be grateful to Me and do not deny Me.",
        "surah_name_roman": "Al-Baqarah",
        "surah_name_en": "The Cow",
        "surah_num": 2,
        "ayah_num": 152
    },
    {
        "text_ar": "وَإِذَا سَأَلَكَ عِبَادِي عَنِّي فَإِنِّي قَرِيبٌ ۖ أُجِيبُ دَعْوَةَ الدَّاعِ إِذَا دَعَانِ",
        "text_en": "And when My servants ask you concerning Me, indeed I am near. I respond to the invocation of the supplicant when he calls upon Me.",
        "surah_name_roman": "Al-Baqarah",
        "surah_name_en": "The Cow",
        "surah_num": 2,
        "ayah_num": 186
    },
    {
        "text_ar": "إِنَّ مَعَ الْعُسْرِ يُسْرًا",
        "text_en": "Indeed, with hardship [will be] ease.",
        "surah_name_roman": "Ash-Sharh",
        "surah_name_en": "The Relief",
        "surah_num": 94,
        "ayah_num": 6
    }
]

def load_config():
    """Load configuration from config.json or return default settings."""
    default_config = {
        "mode": "island",  # "island", "gui" or "notification"
        "translation_edition": "en.sahih",
        "show_arabic": True,
        "show_english": True,

        # Island mode
        "ayah_interval_minutes": 10,
        "dhikr_interval_minutes": 15,
        "reminder_display_seconds": 25,
        # True: a reminder stays until you press its "done" button or the next one arrives.
        # False: it closes by itself after reminder_display_seconds
        "keep_reminders_open": True,
        "morning_start_hour": 4,
        "morning_end_hour": 12,
        "evening_start_hour": 15,
        "evening_end_hour": 21,
        "hijri_offset_days": 0,
        "hide_in_fullscreen": True,
        # Live blur of what is behind the island. Off by default: Windows then redraws the
        # desktop on every screen refresh, which costs a good part of a CPU core all the time
        "glass_blur": False,

        # Classic window / notification modes
        "interval_minutes": 10,
        "selection_mode": "sequential"  # "sequential" or "random"
    }
    
    if os.path.exists(DEFAULT_CONFIG_FILE):
        try:
            with open(DEFAULT_CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                # Merge missing defaults
                for key, val in default_config.items():
                    if key not in config:
                        config[key] = val
                return config
        except Exception as e:
            print(f"Warning: Failed to load {DEFAULT_CONFIG_FILE}. Using defaults. Error: {e}")
            
    # Save default config if not existing
    try:
        with open(DEFAULT_CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(default_config, f, indent=4)
    except Exception as e:
        print(f"Warning: Failed to write default config.json. Error: {e}")
        
    return default_config


def save_setting(key, value):
    """Change one setting in config.json, leaving the rest of the file as it is."""
    try:
        with open(DEFAULT_CONFIG_FILE, 'r', encoding='utf-8') as f:
            stored = json.load(f)
    except (OSError, ValueError):
        stored = {}
    stored[key] = value
    try:
        with open(DEFAULT_CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(stored, f, indent=4)
        return True
    except OSError as e:
        print(f"Warning: could not save {key} to config.json. Error: {e}")
        return False

def get_fallback_ayah():
    """Select a random verse from static fallback database."""
    return random.choice(STATIC_FALLBACKS)

def fetch_ayah_online(ayah_number, edition="en.sahih"):
    """Fetch one verse (Arabic text + translation) from api.alquran.cloud.

    ayah_number is the global verse number (1 to 6236).
    """
    try:
        url = f"{API_BASE_URL}/ayah/{ayah_number}/editions/{ARABIC_EDITION},{edition}"
        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode('utf-8'))

        if data.get("code") != 200:
            return None

        # Match the returned editions by identifier rather than by position
        editions = {item["edition"]["identifier"]: item for item in data["data"]}
        arabic_data = editions.get(ARABIC_EDITION)
        translation_data = editions.get(edition)
        if not arabic_data or not translation_data:
            return None

        return {
            # Some verses come with a leading byte-order mark; it is not part of the text
            "text_ar": arabic_data["text"].lstrip("\ufeff"),
            "text_en": translation_data["text"],
            "surah_name_ar": arabic_data["surah"].get("name", ""),
            "surah_name_roman": translation_data["surah"]["englishName"],
            "surah_name_en": translation_data["surah"]["englishNameTranslation"],
            "surah_num": translation_data["surah"]["number"],
            "ayah_num": translation_data["numberInSurah"]
        }

    except Exception as e:
        print(f"Note: API fetch failed ({e}). Falling back to local/static data.")
        return None

def fetch_ayah_offline(index):
    """Load one verse from the local CSV dataset by its 0-based position."""
    if not os.path.exists(DATA_FILE):
        print(f"Warning: Local dataset not found at {DATA_FILE}.")
        return None

    try:
        with open(DATA_FILE, 'r', encoding='utf-8', newline='') as f:
            for row_index, row in enumerate(csv.DictReader(f)):
                if row_index == index:
                    return {
                        "text_ar": row.get('ayah_ar', ''),
                        "text_en": row.get('ayah_en', ''),
                        "surah_name_ar": row.get('surah_name_ar', ''),
                        "surah_name_roman": row.get('surah_name_roman', ''),
                        "surah_name_en": row.get('surah_name_en', ''),
                        "surah_num": int(row.get('surah_no', 1)),
                        "ayah_num": int(row.get('ayah_no_surah', 1))
                    }
        return None

    except Exception as e:
        print(f"Error reading CSV database: {e}")
        return None

def read_progress():
    """Return the 0-based position of the next verse to show in sequential mode."""
    try:
        with open(PROGRESS_FILE, 'r', encoding='utf-8') as pf:
            index = int(pf.read().strip())
    except (OSError, ValueError):
        return 0
    return index if 0 <= index < TOTAL_AYAHS else 0

def save_progress(index):
    """Store the position of the next verse to show, wrapping after the last verse."""
    try:
        with open(PROGRESS_FILE, 'w', encoding='utf-8') as pf:
            pf.write(str(index % TOTAL_AYAHS))
    except Exception as e:
        print(f"Warning: Failed to save progress index. Error: {e}")

def get_verse(config, selection_mode=None):
    """Retrieve a verse using online fetch with offline CSV and static fallbacks.

    selection_mode overrides the configured "sequential"/"random" choice when given.
    """
    sequential = (selection_mode or config.get("selection_mode")) == "sequential"
    index = read_progress() if sequential else random.randrange(TOTAL_AYAHS)

    # Try the online API first, then the same verse from the local CSV
    verse = fetch_ayah_online(index + 1, config["translation_edition"])
    if not verse:
        verse = fetch_ayah_offline(index)

    # Final hardcoded static fallback (progress is not advanced)
    if not verse:
        return get_fallback_ayah()

    if sequential:
        save_progress(index + 1)
    return verse

def get_interval_seconds(config):
    """Time between verses in seconds (at least one minute)."""
    return max(60, config["interval_minutes"] * 60)
