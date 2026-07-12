import os
import sys
import csv
import json
import random
import time
import urllib.request
import webbrowser
import argparse
import tkinter as tk
from tkinter import messagebox, font
from plyer import notification

# Constants
DEFAULT_CONFIG_FILE = "config.json"
PROGRESS_FILE = "last_read.txt"
DATA_FILE = os.path.join("data", "quran_dataset.csv")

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
        "mode": "gui",
        "interval_minutes": 20,
        "translation_edition": "en.sahih",
        "show_arabic": True,
        "show_english": True,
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

def get_fallback_ayah():
    """Select a random verse from static fallback database."""
    return random.choice(STATIC_FALLBACKS)

def fetch_ayah_online(edition="en.sahih", show_arabic=True):
    """Fetch a random verse online from api.alquran.cloud."""
    try:
        # Step 1: Fetch a random verse in the target translation edition
        url = f"https://api.alquran.cloud/v1/ayah/random/{edition}"
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode('utf-8'))
            
        if data.get("code") != 200:
            return None
            
        ayah_data = data["data"]
        ayah_num = ayah_data["number"]  # Global verse index (1 to 6236)
        
        # Step 2: If Arabic is requested, fetch both the Arabic text and English translation
        if show_arabic:
            multi_url = f"https://api.alquran.cloud/v1/ayah/{ayah_num}/editions/quran-uthmani,{edition}"
            req_multi = urllib.request.Request(
                multi_url,
                headers={'User-Agent': 'Mozilla/5.0'}
            )
            with urllib.request.urlopen(req_multi, timeout=5) as multi_response:
                multi_data = json.loads(multi_response.read().decode('utf-8'))
                
            if multi_data.get("code") == 200 and len(multi_data["data"]) == 2:
                arabic_data = multi_data["data"][0]
                translation_data = multi_data["data"][1]
                
                return {
                    "text_ar": arabic_data["text"],
                    "text_en": translation_data["text"],
                    "surah_name_roman": translation_data["surah"]["englishName"],
                    "surah_name_en": translation_data["surah"]["englishNameTranslation"],
                    "surah_num": translation_data["surah"]["number"],
                    "ayah_num": translation_data["numberInSurah"]
                }
        
        # If show_arabic is False or multi-fetch fails, return what we have
        return {
            "text_ar": "",
            "text_en": ayah_data["text"],
            "surah_name_roman": ayah_data["surah"]["englishName"],
            "surah_name_en": ayah_data["surah"]["englishNameTranslation"],
            "surah_num": ayah_data["surah"]["number"],
            "ayah_num": ayah_data["numberInSurah"]
        }
        
    except Exception as e:
        print(f"Note: API fetch failed ({e}). Falling back to local/static data.")
        return None

def fetch_ayah_offline(selection_mode="sequential"):
    """Load a verse from the local CSV dataset."""
    if not os.path.exists(DATA_FILE):
        print(f"Warning: Local dataset not found at {DATA_FILE}.")
        return None
        
    try:
        ayahs = []
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                ayahs.append({
                    "text_ar": row.get('ayah_ar', ''),
                    "text_en": row.get('ayah_en', ''),
                    "surah_name_roman": row.get('surah_name_roman', ''),
                    "surah_name_en": row.get('surah_name_en', ''),
                    "surah_num": int(row.get('surah_no', 1)),
                    "ayah_num": int(row.get('ayah_no_surah', 1))
                })
                
        if not ayahs:
            return None
            
        if selection_mode == "random":
            return random.choice(ayahs)
        else:
            # Sequential mode progress tracking
            current_index = 0
            if os.path.exists(PROGRESS_FILE):
                try:
                    with open(PROGRESS_FILE, 'r', encoding='utf-8') as pf:
                        current_index = int(pf.read().strip())
                except:
                    current_index = 0
                    
            if current_index >= len(ayahs):
                current_index = 0
                
            selected_ayah = ayahs[current_index]
            
            # Save next progress index
            try:
                with open(PROGRESS_FILE, 'w', encoding='utf-8') as pf:
                    pf.write(str(current_index + 1))
            except Exception as e:
                print(f"Warning: Failed to save progress index. Error: {e}")
                
            return selected_ayah
            
    except Exception as e:
        print(f"Error reading CSV database: {e}")
        return None

def get_verse(config):
    """Retrieve a verse using online fetch with offline CSV and static fallbacks."""
    # If using sequential selection, load from local dataset to preserve user progress
    if config.get("selection_mode") == "sequential":
        verse = fetch_ayah_offline("sequential")
        if verse:
            return verse
            
    # Try online API fetch
    verse = fetch_ayah_online(config["translation_edition"], config["show_arabic"])
    if verse:
        return verse
        
    # Fallback to local CSV (random mode if API fails)
    verse = fetch_ayah_offline("random")
    if verse:
        return verse
        
    # Final hardcoded static fallback
    return get_fallback_ayah()

class ModernQuranUI:
    """Tkinter-based premium graphical interface with dark theme styling."""
    def __init__(self, root, config):
        self.root = root
        self.config = config
        self.verse = get_verse(config)
        
        # Styling Colors (Catppuccin Mocha Palette style)
        self.color_bg = "#1e1e2e"
        self.color_card = "#252538"
        self.color_fg = "#cdd6f4"
        self.color_sub = "#a6adc8"
        self.color_accent = "#a6e3a1"  # Mint Green
        self.color_btn_hover = "#89b4fa" # Light Blue
        
        self.root.title("Quran Reminder")
        self.root.geometry("650x380")
        self.root.configure(bg=self.color_bg)
        self.root.resizable(True, True)
        
        self.setup_styles()
        self.build_ui()

    def setup_styles(self):
        # Configure fonts
        self.font_title = font.Font(family="Segoe UI", size=12, weight="bold")
        self.font_arabic = font.Font(family="Traditional Arabic", size=18, weight="bold")
        self.font_english = font.Font(family="Segoe UI", size=11, slant="italic")
        self.font_button = font.Font(family="Segoe UI", size=10, weight="bold")

    def build_ui(self):
        # Header Area
        header_text = f"Surah {self.verse['surah_name_roman']} ({self.verse['surah_name_en']}) - Ayah {self.verse['ayah_num']}"
        self.lbl_header = tk.Label(
            self.root, 
            text=header_text, 
            font=self.font_title, 
            bg=self.color_bg, 
            fg=self.color_accent,
            anchor="center"
        )
        self.lbl_header.pack(pady=(15, 5), fill="x")
        
        # Display Box (Card View)
        card_frame = tk.Frame(self.root, bg=self.color_card, bd=0)
        card_frame.pack(padx=20, pady=10, fill="both", expand=True)
        
        # Arabic Text Label (if available and enabled)
        if self.config["show_arabic"] and self.verse["text_ar"]:
            self.lbl_arabic = tk.Label(
                card_frame,
                text=self.verse["text_ar"],
                font=self.font_arabic,
                bg=self.color_card,
                fg="#f9e2af", # Warm yellow
                wraplength=580,
                justify="center"
            )
            self.lbl_arabic.pack(pady=(15, 10), fill="x", padx=15)
            
        # English Text Label (if enabled)
        if self.config["show_english"] and self.verse["text_en"]:
            self.lbl_english = tk.Label(
                card_frame,
                text=self.verse["text_en"],
                font=self.font_english,
                bg=self.color_card,
                fg=self.color_fg,
                wraplength=580,
                justify="center"
            )
            self.lbl_english.pack(pady=(10, 15), fill="both", expand=True, padx=15)

        # Buttons Frame
        btn_frame = tk.Frame(self.root, bg=self.color_bg)
        btn_frame.pack(fill="x", side="bottom", pady=15)
        
        # Align buttons horizontally using grid
        btn_frame.columnconfigure(0, weight=1)
        btn_frame.columnconfigure(1, weight=1)
        btn_frame.columnconfigure(2, weight=1)

        # Copy Button
        self.btn_copy = tk.Button(
            btn_frame, 
            text="📋 Copy Ayah", 
            command=self.copy_to_clipboard,
            bg=self.color_card,
            fg=self.color_fg,
            activebackground=self.color_bg,
            activeforeground=self.color_accent,
            font=self.font_button,
            bd=0,
            padx=10,
            pady=6,
            cursor="hand2"
        )
        self.btn_copy.grid(row=0, column=0, padx=10, sticky="ew")

        # Read Online Button
        self.btn_online = tk.Button(
            btn_frame, 
            text="🌐 Read Online", 
            command=self.open_quran_website,
            bg=self.color_card,
            fg=self.color_fg,
            activebackground=self.color_bg,
            activeforeground=self.color_accent,
            font=self.font_button,
            bd=0,
            padx=10,
            pady=6,
            cursor="hand2"
        )
        self.btn_online.grid(row=0, column=1, padx=10, sticky="ew")

        # Next/Close Button
        self.btn_next = tk.Button(
            btn_frame, 
            text="✨ Next Ayah" if self.config["selection_mode"] == "sequential" else "✓ Close", 
            command=self.close_app,
            bg=self.color_accent,
            fg=self.color_bg,
            activebackground=self.color_btn_hover,
            activeforeground=self.color_bg,
            font=self.font_button,
            bd=0,
            padx=10,
            pady=6,
            cursor="hand2"
        )
        self.btn_next.grid(row=0, column=2, padx=10, sticky="ew")

    def copy_to_clipboard(self):
        """Copies the current verse information to the system clipboard."""
        try:
            reference = f"Surah {self.verse['surah_name_roman']} ({self.verse['surah_name_en']}) - Ayah {self.verse['ayah_num']}"
            parts = []
            if self.verse["text_ar"]:
                parts.append(self.verse["text_ar"])
            if self.verse["text_en"]:
                parts.append(self.verse["text_en"])
            parts.append(f"[{reference}]")
            
            full_text = "\n\n".join(parts)
            self.root.clipboard_clear()
            self.root.clipboard_append(full_text)
            self.root.update()
            
            # Temporary label or message box
            self.btn_copy.config(text="✓ Copied!")
            self.root.after(1500, lambda: self.btn_copy.config(text="📋 Copy Ayah"))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to copy to clipboard: {e}")

    def open_quran_website(self):
        """Opens the current verse on Quran.com in the default browser."""
        url = f"https://quran.com/{self.verse['surah_num']}/{self.verse['ayah_num']}"
        webbrowser.open(url)

    def close_app(self):
        """Terminates the UI loop."""
        self.root.destroy()

def run_gui(config):
    """Start Tkinter application."""
    root = tk.Tk()
    app = ModernQuranUI(root, config)
    root.mainloop()

def run_notification(config):
    """Run in daemon notification mode."""
    print("Quran Reminder service started in background.")
    print("Press Ctrl+C in this console to terminate.")
    
    # Show initial notification immediately on startup
    initial_verse = get_verse(config)
    send_toast(initial_verse, config)
    
    interval_seconds = max(60, config["interval_minutes"] * 60)
    
    while True:
        try:
            time.sleep(interval_seconds)
            verse = get_verse(config)
            send_toast(verse, config)
        except KeyboardInterrupt:
            print("\nShutting down Quran Reminder background service...")
            break
        except Exception as e:
            print(f"Error in background notification loop: {e}")
            time.sleep(10)  # Short sleep before retry

def send_toast(verse, config):
    """Triggers system notification toast."""
    title = f"Surah {verse['surah_name_roman']} ({verse['surah_name_en']}) - Ayah {verse['ayah_num']}"
    message_parts = []
    
    if config["show_arabic"] and verse["text_ar"]:
        message_parts.append(verse["text_ar"])
    if config["show_english"] and verse["text_en"]:
        message_parts.append(verse["text_en"])
        
    message = "\n".join(message_parts)
    
    # Windows native Toast notification via winotify (preferred on Windows 10/11)
    if sys.platform == "win32":
        try:
            from winotify import Notification
            toast = Notification(
                app_id="Quran Reminder",
                title=title,
                msg=message,
                duration="long"
            )
            toast.show()
            return
        except Exception as e:
            print(f"winotify failed: {e}. Falling back to plyer.")

    # Cross-platform fallback using plyer
    try:
        # Max limit for notification message on legacy Windows balloon notifications is around 256 characters
        if len(message) > 250:
            message = message[:247] + "..."
            
        notification.notify(
            title=title,
            message=message,
            app_name="Quran Reminder",
            timeout=15
        )
    except Exception as e:
        print(f"Notification error: {e}")


def main():
    # Parse CLI Arguments (overrides JSON config if provided)
    parser = argparse.ArgumentParser(description="Quran Reminder Application - English Version")
    parser.add_argument("--mode", choices=["gui", "notification"], help="Display mode: gui or notification")
    parser.add_argument("--interval", type=int, help="Notification interval in minutes")
    parser.add_argument("--edition", type=str, help="API translation edition code (e.g. en.sahih)")
    parser.add_argument("--selection", choices=["sequential", "random"], help="Local verse selection mode")
    parser.add_argument("--no-arabic", action="store_true", help="Do not show Arabic text")
    parser.add_argument("--no-english", action="store_true", help="Do not show English translation")
    args = parser.parse_args()
    
    # Load configuration
    config = load_config()
    
    # Apply CLI overrides
    if args.mode:
        config["mode"] = args.mode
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
        
    # Start the app mode
    if config["mode"] == "gui":
        run_gui(config)
    else:
        run_notification(config)

if __name__ == "__main__":
    main()
