"""Adhkar: loading data/adhkar.json and picking one that fits the time of day."""
import json
import random
from datetime import datetime

from core import paths

LABELS = {
    "morning": ("أذكار الصباح", "Morning dhikr"),
    "evening": ("أذكار المساء", "Evening dhikr"),
    "tasbih": ("تسبيح", "Tasbih"),
}


def load_adhkar(path=None):
    """Return the list of adhkar items, or an empty list if the file cannot be read."""
    try:
        with open(path or paths.ADHKAR_JSON, "r", encoding="utf-8") as f:
            return json.load(f)["items"]
    except Exception as e:
        print(f"Warning: Failed to load adhkar data. Error: {e}")
        return []


def current_period(hour, config):
    """Return "morning", "evening" or None for the given hour of the day."""
    if config["morning_start_hour"] <= hour < config["morning_end_hour"]:
        return "morning"
    if config["evening_start_hour"] <= hour < config["evening_end_hour"]:
        return "evening"
    return None


def eligible_items(items, period):
    """Tasbihat fit any hour; morning and evening adhkar only fit their own period."""
    kinds = {"tasbih"}
    if period:
        kinds.update({period, "both"})
    return [item for item in items if item["kind"] in kinds]


class DhikrPicker:
    """Picks a random dhikr for the current time without repeating until the pool runs out."""

    def __init__(self, items, config, rng=None):
        self.items = items
        self.config = config
        self.rng = rng or random.Random()
        self.shown = []  # ids already shown, oldest first

    def pick(self, now=None):
        now = now or datetime.now()
        period = current_period(now.hour, self.config)
        pool = eligible_items(self.items, period)
        if not pool:
            return None

        fresh = [item for item in pool if item["id"] not in self.shown]
        if not fresh:
            # Everything in this pool was shown: start over, but never repeat the last one
            last = self.shown[-1] if self.shown else None
            self.shown = [last] if last else []
            fresh = [item for item in pool if item["id"] != last] or pool

        item = self.rng.choice(fresh)
        self.shown.append(item["id"])

        label_key = "tasbih" if item["kind"] == "tasbih" else period
        label_ar, label_en = LABELS[label_key]
        return dict(item, label_ar=label_ar, label_en=label_en)
