import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

from config import (
    KNOWLEDGE_DIR,
    OLLAMA_MODEL_11B,
    OLLAMA_MODEL_4_5B,
    OLLAMA_MODEL_EN_LARGE,
    OLLAMA_MODEL_EN_FAST,
    OLLAMA_MODEL_VISION,
    OLLAMA_MODEL_VISION_LIGHT,
    SYSTEM_PROMPT_PL,
    SYSTEM_PROMPT_EN,
    check_dependencies,
)
from ui_strings import UI_STRINGS
from ui_dialogs import open_add_knowledge_dialog, open_export_docx_dialog, open_settings_dialog
from settings_manager import load_user_settings, save_user_settings
from storage import SessionStorage
from documents import DocumentManager
from ebook_reader import EbookReaderWindow
from tts_engine import TTSEngine
from integrations import process_pil_image, search_web_ddg, get_calendar_events
from ai_clients import query_ollama, query_gemini, ensure_ollama_model
from referral_tracker import open_referral_tracker_dialog, get_overdue_referrals_summary
from clinic_bridge import open_clinic_bridge_dialog

class FenotypApp:

    def __init__(self, root, app_mode="research"):
        self.root = root
        self.app_mode = app_mode
        self.current_lang = load_user_settings().get("language", "pl")
        self.deps = check_dependencies()
        self.storage = SessionStorage()
        self.docs = DocumentManager(self.deps)
        self.tts = TTSEngine(
            tts_available=self.deps.get("tts", False),
            on_error_callback=lambda msg: self.root.after(0, lambda: self.set_status(self.tr("tts_err", msg=msg))),
        )
        self.tts.set_language(self.current_lang)
        self.reader_window = None
        self.attached_image = None
        self.attached_image_name = ""
        self.active_doc_name = ""
        self.last_web_results = ""
        self.last_ai_reply = ""
        self.kb_counts = (0, 0)
        self.themes = {
            "dark": {
                "bg_main": "#14161a", "bg_sidebar": "#1b1e24", "bg_panel": "#22262e", "bg_input": "#262b34",
                "fg_text": "#e6e9ef", "fg_muted": "#9aa4b2", "accent": "#3b82f6", "accent_hover": "#2563eb",
                "border": "#2f3540", "user_tag": "#60a5fa", "ai_tag": "#34d399", "sys_tag": "#fbbf24",
                "select_bg": "#3b82f6", "select_fg": "#ffffff",
                "banner_bg": "#3a250b", "banner_fg": "#fcd34d", "banner_border": "#b45309",
            },
            "light": {
                "bg_main": "#f4f6f9", "bg_sidebar": "#e7ebf1", "bg_panel": "#ffffff", "bg_input": "#ffffff",
                "fg_text": "#1e242b", "fg_muted": "#5a6573", "accent": "#2563eb", "accent_hover": "#1d4ed8",
                "border": "#cbd5e1", "user_tag": "#1d4ed8", "ai_tag": "#059669", "sys_tag": "#b45309",
                "select_bg": "#2563eb", "select_fg": "#ffffff",
                "banner_bg": "#fef3c7", "banner_fg": "#92400e", "banner_border": "#f59e0b",
            },
        }
        self.current_theme = "dark"
        self.model_mode_var = tk.StringVar(value="auto")
        self.web_search_var = tk.BooleanVar(value=False)
        self.knowledge_rag_var = tk.BooleanVar(value=True)
        self.tts_enabled_var = tk.BooleanVar(value=False)
        self.autocorrect_var = tk.BooleanVar(value=True)
        self.root.title(self.tr("win_title"))
        try:
            self.root.iconbitmap(r"C:\Fenotyp\fenotyp.ico")
        except Exception:
            pass
        self.root.geometry("1180x760")
        self.root.minsize(980, 640)
        self._build_ui()
        self.apply_theme()
        self.apply_language()
        self.refresh_sessions_list()
        self.refresh_knowledge_ui(silent=True)
        self.start_new_session()
        if self.app_mode == "admin":
            overdue = get_overdue_referrals_summary(days_threshold=7)
            if overdue:
                self.append_chat("system", "⚠️ UWAGA NHS e-RS — Skierowania oczekujące na UBRN ponad 7 dni:\n" + "\n".join(overdue))

    def tr(self, key, **kwargs):
        template = UI_STRINGS[self.current_lang].get(key, key)
        return template.format(**kwargs) if kwargs else template

    def _build_ui(self):
        from ui_banners import create_regulatory_banner
        self.banner_frame, self.banner_label = create_regulatory_banner(
            self.root, mode=self.app_mode, lang=self.current_lang, theme=self.themes[self.current_theme]
        )
        self.sidebar = tk.Frame(self.root, width=265, padx=12, pady=12)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)
        self.main_area = tk.Frame(self.root, padx=14, pady=12)
        self.main_area.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        if self.app_mode == "admin":
            header_title = "FENOTYP v5.0.1 ADMIN"
            header_sub = "Organizacja Przychodni & NHS Ops"
        else:
            header_title = "FENOTYP v5.0.1 RESEARCH"
            header_sub = self.tr("subtitle")

        self.lbl_title = tk.Label(self.sidebar, text=header_title, font=("Segoe UI", 14, "bold"))
        self.lbl_title.pack(anchor="w")
        self.lbl_subtitle = tk.Label(self.sidebar, text=header_sub, font=("Segoe UI", 9))
        self.lbl_subtitle.pack(anchor="w", pady=(0, 10))
        self.btn_new_chat = tk.Button(self.sidebar, text=self.tr("new_chat"), font=("Segoe UI", 10, "bold"), relief=tk.FLAT, cursor="hand2", pady=6, command=self.start_new_session)
        self.btn_new_chat.pack(fill=tk.X, pady=(0, 10))
        self.lbl_sessions = tk.Label(self.sidebar, text=self.tr("sessions_lbl"), font=("Segoe UI", 9, "bold"))
        self.lbl_sessions.pack(anchor="w", pady=(0, 4))

        list_frame = tk.Frame(self.sidebar)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.sessions_listbox = tk.Listbox(list_frame, font=("Segoe UI", 9), relief=tk.FLAT, highlightthickness=1, activestyle="none")
        self.sessions_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.sessions_listbox.bind("<<ListboxSelect>>", self.on_select_session)
        scrollbar_sessions = tk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.sessions_listbox.yview)
        scrollbar_sessions.pack(side=tk.RIGHT, fill=tk.Y)
        self.sessions_listbox.config(yscrollcommand=scrollbar_sessions.set)

        self.kb_box = tk.LabelFrame(self.sidebar, text=self.tr("kb_box"), font=("Segoe UI", 9, "bold"), padx=8, pady=6)
        self.kb_box.pack(fill=tk.X, side=tk.BOTTOM, pady=(6, 0))
        self.lbl_kb_status = tk.Label(self.kb_box, text=self.tr("kb_status", f=0, c=0), font=("Segoe UI", 8), wraplength=220, justify=tk.LEFT)
        self.lbl_kb_status.pack(anchor="w", pady=(0, 4))
        self.btn_add_kb = tk.Button(self.kb_box, text=self.tr("add_kb"), font=("Segoe UI", 9, "bold"), relief=tk.FLAT, cursor="hand2", pady=4, command=lambda: open_add_knowledge_dialog(self))
        self.btn_add_kb.pack(fill=tk.X, pady=2)
        self.btn_refresh_kb = tk.Button(self.kb_box, text=self.tr("refresh_kb"), font=("Segoe UI", 8), relief=tk.FLAT, cursor="hand2", pady=3, command=lambda: self.refresh_knowledge_ui(silent=False))
        self.btn_refresh_kb.pack(fill=tk.X, pady=(2, 0))

        self.doc_box = tk.LabelFrame(self.sidebar, text=self.tr("doc_box"), font=("Segoe UI", 9, "bold"), padx=8, pady=6)
        self.doc_box.pack(fill=tk.X, side=tk.BOTTOM)
        self.lbl_doc_status = tk.Label(self.doc_box, text=self.tr("doc_empty"), font=("Segoe UI", 8), wraplength=220, justify=tk.LEFT)
        self.lbl_doc_status.pack(anchor="w", pady=(0, 4))
        self.btn_load_doc = tk.Button(self.doc_box, text=self.tr("load_doc"), font=("Segoe UI", 9), relief=tk.FLAT, cursor="hand2", pady=3, command=self.load_document)
        self.btn_load_doc.pack(fill=tk.X, pady=2)
        self.btn_open_reader = tk.Button(self.doc_box, text=self.tr("open_reader"), font=("Segoe UI", 9), relief=tk.FLAT, cursor="hand2", pady=3, command=self.open_ebook_reader)
        self.btn_open_reader.pack(fill=tk.X, pady=2)
        self.btn_clear_doc = tk.Button(self.doc_box, text=self.tr("clear_doc"), font=("Segoe UI", 8), relief=tk.FLAT, cursor="hand2", pady=3, command=self.clear_document)
        self.btn_clear_doc.pack(fill=tk.X, pady=(2, 0))

        self.top_bar = tk.Frame(self.main_area, pady=6, padx=8)
        self.top_bar.pack(fill=tk.X, pady=(0, 8))
        row1 = tk.Frame(self.top_bar)
        row1.pack(fill=tk.X, pady=(0, 4))
        self.lbl_model = tk.Label(row1, text=self.tr("model_lbl"), font=("Segoe UI", 9, "bold"))
        self.lbl_model.pack(side=tk.LEFT, padx=(0, 4))
        self.rb_auto = tk.Radiobutton(row1, text=self.tr("rb_auto"), variable=self.model_mode_var, value="auto", font=("Segoe UI", 9))
        self.rb_auto.pack(side=tk.LEFT, padx=3)
        self.rb_11b = tk.Radiobutton(row1, text=self.tr("rb_11b"), variable=self.model_mode_var, value="11b", font=("Segoe UI", 9))
        self.rb_11b.pack(side=tk.LEFT, padx=3)
        self.rb_llama3 = tk.Radiobutton(row1, text=self.tr("rb_llama3"), variable=self.model_mode_var, value="llama3", font=("Segoe UI", 9))
        self.rb_llama3.pack(side=tk.LEFT, padx=3)
        self.rb_gemini = tk.Radiobutton(row1, text=self.tr("rb_gemini"), variable=self.model_mode_var, value="gemini", font=("Segoe UI", 9))
        self.rb_gemini.pack(side=tk.LEFT, padx=3)
        self.btn_stop_tts = tk.Button(row1, text=self.tr("stop_tts"), font=("Segoe UI", 8, "bold"), relief=tk.FLAT, cursor="hand2", padx=8, pady=2, command=self.tts.stop)
        self.btn_stop_tts.pack(side=tk.RIGHT, padx=(4, 0))
        self.btn_calendar = tk.Button(row1, text=self.tr("calendar"), font=("Segoe UI", 8), relief=tk.FLAT, cursor="hand2", padx=8, pady=2, command=self.check_calendar)
        self.btn_calendar.pack(side=tk.RIGHT, padx=3)
        self.btn_theme = tk.Button(row1, text=self.tr("theme_day"), font=("Segoe UI", 8, "bold"), relief=tk.FLAT, cursor="hand2", padx=8, pady=2, command=self.toggle_theme)
        self.btn_theme.pack(side=tk.RIGHT, padx=3)
        self.btn_lang = tk.Button(row1, text=self.tr("lang_btn"), font=("Segoe UI", 8, "bold"), relief=tk.FLAT, cursor="hand2", padx=8, pady=2, command=self.toggle_language)
        self.btn_lang.pack(side=tk.RIGHT, padx=3)

        row2 = tk.Frame(self.top_bar)
        row2.pack(fill=tk.X)
        self.chk_kb = tk.Checkbutton(row2, text=self.tr("chk_kb"), variable=self.knowledge_rag_var, font=("Segoe UI", 9, "bold"))
        self.chk_kb.pack(side=tk.LEFT, padx=(0, 10))
        self.chk_web = tk.Checkbutton(row2, text=self.tr("chk_web"), variable=self.web_search_var, font=("Segoe UI", 9, "bold"))
        self.chk_web.pack(side=tk.LEFT, padx=(0, 10))
        self.chk_tts = tk.Checkbutton(row2, text=self.tr("chk_tts"), variable=self.tts_enabled_var, font=("Segoe UI", 9))
        self.chk_tts.pack(side=tk.LEFT, padx=6)
        self.chk_autocorrect = tk.Checkbutton(row2, text=self.tr("chk_auto"), variable=self.autocorrect_var, font=("Segoe UI", 9))
        self.chk_autocorrect.pack(side=tk.LEFT, padx=6)
        self.btn_settings = tk.Button(row2, text="⚙️ Ustawienia", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, cursor="hand2", padx=8, pady=2, command=lambda: open_settings_dialog(self))
        self.btn_settings.pack(side=tk.RIGHT, padx=(4, 0))
        self.btn_export = tk.Button(row2, text=self.tr("export_btn"), font=("Segoe UI", 8, "bold"), relief=tk.FLAT, cursor="hand2", padx=8, pady=2, command=lambda: open_export_docx_dialog(self))
        self.btn_export.pack(side=tk.RIGHT, padx=3)
        if self.app_mode == "admin":
            self.chk_web.pack_forget()
            self.rb_gemini.configure(state=tk.DISABLED)
            self.btn_referrals = tk.Button(row2, text="📋 e-RS Referrals", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, cursor="hand2", padx=8, pady=2, command=lambda: open_referral_tracker_dialog(self))
            self.btn_referrals.pack(side=tk.RIGHT, padx=3)
            self.btn_bridge = tk.Button(row2, text="🩺 SMS & Bridge", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, cursor="hand2", padx=8, pady=2, command=lambda: open_clinic_bridge_dialog(self))
            self.btn_bridge.pack(side=tk.RIGHT, padx=3)
        self.top_rows = [row1, row2]
        if self.app_mode == "admin":
            self.rb_gemini.configure(state=tk.DISABLED)
            self.chk_web.configure(state=tk.DISABLED)
        chat_frame = tk.Frame(self.main_area)
        chat_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        self.chat_display = tk.Text(chat_frame, wrap=tk.WORD, font=("Segoe UI", 10), padx=12, pady=12, relief=tk.FLAT, highlightthickness=1, state=tk.DISABLED)
        self.chat_display.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_chat = tk.Scrollbar(chat_frame, orient=tk.VERTICAL, command=self.chat_display.yview)
        scrollbar_chat.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_display.config(yscrollcommand=scrollbar_chat.set)
        self.lbl_status = tk.Label(self.main_area, text=self.tr("ready"), font=("Segoe UI", 8), anchor="w")
        self.lbl_status.pack(fill=tk.X, pady=(0, 4))
        self.bottom_bar = tk.Frame(self.main_area)
        self.bottom_bar.pack(fill=tk.X)
        self.vision_col = tk.Frame(self.bottom_bar)
        self.vision_col.pack(side=tk.LEFT, padx=(0, 8))
        self.btn_attach_img = tk.Button(self.vision_col, text=self.tr("attach_img"), font=("Segoe UI", 9), relief=tk.FLAT, cursor="hand2", padx=10, pady=3, command=self.attach_image)
        self.btn_attach_img.pack(fill=tk.X, pady=(0, 2))
        self.vision_mode_var = tk.StringVar(value=self.tr("vis_8gb"))
        self.opt_vision = tk.OptionMenu(self.vision_col, self.vision_mode_var, self.tr("vis_8gb"), self.tr("vis_light"), self.tr("vis_cloud"))
        self.opt_vision.config(font=("Segoe UI", 8), relief=tk.FLAT, highlightthickness=0, width=14)
        self.opt_vision.pack(fill=tk.X)
        self.input_text = tk.Text(self.bottom_bar, height=3, wrap=tk.WORD, font=("Segoe UI", 10), padx=8, pady=6, relief=tk.FLAT, highlightthickness=1)
        self.input_text.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.input_text.bind("<Return>", self.on_enter_pressed)
        self._attach_context_menu(self.input_text, allow_paste=True)
        self._attach_context_menu(self.chat_display, allow_paste=False)
        self.btn_send = tk.Button(self.bottom_bar, text=self.tr("send"), font=("Segoe UI", 10, "bold"), relief=tk.FLAT, cursor="hand2", padx=18, pady=8, command=self.send_message)
        self.btn_send.pack(side=tk.RIGHT)

    def toggle_language(self):
        self.current_lang = "en" if self.current_lang == "pl" else "pl"
        s = load_user_settings()
        s["language"] = self.current_lang
        save_user_settings(s)
        self.tts.set_language(self.current_lang)
        self.apply_language()
        self.append_chat("system", self.tr("lang_switched"))

    def apply_language(self):
        self.root.title(self.tr("win_title"))
        brand = "PHENOTYPE AI" if self.current_lang == "en" else "FENOTYP"
        mode_tag = "ADMIN" if self.app_mode == "admin" else "RESEARCH"
        self.lbl_title.configure(text=f"{brand} v5.0 {mode_tag}")
        if self.app_mode == "admin":
            self.lbl_subtitle.configure(
                text="GP Surgery & NHS Ops" if self.current_lang == "en" else "Organizacja Przychodni & NHS Ops"
            )
        else:
            self.lbl_subtitle.configure(
                text="Research Assistant & RAG" if self.current_lang == "en" else "Asystent Badawczy & RAG"
            )
        self.btn_settings.configure(text="⚙️ Settings" if self.current_lang == "en" else "⚙️ Ustawienia")
        if self.app_mode == "admin" and hasattr(self, "btn_referrals"):
            self.btn_referrals.configure(text="📋 Referrals (e-RS)" if self.current_lang == "en" else "📋 Skierowania (e-RS)")
        if self.app_mode == "admin" and hasattr(self, "btn_referrals"):
            self.btn_referrals.configure(text="📋 Referrals (e-RS)" if self.current_lang == "en" else "📋 Skierowania (e-RS)")
            self.btn_bridge.configure(text="🩺 SMS & Doc Bridge" if self.current_lang == "en" else "🩺 Most SMS i Dok.")
        self.btn_new_chat.configure(text=self.tr("new_chat"))
        self.lbl_sessions.configure(text=self.tr("sessions_lbl"))
        self.kb_box.configure(text=self.tr("kb_box"))
        f_cnt, c_cnt = self.kb_counts
        self.lbl_kb_status.configure(text=self.tr("kb_status", f=f_cnt, c=c_cnt))
        self.btn_add_kb.configure(text=self.tr("add_kb"))
        self.btn_refresh_kb.configure(text=self.tr("refresh_kb"))
        self.doc_box.configure(text=self.tr("doc_box"))
        self.lbl_doc_status.configure(text=self.tr("doc_active", name=self.active_doc_name) if self.active_doc_name else self.tr("doc_empty"))
        self.btn_load_doc.configure(text=self.tr("load_doc"))
        self.btn_open_reader.configure(text=self.tr("open_reader"))
        self.btn_clear_doc.configure(text=self.tr("clear_doc"))
        self.lbl_model.configure(text=self.tr("model_lbl"))
        self.rb_auto.configure(text=self.tr("rb_auto"))
        self.rb_11b.configure(text=self.tr("rb_11b"))
        self.rb_llama3.configure(text=self.tr("rb_llama3"))
        self.rb_gemini.configure(text=self.tr("rb_gemini"))
        self.btn_stop_tts.configure(text=self.tr("stop_tts"))
        self.btn_calendar.configure(text=self.tr("calendar"))
        self.btn_export.configure(text=self.tr("export_btn"))
        self.btn_theme.configure(text=self.tr("theme_day") if self.current_theme == "dark" else self.tr("theme_night"))
        self.btn_lang.configure(text=self.tr("lang_btn"))
        self.chk_kb.configure(text=self.tr("chk_kb"))
        self.chk_web.configure(text=self.tr("chk_web"))
        self.chk_tts.configure(text=self.tr("chk_tts"))
        self.chk_autocorrect.configure(text=self.tr("chk_auto"))
        self.lbl_status.configure(text=self.tr("ready"))
        self.btn_attach_img.configure(text=self.tr("attach_img"))
        cur_v = self.vision_mode_var.get()
        v_idx = 1 if ("Moondream" in cur_v) else (2 if ("Gemini" in cur_v) else 0)
        v_opts = [self.tr("vis_8gb"), self.tr("vis_light"), self.tr("vis_cloud")]
        self.opt_vision["menu"].delete(0, "end")
        for opt in v_opts:
            self.opt_vision["menu"].add_command(label=opt, command=lambda v=opt: self.vision_mode_var.set(v))
        self.vision_mode_var.set(v_opts[v_idx])
        self.btn_send.configure(text=self.tr("send"))

    def toggle_theme(self):
        self.current_theme = "light" if self.current_theme == "dark" else "dark"
        self.apply_theme()

    def apply_theme(self):
        t = self.themes[self.current_theme]
        self.root.configure(bg=t["bg_main"])
        self.sidebar.configure(bg=t["bg_sidebar"])
        self.main_area.configure(bg=t["bg_main"])
        self.bottom_bar.configure(bg=t["bg_main"])
        self.vision_col.configure(bg=t["bg_main"])
        self.opt_vision.configure(bg=t["bg_input"], fg=t["fg_text"], activebackground=t["border"], activeforeground=t["fg_text"], highlightthickness=0)
        self.lbl_title.configure(bg=t["bg_sidebar"], fg=t["fg_text"])
        self.lbl_subtitle.configure(bg=t["bg_sidebar"], fg=t["fg_muted"])
        self.lbl_sessions.configure(bg=t["bg_sidebar"], fg=t["fg_text"])
        self.sessions_listbox.configure(bg=t["bg_panel"], fg=t["fg_text"], selectbackground=t["select_bg"], selectforeground=t["select_fg"], highlightbackground=t["border"], highlightcolor=t["accent"])
        self.kb_box.configure(bg=t["bg_sidebar"], fg=t["fg_text"])
        self.lbl_kb_status.configure(bg=t["bg_sidebar"], fg=t["fg_muted"])
        self.btn_add_kb.configure(bg=t["accent"], fg="#ffffff", activebackground=t["accent_hover"], activeforeground="#ffffff")
        self.btn_refresh_kb.configure(bg=t["bg_panel"], fg=t["fg_text"], activebackground=t["border"], activeforeground=t["fg_text"])
        self.doc_box.configure(bg=t["bg_sidebar"], fg=t["fg_text"])
        self.lbl_doc_status.configure(bg=t["bg_sidebar"], fg=t["fg_muted"])
        for btn in (self.btn_load_doc, self.btn_open_reader, self.btn_clear_doc):
            btn.configure(bg=t["bg_panel"], fg=t["fg_text"], activebackground=t["border"], activeforeground=t["fg_text"])
        self.btn_new_chat.configure(bg=t["accent"], fg="#ffffff", activebackground=t["accent_hover"], activeforeground="#ffffff")
        self.btn_send.configure(bg=t["accent"], fg="#ffffff", activebackground=t["accent_hover"], activeforeground="#ffffff")
        self.top_bar.configure(bg=t["bg_panel"])
        for row in self.top_rows:
            row.configure(bg=t["bg_panel"])
        self.lbl_model.configure(bg=t["bg_panel"], fg=t["fg_text"])
        for rb in (self.rb_auto, self.rb_11b, self.rb_llama3, self.rb_gemini):
            rb.configure(bg=t["bg_panel"], fg=t["fg_text"], selectcolor=t["bg_input"], activebackground=t["bg_panel"], activeforeground=t["fg_text"])
        for chk in (self.chk_kb, self.chk_web, self.chk_tts, self.chk_autocorrect):
            chk.configure(bg=t["bg_panel"], fg=t["fg_text"], selectcolor=t["bg_input"], activebackground=t["bg_panel"], activeforeground=t["fg_text"])
        for btn in (self.btn_lang, self.btn_theme, self.btn_export, self.btn_calendar, self.btn_stop_tts, self.btn_settings):
            btn.configure(bg=t["bg_input"], fg=t["fg_text"], activebackground=t["border"], activeforeground=t["fg_text"])
        self.btn_theme.configure(text=self.tr("theme_day") if self.current_theme == "dark" else self.tr("theme_night"))
        self.chat_display.configure(bg=t["bg_panel"], fg=t["fg_text"], insertbackground=t["fg_text"], highlightbackground=t["border"], highlightcolor=t["accent"])
        self.chat_display.tag_configure("user", foreground=t["user_tag"], font=("Segoe UI", 10, "bold"))
        self.chat_display.tag_configure("assistant", foreground=t["ai_tag"], font=("Segoe UI", 10, "bold"))
        self.chat_display.tag_configure("system", foreground=t["sys_tag"], font=("Segoe UI", 9, "italic"))
        self.lbl_status.configure(bg=t["bg_main"], fg=t["fg_muted"])
        self.btn_attach_img.configure(bg=t["bg_panel"], fg=t["fg_text"], activebackground=t["border"], activeforeground=t["fg_text"])
        self.input_text.configure(bg=t["bg_input"], fg=t["fg_text"], insertbackground=t["fg_text"], highlightbackground=t["border"], highlightcolor=t["accent"])

    def refresh_knowledge_ui(self, silent=False):
        f_cnt, c_cnt = self.docs.refresh_knowledge_base()
        self.kb_counts = (f_cnt, c_cnt)
        self.lbl_kb_status.configure(text=self.tr("kb_status", f=f_cnt, c=c_cnt))
        if not silent:
            self.append_chat("system", self.tr("kb_refreshed", dir=KNOWLEDGE_DIR, f=f_cnt, c=c_cnt))

    def refresh_sessions_list(self):
        self.sessions_listbox.delete(0, tk.END)
        for name in self.storage.list_sessions():
            self.sessions_listbox.insert(tk.END, name)

    def start_new_session(self):
        self.storage.start_new()
        self.chat_display.configure(state=tk.NORMAL)
        self.chat_display.delete("1.0", tk.END)
        self.chat_display.configure(state=tk.DISABLED)
        self.append_chat("system", self.tr("new_session_msg"))
        self.refresh_sessions_list()

    def on_select_session(self, event):
        selection = self.sessions_listbox.curselection()
        if not selection:
            return
        session_name = self.sessions_listbox.get(selection)
        if self.storage.load(session_name):
            self.chat_display.configure(state=tk.NORMAL)
            self.chat_display.delete("1.0", tk.END)
            self.chat_display.configure(state=tk.DISABLED)
            for msg in getattr(self.storage, "messages", []):
                role = msg.get("role", "system")
                if role in ("user", "assistant"):
                    self.append_chat(role, msg.get("content", ""))
            self.set_status(self.tr("loaded_session", name=session_name))

    def load_document(self):
        file_path = filedialog.askopenfilename(
            title=self.tr("doc_dialog_title"),
            filetypes=[("Documents", "*.pdf *.docx *.epub *.txt *.md"), ("All files", "*.*")],
        )
        if not file_path:
            return
        ok, info = self.docs.load_file(file_path)
        if ok:
            self.active_doc_name = os.path.basename(file_path)
            self.lbl_doc_status.configure(text=self.tr("doc_active", name=self.active_doc_name))
            self.append_chat("system", self.tr("doc_loaded", name=self.active_doc_name, info=info))
        else:
            messagebox.showerror(self.tr("doc_err"), str(info))

    def clear_document(self):
        self.docs.clear()
        self.active_doc_name = ""
        self.lbl_doc_status.configure(text=self.tr("doc_empty"))
        self.append_chat("system", self.tr("doc_cleared"))

    def open_ebook_reader(self):
        if not getattr(self.docs, "pages", None):
            messagebox.showinfo(self.tr("reader_title"), self.tr("reader_empty"))
            return
        if self.reader_window is not None and tk.Toplevel.winfo_exists(self.reader_window.win if hasattr(self.reader_window, "win") else self.reader_window):
            return
        self.reader_window = EbookReaderWindow(
            parent=self.root,
            docs_manager=self.docs,
            tts_engine=self.tts,
            on_page_change_callback=lambda page: self.set_status(self.tr("reader_page", p=page + 1)),
        )

    def attach_image(self):
        if not self.deps.get("pil", False):
            messagebox.showwarning(self.tr("img_missing_lib"), self.tr("img_install_pil"))
            return
        from PIL import Image
        file_path = filedialog.askopenfilename(
            title=self.tr("img_dialog_title"),
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp")],
        )
        if not file_path:
            return
        try:
            self.attached_image = process_pil_image(Image.open(file_path))
            self.attached_image_name = os.path.basename(file_path)
            self.set_status(self.tr("img_attached", name=self.attached_image_name))
        except Exception as e:
            messagebox.showerror(self.tr("img_err"), self.tr("img_load_err", e=e))

    def check_calendar(self):
        def _worker():
            res = get_calendar_events(self.deps.get("calendar", False), lang=self.current_lang)
            self.root.after(0, lambda: self.append_chat("system", self.tr("cal_prefix", res=res)))
        threading.Thread(target=_worker, daemon=True).start()

    def _is_calendar_query(self, text):
        low = text.lower()
        keywords = (
            "kalendarz", "spotkani", "wydarzeni", "harmonogram", "termin", "zaplanowane", "plan na",
            "calendar", "schedule", "meeting", "event", "events", "agenda", "appointment",
        )
        return any(k in low for k in keywords)

    def on_enter_pressed(self, event):
        if event.state & 0x0001:
            return
        self.send_message()
        return "break"

    def _attach_context_menu(self, widget, allow_paste=True):
        menu = tk.Menu(widget, tearoff=0)
        if allow_paste:
            menu.add_command(label="Cut / Wytnij", command=lambda: widget.event_generate("<<Cut>>"))
        menu.add_command(label="Copy / Copy", command=lambda: widget.event_generate("<<Copy>>"))
        if allow_paste:
            menu.add_command(label="Paste / Wklej", command=lambda: widget.event_generate("<<Paste>>"))
        menu.add_separator()
        menu.add_command(label="Select All / Zaznacz wszystko", command=lambda: widget.tag_add("sel", "1.0", "end"))

        def show_menu(event):
            widget.focus_set()
            menu.tk_popup(event.x_root, event.y_root)

        widget.bind("<Button-3>", show_menu)

    def _clean_text(self, text):
        text = text.strip()
        if self.autocorrect_var.get() and text:
            text = text[0].upper() + text[1:]
            if text[-1] not in ".!?…":
                text += "."
        return text

    def append_chat(self, role, text):
        self.chat_display.configure(state=tk.NORMAL)
        if role == "user":
            user_label = load_user_settings().get("user_name", "Użytkownik").strip() or "Użytkownik"
            self.chat_display.insert(tk.END, f"{user_label}: ", "user")
            self.chat_display.insert(tk.END, f"{text}\n\n")
        elif role == "assistant":
            self.chat_display.insert(tk.END, "Fenotyp: ", "assistant")
            self.chat_display.insert(tk.END, f"{text}\n\n")
        else:
            self.chat_display.insert(tk.END, f"[{text}]\n\n", "system")
        self.chat_display.see(tk.END)
        self.chat_display.configure(state=tk.DISABLED)

    def set_status(self, text):
        self.lbl_status.configure(text=text)

    def send_message(self):
        raw_text = self.input_text.get("1.0", tk.END).strip()
        if not raw_text and self.attached_image is None:
            return
        user_msg = self._clean_text(raw_text) if raw_text else self.tr("img_sent_placeholder")
        self.input_text.delete("1.0", tk.END)
        self.append_chat("user", user_msg)
        if hasattr(self.storage, "messages"):
            self.storage.messages.append({"role": "user", "content": user_msg})
        use_web = self.web_search_var.get()
        use_kb = self.knowledge_rag_var.get()
        mode = self.model_mode_var.get()
        lang = self.current_lang
        img_data = self.attached_image
        self.attached_image = None
        self.attached_image_name = ""
        self.btn_send.configure(state=tk.DISABLED)
        self.set_status(self.tr("status_processing"))
        threading.Thread(
            target=self._process_ai_request,
            args=(user_msg, use_web, use_kb, mode, lang, img_data),
            daemon=True,
        ).start()

    def _process_ai_request(self, user_msg, use_web, use_kb, mode, lang, img_data):
        context_parts = []
        sys_prompt = SYSTEM_PROMPT_EN if lang == "en" else SYSTEM_PROMPT_PL
        if self._is_calendar_query(user_msg):
            try:
                cal_info = get_calendar_events(self.deps.get("calendar", False), lang=lang)
                if cal_info and not cal_info.startswith(("Brak skonfigurowanego", "Private iCal link not configured")):
                    context_parts.append(cal_info)
            except Exception as e:
                context_parts.append(f"[Calendar error: {e}]")
        if use_web:
            self.root.after(0, lambda: self.set_status(self.tr("status_web")))
            try:
                web_results = search_web_ddg(user_msg, max_results=5, lang=lang)
                if web_results:
                    self.last_web_results = web_results
                    context_parts.append(web_results)
            except Exception as e:
                context_parts.append(f"[Web search error: {e}]")
        if bool(getattr(self.docs, "chunks", None)) or (use_kb and bool(getattr(self.docs, "kb_chunks", None))):
            self.root.after(0, lambda: self.set_status(self.tr("status_rag")))
            try:
                rag_hits = self.docs.retrieve_relevant(user_msg, top_k=5, include_kb=use_kb, include_active_doc=True)
                if rag_hits:
                    prefix = (
                        "EXCERPTS FROM KNOWLEDGE BASE AND DOCUMENTS (MANDATORY: CITE EXACT SOURCES IN SQUARE BRACKETS):\n"
                        if lang == "en"
                        else "FRAGMENTY Z BAZY WIEDZY I DOKUMENTÓW (OBOWIĄZKOWO CYTUJ ICH ŹRÓDŁA W ODPOWIEDZI):\n"
                    )
                    context_parts.append(prefix + str(rag_hits))
            except Exception as e:
                context_parts.append(f"[RAG error: {e}]")
        final_prompt = user_msg
        if context_parts:
            instr = (
                "Use the following scientific, calendar, and documentary context to provide a rigorous, evidence-based answer in British English. Remember to cite exact source filenames in square brackets for every fact retrieved from the base:\n\n"
                if lang == "en"
                else "Wykorzystaj poniższy kontekst naukowy, kalendarzowy i dokumentacyjny, aby udzielić rzetelnej odpowiedzi po polsku. Pamiętaj o podaniu dokładnych nazw źródeł w nawiasach kwadratowych przy każdej informacji z bazy:\n\n"
            )
            q_lbl = "USER QUERY" if lang == "en" else "PYTANIE UŻYTKOWNIKA"
            final_prompt = instr + "\n\n".join(context_parts) + f"\n\n{q_lbl}: {user_msg}"
        if img_data is not None:
            img_b64, img_mime = (img_data if isinstance(img_data, tuple) else (img_data, "image/jpeg"))
            v_choice = self.vision_mode_var.get()
            if "Gemini" in v_choice:
                self.root.after(0, lambda: self.set_status(self.tr("status_gen", label="Gemini 2.0 Vision")))
                reply = query_gemini(f"{sys_prompt}\n\n{final_prompt}", img_b64=img_b64, img_mime=img_mime)
            else:
                v_model = OLLAMA_MODEL_VISION_LIGHT if "Moondream" in v_choice else OLLAMA_MODEL_VISION
                try:
                    self.root.after(0, lambda m=v_model: self.set_status(self.tr("status_gen", label=f"Vision: {m}")))
                    vision_payload = [
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": final_prompt, "images": [img_b64]},
                    ]
                    reply = query_ollama(vision_payload, model_name=v_model)
                except RuntimeError as err:
                    if "not found" in str(err).lower() and v_model == OLLAMA_MODEL_VISION_LIGHT:
                        self.root.after(0, lambda m=v_model: self.set_status(self.tr("status_pull_vis", model=m)))
                        ensure_ollama_model(v_model)
                        reply = query_ollama(vision_payload, model_name=v_model)
                    else:
                        raise
        elif mode == "gemini":
            self.root.after(0, lambda: self.set_status(self.tr("status_gen", label="Gemini 2.0 Flash")))
            reply = query_gemini(f"{sys_prompt}\n\n{final_prompt}")
        else:
            is_deep = bool(use_web or context_parts or len(user_msg) > 85)
            if mode == "11b":
                chosen_model, label = OLLAMA_MODEL_11B, "Bielik 11B"
            elif mode == "4.5b":
                chosen_model, label = OLLAMA_MODEL_4_5B, "Bielik 4.5B"
            elif mode == "llama3":
                chosen_model, label = OLLAMA_MODEL_EN_LARGE, "Llama 3 8B (EN)"
            elif lang == "en":
                chosen_model = OLLAMA_MODEL_EN_LARGE if is_deep else OLLAMA_MODEL_EN_FAST
                label = "Auto -> Llama 3 8B (EN)" if is_deep else "Auto -> Llama 3.2 3B (EN)"
            else:
                chosen_model = OLLAMA_MODEL_11B if is_deep else OLLAMA_MODEL_4_5B
                label = "Auto -> Bielik 11B" if is_deep else "Auto -> Bielik 4.5B"
            self.root.after(0, lambda: self.set_status(self.tr("status_gen", label=label)))
            history_payload = [{"role": "system", "content": sys_prompt}]
            for m in getattr(self.storage, "messages", [])[:-1][-8:]:
                if m.get("role") in ("user", "assistant"):
                    history_payload.append({"role": m["role"], "content": m["content"]})
            history_payload.append({"role": "user", "content": final_prompt})
            reply = query_ollama(history_payload, model_name=chosen_model)
        self.root.after(0, lambda: self._finalize_reply(reply, lang))

    def _finalize_reply(self, reply, lang):
        self.last_ai_reply = reply
        self.append_chat("assistant", reply)
        if hasattr(self.storage, "messages"):
            self.storage.messages.append({"role": "assistant", "content": reply})
        try:
            self.storage.save()
            self.refresh_sessions_list()
        except Exception:
            pass
        if self.tts_enabled_var.get() and reply:
            self.tts.speak(reply, lang=lang)
        self.btn_send.configure(state=tk.NORMAL)
        self.set_status(self.tr("ready"))
