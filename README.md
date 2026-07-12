# 🕋 Quran Reminder App

An elegant, lightweight desktop reminder application that displays verses (Ayahs) from the Holy Quran in both Arabic and English translation. 

The application is fully configurable and supports two running modes: an interactive, modern dark-themed Graphical User Interface (GUI) and a silent background daemon that displays desktop notification cards at specified intervals.

---

## ✨ Features

- **Dual-Mode Operation**:
  - **GUI Mode**: A premium, dark-themed user interface displaying the verse details, Arabic text, English translation, with options to copy to clipboard or read the full Surah online on Quran.com.
  - **Notification Mode**: Runs silently in the background, prompting periodic desktop notification toasts with random verses.
- **Smart Online/Offline Fetching**:
  - Automatically queries the [Al Quran Cloud API](https://alquran.cloud/api) to retrieve fresh random verses and translations.
  - Seamlessly falls back to a offline local dataset (`data/quran_dataset.csv`) if the system is disconnected from the internet.
  - Includes a secondary hardcoded static safety fallback database to prevent crashes under any environment setup.
- **Customizable Configurations**: Easily customize reminder frequency, translation editions (e.g., Saheeh International, Yusuf Ali, Pickthall), and text display preferences.
- **English-First Architecture**: All variables, logs, configurations, documentation, and user interfaces are cleanly written in standard English.

---

## 🚀 Installation & Setup

Ensure you have **Python 3.8 or higher** installed. Follow the steps below to set up a clean virtual environment and run the application.

### 1. Clone & Extract the Repository
```bash
git clone https://github.com/Ali-Khamis45/Quran-Reminder-App.git
cd Quran-Reminder-App
```

### 2. Create a Virtual Environment (Recommended)
Isolating dependencies inside a virtual environment prevents conflicts with system packages.
```powershell
# Create a virtual environment named .venv
python -m venv .venv

# Activate the virtual environment
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1
# On Windows (Command Prompt):
.venv\Scripts\activate.bat
# On macOS/Linux:
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 🛠️ Usage Guide

You can run the application by running the script with the desired mode.

### Running the GUI App (Interactive Mode)
Displays a modern popup window showcasing the current verse.
```bash
python main.py --mode gui
```

### Running the Background Daemon (Notification Mode)
Runs continuously in your console, pushing desktop notifications at periodic intervals (e.g., every 20 minutes).
```bash
python main.py --mode notification
```
*Tip: To run the background daemon on Windows without opening a black command prompt console, use **`pythonw`** instead of `python`:*
```bash
pythonw main.py --mode notification
```

### Command Line Arguments
The application supports command line flags that override configurations defined in `config.json`:
- `--mode [gui|notification]`: Set the running mode.
- `--interval [minutes]`: Set the notification interval.
- `--edition [edition_code]`: Change the Al Quran API translation edition (e.g. `en.sahih`, `en.yusufali`, `en.pickthall`).
- `--selection [sequential|random]`: Choose between sequential (preserves last read verse index in `last_read.txt`) or random verse selection.
- `--no-arabic`: Disables Arabic text rendering.
- `--no-english`: Disables English translation rendering.

---

## ⚙️ Configuration (`config.json`)

On the first launch, the application automatically generates a `config.json` configuration file at the root level. You can edit this file to customize your defaults:

```json
{
    "mode": "gui",
    "interval_minutes": 20,
    "translation_edition": "en.sahih",
    "show_arabic": true,
    "show_english": true,
    "selection_mode": "sequential"
}
```

### Parameter Reference
| Key | Type | Description |
| :--- | :--- | :--- |
| `mode` | `string` | Running mode: `"gui"` or `"notification"`. |
| `interval_minutes` | `integer`| Time delay in minutes between notifications (Notification mode). |
| `translation_edition`| `string` | The API translation edition code (e.g., `"en.sahih"`, `"en.yusufali"`). |
| `show_arabic` | `boolean`| Render the Arabic verse text. |
| `show_english` | `boolean`| Render the English translation text. |
| `selection_mode` | `string` | Mode of local database selection: `"sequential"` or `"random"`. |

---

## 🖥️ How to Set Up Autostart on Windows

To have the Quran Reminder run automatically in the background when your computer starts:

### Method 1: Windows Startup Folder (Easiest)
1. Press `Win + R`, type `shell:startup`, and press **Enter**. This opens the Startup folder.
2. Right-click inside the folder, hover over **New**, and click **Shortcut**.
3. In the location text box, copy and paste the path to your Python virtual environment executable, followed by the script path and background flag. For example:
   ```text
   "D:\Quran-Reminder-App\.venv\Scripts\pythonw.exe" "D:\Quran-Reminder-App\main.py" --mode notification
   ```
4. Click **Next**, name the shortcut `Quran Reminder`, and click **Finish**.
5. The daemon will now launch silently in the background every time you boot Windows!

### Method 2: Task Scheduler (Advanced & Robust)
1. Open the Start menu, search for **Task Scheduler**, and open it.
2. Click **Create Basic Task...** in the Actions panel on the right.
3. Name it `Quran Background Reminder`, add a description, and click **Next**.
4. Set the trigger to **When I log on** and click **Next**.
5. Set the action to **Start a program** and click **Next**.
6. Fill in the parameters:
   - **Program/script**: Path to your pythonw executable (e.g. `D:\Quran-Reminder-App\.venv\Scripts\pythonw.exe`)
   - **Add arguments**: `main.py --mode notification`
   - **Start in**: The directory path to your project root (e.g. `D:\Quran-Reminder-App`)
7. Click **Next** and then **Finish**.

---

## 📂 Project Structure

```text
Quran-Reminder-App/
│
├── data/
│   └── quran_dataset.csv    # Offline Quran database containing Arabic & English texts
│
├── .venv/                   # Python Virtual Environment (created on install)
├── config.json              # App configuration options (auto-generated)
├── last_read.txt            # Local progress log file (auto-generated)
├── main.py                  # Primary application script
├── requirements.txt         # Project dependencies
└── README.md                # Project documentation
```

## 📜 License
This project is open-source and free to share, modify, and build upon. May it be a source of benefit and reminder.
