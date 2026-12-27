import tkinter as tk
from tkinter import scrolledtext


class EbookReaderWindow:
    def __init__(self, parent, docs_manager, tts_engine, on_page_change_callback):
        self.docs = docs_manager
        self.tts = tts_engine
        self.on_page_change = on_page_change_callback
        self.font_size = 14
        self.dark_theme = True

        self.win = tk.Toplevel(parent)
        self.win.title(f"Czytnik Fenotyp — {self.docs.doc_name}")
        self.win.geometry("820x900")
        self.win.configure(bg="#181818")

        # Górny pasek narzędzi czytnika
        self.toolbar = tk.Frame(self.win, bg="#222222", pady=6)
        self.toolbar.pack(fill=tk.X)

        tk.Button(
            self.toolbar, text="◀ Poprzednia", font=("Segoe UI", 9, "bold"),
            bg="#3a3a3a", fg="#ffffff", command=self.prev_page
        ).pack(side=tk.LEFT, padx=(10, 5))

        self.page_lbl = tk.Label(
            self.toolbar, text="", font=("Segoe UI", 10, "bold"),
            fg="#00ffcc", bg="#222222"
        )
        self.page_lbl.pack(side=tk.LEFT, padx=8)

        tk.Button(
            self.toolbar, text="Następna ▶", font=("Segoe UI", 9, "bold"),
            bg="#3a3a3a", fg="#ffffff", command=self.next_page
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            self.toolbar, text="A-", font=("Segoe UI", 9, "bold"),
            bg="#444444", fg="#ffffff", width=3, command=lambda: self.change_font(-1)
        ).pack(side=tk.LEFT, padx=(15, 2))

        tk.Button(
            self.toolbar, text="A+", font=("Segoe UI", 9, "bold"),
            bg="#444444", fg="#ffffff", width=3, command=lambda: self.change_font(1)
        ).pack(side=tk.LEFT, padx=2)

        tk.Button(
            self.toolbar, text="🌗 Papier / Noc", font=("Segoe UI", 9, "bold"),
            bg="#555555", fg="#ffffff", command=self.toggle_theme
        ).pack(side=tk.LEFT, padx=8)

        tk.Button(
            self.toolbar, text="⏹️ Stop", font=("Segoe UI", 9, "bold"),
            bg="#b22222", fg="#ffffff", command=self.tts.stop
        ).pack(side=tk.RIGHT, padx=(4, 10))

        tk.Button(
            self.toolbar, text="🔊 Czytaj stronę", font=("Segoe UI", 9, "bold"),
            bg="#008080", fg="#ffffff", command=self.read_aloud
        ).pack(side=tk.RIGHT, padx=4)

        # Kartka książki z dużymi marginesami
        self.text_area = scrolledtext.ScrolledText(
            self.win, wrap=tk.WORD, font=("Georgia", self.font_size),
            bg="#1e1e1e", fg="#e6e1d6", padx=45, pady=35,
            spacing1=6, spacing2=4, spacing3=10,
            borderwidth=0, highlightthickness=0
        )
        self.text_area.pack(fill=tk.BOTH, expand=True, padx=25, pady=15)

        # Nawigacja strzałkami klawiatury
        self.win.bind("<Left>", lambda e: self.prev_page())
        self.win.bind("<Right>", lambda e: self.next_page())

        self.render_page()

    def render_page(self):
        if not self.docs.pages:
            return
        total = len(self.docs.pages)
        idx = self.docs.current_page_idx
        self.page_lbl.config(text=f"Strona {idx + 1} z {total}")

        self.text_area.config(state=tk.NORMAL)
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert(tk.END, self.docs.pages[idx])
        self.text_area.see("1.0")
        self.text_area.config(state=tk.DISABLED)
        self.on_page_change()

    def next_page(self):
        if self.docs.current_page_idx < len(self.docs.pages) - 1:
            self.docs.current_page_idx += 1
            self.render_page()

    def prev_page(self):
        if self.docs.current_page_idx > 0:
            self.docs.current_page_idx -= 1
            self.render_page()

    def change_font(self, delta):
        self.font_size = max(10, min(26, self.font_size + delta))
        self.text_area.config(font=("Georgia", self.font_size))

    def toggle_theme(self):
        self.dark_theme = not self.dark_theme
        if self.dark_theme:
            self.win.configure(bg="#181818")
            self.text_area.configure(bg="#1e1e1e", fg="#e6e1d6")
        else:
            self.win.configure(bg="#d8cfc0")
            self.text_area.configure(bg="#f4ecd8", fg="#2b2620")

    def read_aloud(self):
        if self.docs.pages:
            self.tts.speak(self.docs.pages[self.docs.current_page_idx])
