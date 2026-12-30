import tkinter as tk
from tkinter import filedialog, messagebox
from config import KNOWLEDGE_DIR
from export_docx import export_research_document


def open_export_docx_dialog(app):
    messages = getattr(app.storage, "messages", [])
    if not messages:
        messagebox.showinfo(app.tr("exp_win_title"), app.tr("exp_empty_msg"), parent=app.root)
        return

    t = app.themes[app.current_theme]
    win = tk.Toplevel(app.root)
    win.title(app.tr("exp_win_title"))
    win.geometry("460x260")
    win.configure(bg=t["bg_main"])
    win.transient(app.root)
    win.grab_set()

    frame = tk.Frame(win, bg=t["bg_main"], padx=16, pady=16)
    frame.pack(fill=tk.BOTH, expand=True)

    tk.Label(
        frame,
        text=app.tr("exp_doc_title_lbl"),
        font=("Segoe UI", 9, "bold"),
        bg=t["bg_main"],
        fg=t["fg_text"],
    ).pack(anchor="w")

    entry_title = tk.Entry(
        frame,
        font=("Segoe UI", 10),
        bg=t["bg_input"],
        fg=t["fg_text"],
        insertbackground=t["fg_text"],
        relief=tk.FLAT,
        highlightthickness=1,
        highlightbackground=t["border"],
    )
    entry_title.pack(fill=tk.X, pady=(4, 12))
    entry_title.insert(0, app.tr("exp_default_title"))

    tk.Label(
        frame,
        text=app.tr("exp_scope_lbl"),
        font=("Segoe UI", 9, "bold"),
        bg=t["bg_main"],
        fg=t["fg_text"],
    ).pack(anchor="w", pady=(0, 4))

    scope_var = tk.StringVar(value="last")

    tk.Radiobutton(
        frame,
        text=app.tr("exp_scope_last"),
        variable=scope_var,
        value="last",
        font=("Segoe UI", 9),
        bg=t["bg_main"],
        fg=t["fg_text"],
        selectcolor=t["bg_input"],
        activebackground=t["bg_main"],
        activeforeground=t["fg_text"],
    ).pack(anchor="w", pady=2)

    tk.Radiobutton(
        frame,
        text=app.tr("exp_scope_session"),
        variable=scope_var,
        value="session",
        font=("Segoe UI", 9),
        bg=t["bg_main"],
        fg=t["fg_text"],
        selectcolor=t["bg_input"],
        activebackground=t["bg_main"],
        activeforeground=t["fg_text"],
    ).pack(anchor="w", pady=2)

    def do_export():
        doc_title = entry_title.get().strip() or app.tr("exp_default_title")
        filepath = filedialog.asksaveasfilename(
            parent=win,
            title=app.tr("exp_win_title"),
            defaultextension=".docx",
            initialfile="Fenotyp_Report.docx",
            filetypes=[("Word Document", "*.docx"), ("All files", "*.*")],
        )
        if not filepath:
            return
        ok, res = export_research_document(
            filepath=filepath,
            title=doc_title,
            messages=messages,
            scope=scope_var.get(),
            lang=app.current_lang,
            web_results=app.last_web_results,
        )
        if ok:
            app.append_chat("system", app.tr("exp_saved_msg", path=res))
            win.destroy()
        else:
            messagebox.showerror(app.tr("exp_err"), str(res), parent=win)

    btn_bar = tk.Frame(frame, bg=t["bg_main"])
    btn_bar.pack(fill=tk.X, side=tk.BOTTOM)

    tk.Button(
        btn_bar,
        text=app.tr("kb_cancel"),
        font=("Segoe UI", 9),
        bg=t["bg_panel"],
        fg=t["fg_text"],
        relief=tk.FLAT,
        cursor="hand2",
        padx=12,
        pady=5,
        command=win.destroy,
    ).pack(side=tk.RIGHT, padx=(8, 0))

    tk.Button(
        btn_bar,
        text=app.tr("exp_save_btn"),
        font=("Segoe UI", 9, "bold"),
        bg=t["accent"],
        fg="#ffffff",
        relief=tk.FLAT,
        cursor="hand2",
        padx=14,
        pady=5,
        command=do_export,
    ).pack(side=tk.RIGHT)


def open_add_knowledge_dialog(app):
    t = app.themes[app.current_theme]
    win = tk.Toplevel(app.root)
    win.title(app.tr("kb_win_title", dir=KNOWLEDGE_DIR))
    win.geometry("660x520")
    win.configure(bg=t["bg_main"])
    win.transient(app.root)
    win.grab_set()

    frame = tk.Frame(win, bg=t["bg_main"], padx=14, pady=14)
    frame.pack(fill=tk.BOTH, expand=True)

    tk.Label(frame, text=app.tr("kb_entry_title"), font=("Segoe UI", 9, "bold"), bg=t["bg_main"], fg=t["fg_text"]).pack(anchor="w")
    entry_title = tk.Entry(frame, font=("Segoe UI", 10), bg=t["bg_input"], fg=t["fg_text"], insertbackground=t["fg_text"], relief=tk.FLAT, highlightthickness=1, highlightbackground=t["border"])
    entry_title.pack(fill=tk.X, pady=(4, 10))
    entry_title.insert(0, app.tr("kb_default_title"))

    tk.Label(frame, text=app.tr("kb_source_lbl"), font=("Segoe UI", 9, "bold"), bg=t["bg_main"], fg=t["fg_text"]).pack(anchor="w")
    entry_source = tk.Entry(frame, font=("Segoe UI", 9), bg=t["bg_input"], fg=t["fg_text"], insertbackground=t["fg_text"], relief=tk.FLAT, highlightthickness=1, highlightbackground=t["border"])
    entry_source.pack(fill=tk.X, pady=(4, 10))
    entry_source.insert(0, app.tr("kb_default_source"))

    quick_bar = tk.Frame(frame, bg=t["bg_main"])
    quick_bar.pack(fill=tk.X, pady=(0, 6))
    tk.Label(quick_bar, text=app.tr("kb_quick_lbl"), font=("Segoe UI", 8, "bold"), bg=t["bg_main"], fg=t["fg_muted"]).pack(side=tk.LEFT, padx=(0, 6))

    def insert_web():
        if not app.last_web_results:
            messagebox.showinfo(app.tr("kb_no_data"), app.tr("kb_no_web_msg"), parent=win)
            return
        txt_content.delete("1.0", tk.END)
        txt_content.insert("1.0", app.last_web_results)
        entry_source.delete(0, tk.END)
        entry_source.insert(0, "DuckDuckGo Web Search")

    def insert_reply():
        if not app.last_ai_reply:
            messagebox.showinfo(app.tr("kb_no_data"), app.tr("kb_no_reply_msg"), parent=win)
            return
        txt_content.delete("1.0", tk.END)
        txt_content.insert("1.0", app.last_ai_reply)
        entry_source.delete(0, tk.END)
        entry_source.insert(0, "Fenotyp Synthesis / Hypothesis")

    tk.Button(quick_bar, text=app.tr("kb_ins_web"), font=("Segoe UI", 8), bg=t["bg_panel"], fg=t["fg_text"], relief=tk.FLAT, cursor="hand2", padx=8, pady=3, command=insert_web).pack(side=tk.LEFT, padx=3)
    tk.Button(quick_bar, text=app.tr("kb_ins_reply"), font=("Segoe UI", 8), bg=t["bg_panel"], fg=t["fg_text"], relief=tk.FLAT, cursor="hand2", padx=8, pady=3, command=insert_reply).pack(side=tk.LEFT, padx=3)

    tk.Label(frame, text=app.tr("kb_content_lbl"), font=("Segoe UI", 9, "bold"), bg=t["bg_main"], fg=t["fg_text"]).pack(anchor="w", pady=(4, 4))
    txt_content = tk.Text(frame, wrap=tk.WORD, font=("Segoe UI", 10), bg=t["bg_input"], fg=t["fg_text"], insertbackground=t["fg_text"], relief=tk.FLAT, highlightthickness=1, highlightbackground=t["border"], padx=8, pady=8)
    txt_content.pack(fill=tk.BOTH, expand=True, pady=(0, 12))
    is_en = (app.current_lang == "en")

    def insert_clipboard():
        try:
            clip_text = win.clipboard_get()
            if clip_text:
                txt_content.insert(tk.INSERT, clip_text)
        except Exception:
            pass

    tk.Button(
        quick_bar,
        text="📋 Paste from Clipboard" if is_en else "📋 Wklej ze schowka",
        font=("Segoe UI", 8, "bold"),
        bg=t["accent"],
        fg="#ffffff",
        relief=tk.FLAT,
        cursor="hand2",
        padx=8,
        pady=3,
        command=insert_clipboard
    ).pack(side=tk.LEFT, padx=3)

    ctx_menu = tk.Menu(txt_content, tearoff=0)
    ctx_menu.add_command(label="Wytnij / Cut", command=lambda: txt_content.event_generate("<<Cut>>"))
    ctx_menu.add_command(label="Kopiuj / Copy", command=lambda: txt_content.event_generate("<<Copy>>"))
    ctx_menu.add_command(label="Wklej / Paste", command=lambda: txt_content.event_generate("<<Paste>>"))
    ctx_menu.add_separator()
    ctx_menu.add_command(label="Zaznacz wszystko / Select All", command=lambda: txt_content.tag_add("sel", "1.0", "end"))

    def show_ctx_menu(event):
        txt_content.focus_set()
        ctx_menu.tk_popup(event.x_root, event.y_root)

    txt_content.bind("<Button-3>", show_ctx_menu)

    def save_entry():
        ok, res = app.docs.save_to_knowledge_base(entry_title.get().strip(), txt_content.get("1.0", tk.END).strip(), source_info=entry_source.get().strip())
        if ok:
            app.refresh_knowledge_ui(silent=True)
            app.append_chat("system", app.tr("kb_saved_msg", res=res, dir=KNOWLEDGE_DIR))
            win.destroy()
        else:
            messagebox.showwarning(app.tr("kb_save_err"), str(res), parent=win)

    btn_bar = tk.Frame(frame, bg=t["bg_main"])
    btn_bar.pack(fill=tk.X)
    tk.Button(btn_bar, text=app.tr("kb_cancel"), font=("Segoe UI", 9), bg=t["bg_panel"], fg=t["fg_text"], relief=tk.FLAT, cursor="hand2", padx=14, pady=6, command=win.destroy).pack(side=tk.RIGHT, padx=(8, 0))
    tk.Button(btn_bar, text=app.tr("kb_save"), font=("Segoe UI", 9, "bold"), bg=t["accent"], fg="#ffffff", relief=tk.FLAT, cursor="hand2", padx=16, pady=6, command=save_entry).pack(side=tk.RIGHT)

def open_settings_dialog(app):
    from settings_manager import load_user_settings, save_user_settings

    t = app.themes[app.current_theme]
    settings = load_user_settings()
    is_en = (app.current_lang == "en")

    win = tk.Toplevel(app.root)
    win.title("Settings — User, API & Google Calendar" if is_en else "Ustawienia — Użytkownik, API i Kalendarz Google")
    win.geometry("540x480")
    win.configure(bg=t["bg_main"])
    win.transient(app.root)
    win.grab_set()

    frame = tk.Frame(win, bg=t["bg_main"], padx=16, pady=14)
    frame.pack(fill=tk.BOTH, expand=True)

    def make_field(label_text, initial_val, show_char=None):
        tk.Label(
            frame, text=label_text, font=("Segoe UI", 9, "bold"),
            bg=t["bg_main"], fg=t["fg_text"]
        ).pack(anchor="w", pady=(6, 2))
        ent = tk.Entry(
            frame, font=("Segoe UI", 9), bg=t["bg_input"], fg=t["fg_text"],
            insertbackground=t["fg_text"], relief=tk.FLAT,
            highlightthickness=1, highlightbackground=t["border"],
            show=show_char if show_char else ""
        )
        ent.pack(fill=tk.X, pady=(0, 4))
        ent.insert(0, initial_val or "")
        return ent

    ent_user = make_field(
        "User name / Title (e.g. Dr Smith, Miss Anna, Marcin):" if is_en else "Imię / Tytuł rozmówcy (np. Dr Kowalski, Miss Anna, Marcin):",
        settings.get("user_name", "")
    )
    ent_cal_owner = make_field(
        "Google Calendar owner / Clinic room name:" if is_en else "Właściciel Kalendarza Google (np. Gabinet 1, Dr Nowak):",
        settings.get("calendar_owner", "")
    )
    ent_cal_url = make_field(
        "Google Calendar secret iCal URL (.ics):" if is_en else "Tajny link iCal (.ics) z Kalendarza Google:",
        settings.get("calendar_ics_url", "")
    )
    ent_api_key = make_field(
        "Custom Cloud API Key (optional BYOK):" if is_en else "Własny klucz API (opcjonalnie — dowolny dostawca):",
        settings.get("custom_api_key", ""),
        show_char="*"
    )
    ent_api_url = make_field(
        "Custom API Endpoint URL (leave empty for default):" if is_en else "Adres serwera API (zostaw puste dla domyślnego):",
        settings.get("custom_api_url", "")
    )
    ent_model = make_field(
        "Cloud Model Name (e.g. gemini-2.0-flash, gpt-4o-mini):" if is_en else "Nazwa modelu chmurowego (np. gemini-2.0-flash, gpt-4o-mini):",
        settings.get("custom_model_name", "")
    )

    def save_all():
        updated = {
            **settings,
            "user_name": ent_user.get().strip() or "Użytkownik",
            "calendar_owner": ent_cal_owner.get().strip() or "Domyślny kalendarz",
            "calendar_ics_url": ent_cal_url.get().strip(),
            "custom_api_key": ent_api_key.get().strip(),
            "custom_api_url": ent_api_url.get().strip(),
            "custom_model_name": ent_model.get().strip() or "gemini-2.0-flash",
        }
        save_user_settings(updated)
        msg = (
            f"Settings saved for: {updated['user_name']} (Calendar: {updated['calendar_owner']})."
            if is_en else
            f"Zapisano ustawienia dla: {updated['user_name']} (Kalendarz: {updated['calendar_owner']})."
        )
        app.append_chat("system", msg)
        win.destroy()

    btn_bar = tk.Frame(frame, bg=t["bg_main"])
    btn_bar.pack(fill=tk.X, side=tk.BOTTOM, pady=(12, 0))

    tk.Button(
        btn_bar, text="Cancel" if is_en else "Anuluj",
        font=("Segoe UI", 9), bg=t["bg_panel"], fg=t["fg_text"],
        relief=tk.FLAT, cursor="hand2", padx=12, pady=5, command=win.destroy
    ).pack(side=tk.RIGHT, padx=(8, 0))

    tk.Button(
        btn_bar, text="Save Settings" if is_en else "Zapisz ustawienia",
        font=("Segoe UI", 9, "bold"), bg=t["accent"], fg="#ffffff",
        relief=tk.FLAT, cursor="hand2", padx=14, pady=5, command=save_all
    ).pack(side=tk.RIGHT)
   
