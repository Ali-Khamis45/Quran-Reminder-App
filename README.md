# Quran Island

A small glass island that sits at the top of your Windows desktop. It shows the time and what you are listening to. Every 10 minutes it opens by itself with an ayah, and every 15 minutes with a dhikr, in Arabic with the English meaning underneath.

![An ayah opening in the island, then closing](docs/images/reminder.gif)

**[Download for Windows](https://github.com/Ali-Khamis45/Quran-Reminder-App/releases/latest/download/QuranIsland-windows-x64.zip)** (43 MB zip, Windows 10 or 11, 64-bit, no Python needed)

Prefer to run the code yourself? See [Run from source](#run-from-source).

## Contents

- [What it does](#what-it-does)
- [Install](#install)
- [Using it](#using-it)
- [Settings](#settings)
- [How it works](#how-it-works)
- [Performance](#performance)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Sources and licences](#sources-and-licences)

## What it does

The island has three shapes and animates between them.

| Shape | When you see it | What it shows |
| :--- | :--- | :--- |
| Pill | Most of the time | The time, plus the track title while something is playing (the date otherwise) |
| Bar | Your mouse is on the pill | Now playing with cover art and controls, this week and the Hijri date, the clock, a volume slider |
| Reminder | An ayah or dhikr is due | The bar, and under it the Arabic text, the English meaning and the reference |

At rest it is a pill 214 pixels wide:

![The pill](docs/images/pill.png)

Rest the cursor on it and it opens into the bar. Move away and it closes again.

![Hovering opens the bar](docs/images/hover.gif)

### Ayahs

Every 10 minutes the island picks a random ayah out of the 6,236 in the Quran. The Arabic (Uthmani script) and the English translation come from the [Al Quran Cloud API](https://alquran.cloud/api). With no internet connection the same ayah is read from the Quran file that ships with the app, so reminders keep working offline. One ayah is also shown a few seconds after the app starts.

![An ayah in the island](docs/images/ayah.png)

### Adhkar

Every 15 minutes you get a dhikr, chosen by the time of day:

- 04:00 to 12:00: morning adhkar and tasbihat
- 15:00 to 21:00: evening adhkar and tasbihat
- any other hour: tasbihat only

The set has 45 entries. Nothing repeats until every entry that fits the current time has been shown. When a dhikr is meant to be said several times, the count appears under it.

![A morning dhikr in the island](docs/images/dhikr.png)

### Now playing, volume, calendar

The bar shows whatever is playing through Windows' media controls. That covers Spotify, YouTube and other audio or video in Chrome, Edge and Firefox, and most desktop players. You can pause, skip back and skip forward. The slider on the right sets the system volume (drag it or use the mouse wheel) and the speaker icon mutes.

The middle of the bar shows the current week with today marked, the Gregorian month, and the Hijri date from the Umm al-Qura calendar.

### It stays out of your way

The island never takes keyboard focus, so typing continues in whatever app you were using. Clicks on the empty space around it go to the window underneath. While a fullscreen app (a video, a game, a presentation) is in front, the island hides itself, and any reminder that arrives during that time is shown when you come back.

## Install

### Download the app

1. Download [QuranIsland-windows-x64.zip](https://github.com/Ali-Khamis45/Quran-Reminder-App/releases/latest/download/QuranIsland-windows-x64.zip).
2. Unzip it anywhere. Keep `QuranIsland.exe` and the `_internal` folder next to each other.
3. Run `QuranIsland.exe`.

The island appears at the top centre of your main screen, and a crescent icon appears in the system tray.

The exe is not code-signed. Windows SmartScreen may show "Windows protected your PC" the first time you run it. Choose **More info**, then **Run anyway**. If you would rather not trust a prebuilt binary, run from source instead; you get the same app.

### Run from source

You need Windows 10 or 11 and Python 3.11 or newer.

```powershell
git clone https://github.com/Ali-Khamis45/Quran-Reminder-App.git
cd Quran-Reminder-App
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Then double-click `Quran Island.bat`, or start it from a terminal:

```powershell
.venv\Scripts\python main.py
```

The `.bat` launcher uses `pythonw`, so no console window stays open.

## Using it

### Hover

The bar opens 40 ms after the cursor comes to rest on the pill. That short wait is deliberate: a cursor that only passes over the pill on its way somewhere else does not open it. The bar closes about a quarter of a second after you leave. If you are dragging the volume slider and the cursor wanders off the island, the bar stays open until you release the mouse button.

### Reminders

They open on their own. You never have to hover for them.

A reminder stays until you press the round ✓ button in its top-right corner, and then the island shrinks back to the pill. Clicking anywhere on the text does the same. If you are away from the keyboard, the next reminder replaces the one that is still open, so they do not pile up. Long texts scroll with the mouse wheel.

### Tray menu

Right-click the crescent icon in the system tray:

![The tray menu](docs/images/tray-menu.png)

| Item | What it does |
| :--- | :--- |
| Show an ayah now | Fetches and shows a random ayah immediately |
| Show a dhikr now | Shows a dhikr for the current time of day |
| Keep reminders on screen | On (default): a reminder waits for the ✓ button. Off: it closes by itself after about 25 seconds, longer for long texts |
| Live blur behind the glass (heavier) | Blurs whatever is behind the island. Off by default, see [Performance](#performance) |
| Start with Windows | Launches the island when you sign in |
| Quit | Closes the app |

## Settings

The tray menu covers the common switches. Everything else lives in `config.json`, which is created on first launch next to `main.py` (or next to `QuranIsland.exe`). Restart the island after you edit it.

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `ayah_interval_minutes` | `10` | Minutes between ayahs. Minimum 1 |
| `dhikr_interval_minutes` | `15` | Minutes between adhkar. Minimum 1 |
| `keep_reminders_open` | `true` | `true`: a reminder stays until you press ✓ or the next one arrives. `false`: it closes by itself |
| `reminder_display_seconds` | `25` | Reading time for a short reminder; longer texts get more. With `keep_reminders_open` off, the reminder closes after this. With it on, the next reminder will not replace the current one before this time has passed |
| `translation_edition` | `"en.sahih"` | English translation for ayahs. Other Al Quran Cloud editions work too, for example `"en.yusufali"` or `"en.pickthall"` |
| `show_arabic`, `show_english` | `true` | Turn either language off |
| `morning_start_hour`, `morning_end_hour` | `4`, `12` | When morning adhkar are shown |
| `evening_start_hour`, `evening_end_hour` | `15`, `21` | When evening adhkar are shown |
| `hijri_offset_days` | `0` | Set `-1` or `1` if the local moon sighting differs from Umm al-Qura |
| `hide_in_fullscreen` | `true` | Hide the island while a fullscreen app is in front |
| `glass_blur` | `false` | Live blur behind the island |
| `mode` | `"island"` | `"gui"` and `"notification"` select the [classic modes](#classic-modes) |

Command-line flags override the file for one run:

```powershell
.venv\Scripts\python main.py --ayah-interval 5 --dhikr-interval 20 --edition en.pickthall
```

The full list is `--mode`, `--ayah-interval`, `--dhikr-interval`, `--edition`, `--no-arabic` and `--no-english`, plus `--interval` and `--selection` for the classic modes.

## How it works

The app is Python with PySide6 (Qt) for the window. Each file has one job:

```text
main.py                  Entry point: reads config.json and the command-line flags, starts a mode
core/verses.py           Settings, and the ayah lookup (API, then CSV, then a built-in fallback)
core/adhkar.py           Loads data/adhkar.json and picks a dhikr for the time of day
core/legacy_modes.py     The original window and toast modes
island/app.py            Builds the window, the services and the tray icon; single-instance lock; log
island/window.py         The island itself: its three shapes, the animation, hover, the reminder queue
island/glass.py          Paints the glass: tint, gloss band, rim light, shadow
island/backdrop.py       The optional live blur
island/widgets/          Pill, media, calendar, clock, volume, reminder panel
island/services/         Media session, system volume, schedulers, Hijri date, fullscreen detection
data/                    quran_dataset.csv, adhkar.json and the licences of the adhkar sources
tests/                   Unit tests for the logic
tools/                   Script that renders the images in this README
```

### The window

The island is one frameless, always-on-top window with a per-pixel alpha channel. The window is a fixed transparent canvas of 724 by 516 logical pixels, and the island is painted inside it. Windows passes clicks through fully transparent pixels, which is why the space around the island does not block anything. The window is flagged so that it never becomes the active window.

### The animation

Qt's built-in animation clock ticks at roughly 60 frames a second no matter what screen you have. The island uses its own precise timer set to the screen's refresh rate, so on a 120 Hz screen it draws 120 frames a second. The shape follows an ease-out curve with a small overshoot: 300 ms to open, 240 ms to close, 380 ms for a reminder.

Laying out a long Arabic passage takes several milliseconds, and at 120 Hz each frame has only 8.3 ms in total. So while the shape is moving, the real widgets are hidden and the island paints pictures of them, taken once when the animation starts. Fading and moving a picture is cheap. When the animation ends, the real widgets come back in the same frame. Only the area the island covers is repainted, not the whole canvas.

### Hover

The window does not rely on mouse-enter events, because those do not arrive over transparent pixels or while another app owns the mouse. It reads the cursor position every 16 ms instead.

The state of the mouse button comes from Windows directly (`GetAsyncKeyState`). Qt only hears about the button while the cursor is over the island. Without the direct check it could go on believing a button is held that was released somewhere else, and the bar would stay open.

### Now playing and volume

Windows exposes the current media session through the Global System Media Transport Controls, the same source the volume flyout uses. The app talks to it with PyWinRT on an asyncio loop in a background thread and hands results to the UI through Qt signals. Volume and mute go through the Core Audio endpoint volume with pycaw.

### Reminders

Two timers produce them, one for ayahs and one for adhkar. The ayah is fetched on a worker thread, because the API call can take a few seconds and must not freeze the UI. If a reminder arrives while another is still being read, it waits its turn. Only the newest waiting reminder of each kind is kept.

### Fullscreen detection

Once a second the app checks whether the foreground window covers its whole monitor. The desktop and taskbar are excluded. So is an ordinary maximized window, which also covers the whole monitor when the taskbar is set to auto-hide.

## Performance

These numbers were measured on the development machine: Windows 10, a 120 Hz laptop screen at 125% scaling, 16 logical cores.

| What | Result |
| :--- | :--- |
| Open and close animation | 125 frames per second, longest gap between two frames 9 ms |
| Cursor arrives to bar fully open | about 350 ms |
| Island process while idle | about 0.5% of one core, about 90 MB of memory |
| Windows compositor (`dwm.exe`) with the island idle | about 3% of one core, no measurable difference from running without the app |
| Windows compositor with live blur switched on | about 38% of one core, all the time |

That last row is the reason live blur is off by default. Windows 10 has no supported way to blur behind a rounded window, so the blur is built from 13 thin click-through windows stacked to follow the island's outline. It looks good. It also makes Windows recompose the desktop on every screen refresh, even while the island is doing nothing: a single blur window costs about 10% of a core, and all 13 cost about 38%. On the test machine that was enough to make the whole desktop feel sluggish.

Without blur the glass is painted: a dark, nearly opaque tint with a gloss band and a rim light. If your machine has headroom and you want the real thing, turn it on from the tray menu.

## Development

Run the tests. There are 22, covering adhkar selection, reminder text, the calendar, verse lookup, settings and the media service:

```powershell
.venv\Scripts\python -m unittest discover tests
```

Build the standalone app. The result is `dist\QuranIsland\`, which is the folder the download above contains:

```powershell
build_exe.bat
```

Regenerate the images in this README after a visual change. The script paints the island off screen over a generated wallpaper, so nothing from your own desktop ends up in the images. It needs Pillow, which the app itself does not use:

```powershell
.venv\Scripts\python -m pip install pillow
.venv\Scripts\python tools\render_readme_media.py
```

### Classic modes

The project began as a script that showed one verse in a window or a toast notification. Both modes still work:

```powershell
.venv\Scripts\python main.py --mode gui            # a window with one verse and a Next Ayah button
.venv\Scripts\python main.py --mode notification   # a Windows toast every interval_minutes
```

They read verses in order by default and remember the position in `last_read.txt`. Set `selection_mode` to `"random"` to change that.

## Troubleshooting

**Nothing shows as playing.** The player has to report to Windows' media controls. A quick test: press a volume key and look at the flyout Windows shows. If your track is not in that flyout, the island cannot see it either.

**No reminder appeared.** Open `island.log`, next to `main.py` or `QuranIsland.exe`. It is rewritten on every start and lists each reminder with the time it was shown, for example `17:30:11  showing ayah (Saad 38:25) for 33 s`. It also records when the app was closed. If a fullscreen app was in front, the reminder was held back and shows when you leave fullscreen.

**The Hijri date is a day off.** The Umm al-Qura calendar is calculated, and a local moon sighting can differ by a day. Set `hijri_offset_days` to `1` or `-1`.

**The island is gone.** It hides behind fullscreen apps on purpose. If it is missing on the normal desktop, check whether the crescent icon is still in the tray, then look at the last lines of `island.log`.

**A second copy will not start.** Only one island runs at a time. Quit the first from the tray menu.

## Sources and licences

The only network request the app makes is to `api.alquran.cloud`, for the text of an ayah. The request contains the ayah number and the translation edition. There is no telemetry.

- Quran text and translations: [Al Quran Cloud API](https://alquran.cloud/api) online, `data/quran_dataset.csv` offline.
- Morning and evening adhkar: [Seen-Arabic/Morning-And-Evening-Adhkar-DB](https://github.com/Seen-Arabic/Morning-And-Evening-Adhkar-DB), MIT licence.
- Tasbihat: the chapter of Hisn al-Muslim on the excellence of tasbih, tahmid, tahlil and takbir, taken from [YousefAsalya/Islamic-Pro-azkar-API](https://github.com/YousefAsalya/Islamic-Pro-azkar-API), MIT licence.
- Fonts: [Amiri](https://github.com/aliftype/amiri) by Khaled Hosny, SIL Open Font License. Amiri Quran is used for ayahs.
- Hijri dates: [hijridate](https://github.com/dralshehri/hijridate).

The licence texts for the adhkar data are in `data/ADHKAR_LICENSES.txt`, and the font licence is in `island/assets/fonts/Amiri-OFL.txt`. The adhkar and ayah texts are used exactly as the sources provide them.
