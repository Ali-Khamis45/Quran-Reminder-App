"""Where the app finds its bundled data and where it keeps the user's files."""
import os
import sys

if getattr(sys, "frozen", False):
    # Packaged .exe: settings live next to the .exe, bundled data inside the package
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
    RESOURCE_DIR = getattr(sys, "_MEIPASS", APP_DIR)
else:
    APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    RESOURCE_DIR = APP_DIR

CONFIG_FILE = os.path.join(APP_DIR, "config.json")
PROGRESS_FILE = os.path.join(APP_DIR, "last_read.txt")
QURAN_CSV = os.path.join(RESOURCE_DIR, "data", "quran_dataset.csv")
ADHKAR_JSON = os.path.join(RESOURCE_DIR, "data", "adhkar.json")
ASSETS_DIR = os.path.join(RESOURCE_DIR, "island", "assets")
