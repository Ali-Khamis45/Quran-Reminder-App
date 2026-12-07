"""Quran Reminder entry point.

Default mode is the glass island at the top of the screen. The classic window
and notification modes are still available with --mode gui / --mode notification.
"""
import argparse

from core.verses import load_config


def main():
    # Parse CLI Arguments (overrides JSON config if provided)
    parser = argparse.ArgumentParser(description="Quran Reminder Application")
    parser.add_argument("--mode", choices=["island", "gui", "notification"],
                        help="island (default), gui (classic window) or notification (toasts)")
    parser.add_argument("--ayah-interval", type=int, help="Island: minutes between ayahs (default 10)")
    parser.add_argument("--dhikr-interval", type=int, help="Island: minutes between adhkar (default 15)")
    parser.add_argument("--interval", type=int, help="Classic modes: minutes between verses (default 10)")
    parser.add_argument("--edition", type=str, help="API translation edition code (e.g. en.sahih)")
    parser.add_argument("--selection", choices=["sequential", "random"],
                        help="Classic modes: verse selection mode")
    parser.add_argument("--no-arabic", action="store_true", help="Do not show Arabic text")
    parser.add_argument("--no-english", action="store_true", help="Do not show English translation")
    args = parser.parse_args()

    # Load configuration
    config = load_config()

    # Apply CLI overrides
    if args.mode:
        config["mode"] = args.mode
    if args.ayah_interval:
        config["ayah_interval_minutes"] = args.ayah_interval
    if args.dhikr_interval:
        config["dhikr_interval_minutes"] = args.dhikr_interval
    if args.interval:
        config["interval_minutes"] = args.interval
    if args.edition:
        config["translation_edition"] = args.edition
    if args.selection:
        config["selection_mode"] = args.selection
    if args.no_arabic:
        config["show_arabic"] = False
    if args.no_english:
        config["show_english"] = False

    # Start the app mode (imports are local so each mode only needs its own packages)
    if config["mode"] == "gui":
        from core.legacy_modes import run_gui
        run_gui(config)
    elif config["mode"] == "notification":
        from core.legacy_modes import run_notification
        run_notification(config)
    else:
        from island.app import run_island
        run_island(config)


if __name__ == "__main__":
    main()
