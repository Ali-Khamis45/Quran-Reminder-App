"""Sizes, colours and fonts of the island (all sizes in logical pixels)."""
import os

from PySide6.QtGui import QColor, QFont, QFontDatabase

from core import paths

# --- Geometry
TOP_MARGIN = 8            # gap between the top of the screen and the island
PILL_W, PILL_H = 214, 36
BAR_W, BAR_H = 668, 100
BAR_RADIUS = 30
REMINDER_MAX_H = 380      # tallest reminder panel before it scrolls
CANVAS_PAD = 28           # transparent room around the island for its shadow
CANVAS_W = BAR_W + CANVAS_PAD * 2
CANVAS_H = TOP_MARGIN + BAR_H + REMINDER_MAX_H + CANVAS_PAD

# --- Colours
TEXT = QColor(255, 255, 255, 240)
TEXT_DIM = QColor(255, 255, 255, 158)
TEXT_FAINT = QColor(255, 255, 255, 96)
ACCENT = QColor(124, 200, 255)       # ice blue: controls, today
GOLD = QColor(240, 208, 140)         # reminders, Friday
DIVIDER = QColor(255, 255, 255, 30)
CONTROL_BG = QColor(255, 255, 255, 26)
CONTROL_BG_HOVER = QColor(255, 255, 255, 52)

# --- Fonts
UI_FAMILY = "Segoe UI"
_families = {"quran": "Traditional Arabic", "arabic": "Traditional Arabic"}


def load_fonts():
    """Register the bundled Arabic fonts. Falls back to a Windows font if a file is missing."""
    for key, filename in (("quran", "AmiriQuran.ttf"), ("arabic", "Amiri-Regular.ttf"), (None, "Amiri-Bold.ttf")):
        font_id = QFontDatabase.addApplicationFont(os.path.join(paths.ASSETS_DIR, "fonts", filename))
        names = QFontDatabase.applicationFontFamilies(font_id) if font_id != -1 else []
        if key and names:
            _families[key] = names[0]


def ui_font(pixel_size, weight=QFont.Weight.Medium):
    font = QFont(UI_FAMILY)
    font.setPixelSize(pixel_size)
    font.setWeight(weight)
    return font


def arabic_font(pixel_size, quran=False, bold=False):
    font = QFont(_families["quran" if quran else "arabic"])
    font.setPixelSize(pixel_size)
    font.setBold(bold)
    return font
