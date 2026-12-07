"""Hijri date text (Umm al-Qura calendar)."""
from datetime import date, timedelta

ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def to_arabic_digits(value):
    return str(value).translate(ARABIC_DIGITS)


def hijri_text(day=None, offset_days=0):
    """Return (arabic, english) text for the Hijri date of the given Gregorian day.

    offset_days shifts the result for places whose moon sighting differs by a day.
    Returns ("", "") if the date cannot be converted.
    """
    try:
        from hijridate import Gregorian

        day = (day or date.today()) + timedelta(days=offset_days)
        hijri = Gregorian(day.year, day.month, day.day).to_hijri()
        arabic = f"{to_arabic_digits(hijri.day)} {hijri.month_name('ar')} {to_arabic_digits(hijri.year)}"
        english = f"{hijri.day} {hijri.month_name('en')} {hijri.year}"
        return arabic, english
    except Exception as e:
        print(f"Hijri date unavailable: {e}")
        return "", ""
