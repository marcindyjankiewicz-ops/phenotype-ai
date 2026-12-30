import json
import os
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from config import BASE_DIR
from settings_manager import load_user_settings

REFERRALS_FILE = os.path.join(BASE_DIR, "referrals.json")

def load_referrals():
    if os.path.exists(REFERRALS_FILE):
        try:
            with open(REFERRALS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def save_referrals(items):
    with open(REFERRALS_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=4, ensure_ascii=False)

def get_overdue_referrals_summary(days_threshold=7):
    items = load_referrals()
    overdue = []
    today = datetime.now().date()
    for item in items:
        status = item.get("status", "")
        ubrn = item.get("ubrn", "").strip()
        if status in ("Appointment Booked", "Completed"):
            continue
        try:
            ref_date = datetime.strptime(item.get("date_issued", ""), "%Y-%m-%d").date()
            elapsed = (today - ref_date).days
            if elapsed >= days_threshold and (not ubrn or status == "Awaiting UBRN"):
                overdue.append(f"- {item.get('specialty')} ({item.get('hospital')}) — issued {item.get('date_issued')} ({elapsed} days ago, UBRN: {ubrn or 'MISSING'})")
        except Exception:
            continue
    return overdue

def open_referral_tracker_dialog(app):
    t = app.themes[app.current_theme]
    is_en = (app.current_lang == "en")

    win = tk.Toplevel(app.root)
    win.title("NHS e-RS Referral & UBRN Tracker" if is_en else "Rejestr Skierowań NHS e-RS / UBRN")
    win.geometry("860x580")
    win.configure(bg=t["bg_main"])
    win.transient(app.root)

    main_f = tk.Frame(win, bg=t["bg_main"], padx=14, pady=12)
    main_f.pack(fill=tk.BOTH, expand=True)

    # Formularz dodawania nowego skierowania
    form_box = tk.LabelFrame(
        main_f,
        text="Add / Update GP Referral" if is_en else "Dodaj nowe skierowanie GP (NHS e-RS)",
        font=("Segoe UI", 9, "bold"), bg=t["bg_main"], fg=t["fg_text"], padx=10, pady=8
    )
    form_box.pack(fill=tk.X, pady=(0, 10))

    row_a = tk.Frame(form_box, bg=t["bg_main"])
    row_a.pack(fill=tk.X, pady=3)

    tk.Label(row_a, text="Date (YYYY-MM-DD):" if is_en else "Data (RRRR-MM-DD):", bg=t["bg_main"], fg=t["fg_text"], font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
    ent_date = tk.Entry(row_a, width=12, bg=t["bg_input"], fg=t["fg_text"], insertbackground=t["fg_text"], relief=tk.FLAT)
    ent_date.pack(side=tk.LEFT, padx=(4, 12))
    ent_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

    tk.Label(row_a, text="Specialty:" if is_en else "Poradnia:", bg=t["bg_main"], fg=t["fg_text"], font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
    ent_spec = tk.Entry(row_a, width=22, bg=t["bg_input"], fg=t["fg_text"], insertbackground=t["fg_text"], relief=tk.FLAT)
    ent_spec.pack(side=tk.LEFT, padx=(4, 12))

    tk.Label(row_a, text="Hospital / Trust:" if is_en else "Szpital / Trust:", bg=t["bg_main"], fg=t["fg_text"], font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
    ent_hosp = tk.Entry(row_a, width=24, bg=t["bg_input"], fg=t["fg_text"], insertbackground=t["fg_text"], relief=tk.FLAT)
    ent_hosp.pack(side=tk.LEFT, padx=(4, 0), fill=tk.X, expand=True)

    row_b = tk.Frame(form_box, bg=t["bg_main"])
    row_b.pack(fill=tk.X, pady=(6, 2))

    tk.Label(row_b, text="12-digit UBRN:" if is_en else "Numer UBRN (12 cyfr):", bg=t["bg_main"], fg=t["fg_text"], font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
    ent_ubrn = tk.Entry(row_b, width=18, bg=t["bg_input"], fg=t["fg_text"], insertbackground=t["fg_text"], relief=tk.FLAT)
    ent_ubrn.pack(side=tk.LEFT, padx=(4, 12))

    tk.Label(row_b, text="Urgency:" if is_en else "Tryb:", bg=t["bg_main"], fg=t["fg_text"], font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
    urgency_var = tk.StringVar(value="Routine")
    opt_urg = tk.OptionMenu(row_b, urgency_var, "Routine", "Urgent", "2WW (Cancer Pathway)")
    opt_urg.config(font=("Segoe UI", 8), bg=t["bg_input"], fg=t["fg_text"], relief=tk.FLAT, highlightthickness=0)
    opt_urg.pack(side=tk.LEFT, padx=(4, 12))

    tk.Label(row_b, text="Status:", bg=t["bg_main"], fg=t["fg_text"], font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
    status_var = tk.StringVar(value="Awaiting UBRN")
    opt_stat = tk.OptionMenu(row_b, status_var, "Awaiting UBRN", "Logged in e-RS", "Appointment Booked", "Chased with GP", "Completed")
    opt_stat.config(font=("Segoe UI", 8), bg=t["bg_input"], fg=t["fg_text"], relief=tk.FLAT, highlightthickness=0)
    opt_stat.pack(side=tk.LEFT, padx=(4, 12))

    # Tabela skierowań
    cols = ("date", "specialty", "hospital", "ubrn", "urgency", "status", "days")
    tree = ttk.Treeview(main_f, columns=cols, show="headings", height=11)
    headings = {
        "date": "Date Issued" if is_en else "Data",
        "specialty": "Specialty" if is_en else "Poradnia",
        "hospital": "Hospital / NHS Trust" if is_en else "Szpital",
        "ubrn": "UBRN (e-RS)",
        "urgency": "Priority" if is_en else "Tryb",
        "status": "Status",
        "days": "Days" if is_en else "Dni",
    }
    widths = {"date": 95, "specialty": 150, "hospital": 180, "ubrn": 120, "urgency": 100, "status": 130, "days": 55}
    for c in cols:
        tree.heading(c, text=headings[c])
        tree.column(c, width=widths[c], anchor="w")
    tree.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

    def refresh_table():
        for row in tree.get_children():
            tree.delete(row)
        today = datetime.now().date()
        for idx, item in enumerate(load_referrals()):
            try:
                d_obj = datetime.strptime(item.get("date_issued", ""), "%Y-%m-%d").date()
                days_str = f"{(today - d_obj).days}d"
            except Exception:
                days_str = "-"
            tree.insert("", tk.END, iid=str(idx), values=(
                item.get("date_issued", ""),
                item.get("specialty", ""),
                item.get("hospital", ""),
                item.get("ubrn", "") or "MISSING",
                item.get("urgency", "Routine"),
                item.get("status", "Awaiting UBRN"),
                days_str,
            ))

    def add_entry():
        spec = ent_spec.get().strip()
        if not spec:
            messagebox.showwarning("Missing field", "Please enter the clinic specialty (e.g. ENT, Neurology).")
            return
        items = load_referrals()
        items.append({
            "date_issued": ent_date.get().strip() or datetime.now().strftime("%Y-%m-%d"),
            "specialty": spec,
            "hospital": ent_hosp.get().strip() or "NHS Trust",
            "ubrn": ent_ubrn.get().strip(),
            "urgency": urgency_var.get(),
            "status": status_var.get(),
        })
        save_referrals(items)
        ent_spec.delete(0, tk.END)
        ent_hosp.delete(0, tk.END)
        ent_ubrn.delete(0, tk.END)
        refresh_table()

    def delete_selected():
        sel = tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        items = load_referrals()
        if 0 <= idx < len(items):
            items.pop(idx)
            save_referrals(items)
            refresh_table()

    def generate_gp_chase_letter():
        sel = tree.selection()
        if not sel:
            messagebox.showinfo("Select referral", "Select a referral row first to generate a GP Surgery e-RS inquiry.")
            return
        idx = int(sel[0])
        items = load_referrals()
        item = items[idx]
        user_name = load_user_settings().get("user_name", "Patient")
        letter = (
            f"Subject: e-Referral Service (e-RS) UBRN Inquiry — {item.get('specialty')} Referral ({item.get('date_issued')})\n\n"
            f"Dear GP Surgery Administrative / Secretarial Team,\n\n"
            f"I am writing to kindly request confirmation of my {item.get('urgency')} referral to {item.get('specialty')} "
            f"({item.get('hospital')}), which was discussed/issued on {item.get('date_issued')}.\n\n"
            f"Currently, this referral is not visible in my NHS App / e-Referral Service record, and I have not yet received "
            f"the 12-digit Unique Booking Reference Number (UBRN). Could you please confirm whether the referral has been "
            f"processed on e-RS and provide my UBRN so I can track or book the appointment directly?\n\n"
            f"Thank you very much for your assistance.\n\n"
            f"Kind regards,\n{user_name}"
        )
        win.clipboard_clear()
        win.clipboard_append(letter)
        app.append_chat("assistant", f"Wygenerowano i skopiowano do schowka gotową wiadomość do GP Surgery (NHS e-RS):\n\n{letter}")
        messagebox.showinfo(
            "Copied to Clipboard" if is_en else "Skopiowano do schowka",
            "Formal GP Surgery e-RS inquiry copied to clipboard and pasted into chat."
            if is_en else
            "Gotowa wiadomość do GP Surgery została skopiowana do schowka i wklejona do okna rozmowy."
        )

    tk.Button(
        row_b, text="+ Add Referral" if is_en else "+ Dodaj skierowanie",
        font=("Segoe UI", 8, "bold"), bg=t["accent"], fg="#ffffff",
        relief=tk.FLAT, cursor="hand2", padx=10, pady=3, command=add_entry
    ).pack(side=tk.RIGHT)

    bottom_btns = tk.Frame(main_f, bg=t["bg_main"])
    bottom_btns.pack(fill=tk.X)

    tk.Button(
        bottom_btns, text="📋 Generate GP Surgery UBRN Inquiry (Copy)" if is_en else "📋 Generuj zapytanie do GP o numer UBRN (Kopiuj)",
        font=("Segoe UI", 9, "bold"), bg=t["accent"], fg="#ffffff",
        relief=tk.FLAT, cursor="hand2", padx=12, pady=5, command=generate_gp_chase_letter
    ).pack(side=tk.LEFT)

    tk.Button(
        bottom_btns, text="Delete Selected" if is_en else "Usuń zaznaczone",
        font=("Segoe UI", 8), bg=t["bg_panel"], fg=t["fg_text"],
        relief=tk.FLAT, cursor="hand2", padx=10, pady=5, command=delete_selected
    ).pack(side=tk.RIGHT)
    refresh_table()