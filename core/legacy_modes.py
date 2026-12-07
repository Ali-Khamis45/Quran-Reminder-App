"""The classic modes: a Tkinter window (gui) and Windows toasts (notification)."""
import sys
import time
import webbrowser
import tkinter as tk
from tkinter import messagebox, font

from core.verses import get_verse, get_interval_seconds


class ModernQuranUI:
    """Tkinter-based premium graphical interface with dark theme styling."""
    def __init__(self, root, config):
        self.root = root
        self.config = config
        self.verse = get_verse(config)
        self.interval_ms = int(get_interval_seconds(config) * 1000)
        self.refresh_job = None

        # Styling Colors (Catppuccin Mocha Palette style)
        self.color_bg = "#1e1e2e"
        self.color_card = "#252538"
        self.color_fg = "#cdd6f4"
        self.color_sub = "#a6adc8"
        self.color_accent = "#a6e3a1"  # Mint Green
        self.color_btn_hover = "#89b4fa" # Light Blue

        self.root.title("Quran Reminder")
        self.root.minsize(650, 380)
        self.root.configure(bg=self.color_bg)
        self.root.resizable(True, True)

        self.setup_styles()
        self.build_ui()
        self.display_verse()
        self.schedule_auto_refresh()

    def setup_styles(self):
        # Configure fonts
        self.font_title = font.Font(family="Segoe UI", size=12, weight="bold")
        self.font_arabic = font.Font(family="Traditional Arabic", size=18, weight="bold")
        self.font_english = font.Font(family="Segoe UI", size=11, slant="italic")
        self.font_button = font.Font(family="Segoe UI", size=10, weight="bold")

    def build_ui(self):
        # Header Area
        self.lbl_header = tk.Label(
            self.root,
            font=self.font_title,
            bg=self.color_bg,
            fg=self.color_accent,
            anchor="center"
        )
        self.lbl_header.pack(pady=(15, 5), fill="x")

        # Buttons Frame (packed before the card so long verses never push it out of view)
        btn_frame = tk.Frame(self.root, bg=self.color_bg)
        btn_frame.pack(fill="x", side="bottom", pady=15)

        # Display Box (Card View)
        card_frame = tk.Frame(self.root, bg=self.color_card, bd=0)
        card_frame.pack(padx=20, pady=10, fill="both", expand=True)

        # Arabic Text Label (if enabled)
        self.lbl_arabic = None
        if self.config["show_arabic"]:
            self.lbl_arabic = tk.Label(
                card_frame,
                font=self.font_arabic,
                bg=self.color_card,
                fg="#f9e2af", # Warm yellow
                wraplength=580,
                justify="center"
            )
            self.lbl_arabic.pack(pady=(15, 10), fill="x", padx=15)

        # English Text Label (if enabled)
        self.lbl_english = None
        if self.config["show_english"]:
            self.lbl_english = tk.Label(
                card_frame,
                font=self.font_english,
                bg=self.color_card,
                fg=self.color_fg,
                wraplength=580,
                justify="center"
            )
            self.lbl_english.pack(pady=(10, 15), fill="both", expand=True, padx=15)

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

        # Next Button
        self.btn_next = tk.Button(
            btn_frame,
            text="✨ Next Ayah",
            command=self.show_next_verse,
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

    def display_verse(self):
        """Shows the current verse in the window."""
        header_text = f"Surah {self.verse['surah_name_roman']} ({self.verse['surah_name_en']}) - Ayah {self.verse['ayah_num']}"
        self.lbl_header.config(text=header_text)
        if self.lbl_arabic is not None:
            self.lbl_arabic.config(text=self.verse["text_ar"])
        if self.lbl_english is not None:
            self.lbl_english.config(text=self.verse["text_en"])

        # Let the window resize itself to fit the new text (unless maximized)
        if self.root.state() != "zoomed":
            self.root.geometry("")

    def show_next_verse(self):
        """Loads the next verse into the window and restarts the refresh timer."""
        self.btn_next.config(text="Loading...", state="disabled")
        self.root.update_idletasks()
        try:
            self.verse = get_verse(self.config)
            self.display_verse()
        finally:
            self.btn_next.config(text="✨ Next Ayah", state="normal")
            self.schedule_auto_refresh()

    def schedule_auto_refresh(self):
        """(Re)starts the timer that shows a new verse every interval."""
        if self.refresh_job is not None:
            self.root.after_cancel(self.refresh_job)
        self.refresh_job = self.root.after(self.interval_ms, self.auto_refresh)

    def auto_refresh(self):
        """Shows a new verse when the interval elapses and brings the window forward."""
        self.show_next_verse()
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(300, lambda: self.root.attributes("-topmost", False))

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

    interval_seconds = get_interval_seconds(config)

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
        from plyer import notification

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
