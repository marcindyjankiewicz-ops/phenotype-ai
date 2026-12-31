import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from config import OLLAMA_MODEL_11B, OLLAMA_MODEL_EN_LARGE
from ai_clients import query_ollama

SMS_TEMPLATES = {
    "e-RS Referral Sent (with UBRN)": (
        "NHS GP Surgery: Your referral to [Specialty] at [Hospital] has been submitted via e-RS. "
        "Your UBRN is [12-digit UBRN]. You can book via the NHS App or call 0345 608 8888."
    ),
    "Blood Test / Routine Review": (
        "NHS GP Surgery: Please book a routine blood test appointment with our nursing team via the NHS App "
        "or by calling reception on [Phone]. Reply CANCEL if no longer needed."
    ),
    "Non-Urgent Results Follow-Up": (
        "NHS GP Surgery: A clinician has reviewed your recent test results and would like to discuss them with you. "
        "Please book a routine telephone review via reception on [Phone]."
    ),
    "Appointment Reminder": (
        "NHS GP Surgery: Reminder of your appointment with [Clinician] on [Date] at [Time]. "
        "If you cannot attend, please reply CANCEL or call [Phone] so we can offer this slot to another patient."
    ),
}

SENSITIVE_KEYWORDS = (
    "cancer", "carcinoma", "hiv", "hepatitis", "psychiatric", "suicide", "overdose",
    "abortion", "std", "sti", "chlamydia", "gonorrhoea", "syphilis", "diagnosis:",
    "nowotwór", "rak", "diagnoza:", "psychiatr", "samobój",
)

def open_clinic_bridge_dialog(app):
    t = app.themes[app.current_theme]
    is_en = (app.current_lang == "en")

    win = tk.Toplevel(app.root)
    win.title(
        "NHS SMS & International Medical Record Bridge (100% Local)"
        if is_en else
        "Most Dokumentacji Zagranicznej & Audytor SMS NHS (100% Lokalnie)"
    )
    win.geometry("880x640")
    win.configure(bg=t["bg_main"])
    win.transient(app.root)

    notebook = ttk.Notebook(win)
    notebook.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

    # =========================================================================
    # ZAKŁADKA 1: INTERNATIONAL MEDICAL RECORD BRIDGE (DOKUMENTACJA ZAGRANICZNA)
    # =========================================================================
    tab_bridge = tk.Frame(notebook, bg=t["bg_main"], padx=12, pady=10)
    notebook.add(
        tab_bridge,
        text="🌍 International Medical Record Bridge" if is_en else "🌍 Dokumentacja Zagraniczna -> GP Note"
    )

    tk.Label(
        tab_bridge,
        text=(
            "Translate & structure foreign specialist reports (e.g. Polish PDF/DOCX/text) into a concise UK GP note (EMIS / SystmOne) — 100% Offline via Ollama:"
            if is_en else
            "Przetłumacz i ułóż zagraniczną opinię lekarską (PDF/DOCX/tekst) w zwięzłą notatkę dla lekarza GP (EMIS / SystmOne) — 100% lokalnie w Ollamie:"
        ),
        font=("Segoe UI", 9, "bold"), bg=t["bg_main"], fg=t["fg_text"], wraplength=820, justify=tk.LEFT
    ).pack(anchor="w", pady=(0, 6))

    top_bridge_bar = tk.Frame(tab_bridge, bg=t["bg_main"])
    top_bridge_bar.pack(fill=tk.X, pady=(0, 6))

    tk.Label(
        top_bridge_bar,
        text="Source Language:" if is_en else "Język dokumentu:",
        font=("Segoe UI", 8, "bold"), bg=t["bg_main"], fg=t["fg_muted"]
    ).pack(side=tk.LEFT)

    src_lang_var = tk.StringVar(value="Polish -> British English (NHS GP Format)")
    opt_src = tk.OptionMenu(
        top_bridge_bar, src_lang_var,
        "Polish -> British English (NHS GP Format)",
        "Auto-Detect -> British English (NHS GP Format)",
        "English -> Polish (Patient Explanation)"
    )
    opt_src.config(font=("Segoe UI", 8), bg=t["bg_input"], fg=t["fg_text"], relief=tk.FLAT, highlightthickness=0)
    opt_src.pack(side=tk.LEFT, padx=(6, 12))

    txt_foreign = tk.Text(
        tab_bridge, height=9, wrap=tk.WORD, font=("Segoe UI", 9),
        bg=t["bg_input"], fg=t["fg_text"], insertbackground=t["fg_text"],
        relief=tk.FLAT, highlightthickness=1, highlightbackground=t["border"], padx=8, pady=6
    )
    txt_foreign.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

    def paste_foreign():
        try:
            clip = win.clipboard_get()
            if clip:
                txt_foreign.insert(tk.INSERT, clip)
        except Exception:
            pass

    def load_foreign_file():
        path = filedialog.askopenfilename(
            title="Select Foreign Medical Document",
            filetypes=[("Documents", "*.pdf *.docx *.txt *.md"), ("All files", "*.*")],
            parent=win
        )
        if not path:
            return
        try:
            ext = os.path.splitext(path)[1].lower()
            extracted = ""
            if ext == ".pdf":
                from pypdf import PdfReader
                reader = PdfReader(path)
                extracted = "\n".join(page.extract_text() or "" for page in reader.pages)
            elif ext == ".docx":
                from docx import Document
                doc = Document(path)
                extracted = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
            else:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    extracted = f.read()
            if extracted.strip():
                txt_foreign.delete("1.0", tk.END)
                txt_foreign.insert("1.0", extracted.strip())
            else:
                messagebox.showwarning("Empty text", "Could not extract text (scanned image PDF?).", parent=win)
        except Exception as e:
            messagebox.showerror("File Error", str(e), parent=win)

    tk.Button(
        top_bridge_bar, text="📂 Load PDF/DOCX" if is_en else "📂 Wczytaj PDF/DOCX",
        font=("Segoe UI", 8, "bold"), bg=t["bg_panel"], fg=t["fg_text"],
        relief=tk.FLAT, cursor="hand2", padx=8, pady=3, command=load_foreign_file
    ).pack(side=tk.RIGHT, padx=(4, 0))

    tk.Button(
        top_bridge_bar, text="📋 Paste Text" if is_en else "📋 Wklej tekst",
        font=("Segoe UI", 8, "bold"), bg=t["bg_panel"], fg=t["fg_text"],
        relief=tk.FLAT, cursor="hand2", padx=8, pady=3, command=paste_foreign
    ).pack(side=tk.RIGHT, padx=4)

    lbl_bridge_status = tk.Label(
        tab_bridge, text="Ready (100% Local Ollama Inference)" if is_en else "Gotowy (100% lokalna analiza Ollama)",
        font=("Segoe UI", 8), bg=t["bg_main"], fg=t["fg_muted"]
    )
    lbl_bridge_status.pack(anchor="w")

    txt_gp_note = tk.Text(
        tab_bridge, height=11, wrap=tk.WORD, font=("Segoe UI", 9),
        bg=t["bg_panel"], fg=t["fg_text"], insertbackground=t["fg_text"],
        relief=tk.FLAT, highlightthickness=1, highlightbackground=t["border"], padx=8, pady=6
    )
    txt_gp_note.pack(fill=tk.BOTH, expand=True, pady=(4, 8))

    btn_convert = tk.Button(
        tab_bridge,
        text="🩺 Translate & Structure for NHS GP (EMIS / SystmOne)" if is_en else "🩺 Przetłumacz na notatkę dla lekarza GP (NHS)",
        font=("Segoe UI", 9, "bold"), bg=t["accent"], fg="#ffffff",
        relief=tk.FLAT, cursor="hand2", padx=12, pady=5
    )
    btn_convert.pack(side=tk.LEFT)

    def copy_gp_note():
        res = txt_gp_note.get("1.0", tk.END).strip()
        if not res:
            return
        win.clipboard_clear()
        win.clipboard_append(res)
        app.append_chat("assistant", f"International Medical Record Bridge — Structured GP Summary:\n\n{res}")
        messagebox.showinfo("Copied", "Structured GP summary copied to clipboard and added to chat.", parent=win)

    tk.Button(
        tab_bridge, text="📋 Copy GP Summary" if is_en else "📋 Kopiuj notatkę GP",
        font=("Segoe UI", 9), bg=t["bg_panel"], fg=t["fg_text"],
        relief=tk.FLAT, cursor="hand2", padx=10, pady=5, command=copy_gp_note
    ).pack(side=tk.RIGHT)

    def run_bridge_translation():
        raw_doc = txt_foreign.get("1.0", tk.END).strip()
        if not raw_doc:
            messagebox.showwarning("Missing text", "Paste or load a medical document first.", parent=win)
            return
        btn_convert.configure(state=tk.DISABLED)
        lbl_bridge_status.configure(text="Translating & structuring locally via Ollama... Please wait.")
        direction = src_lang_var.get()

        def _worker():
            try:
                if "Polish (Patient" in direction:
                    sys_msg = (
                        "You are a helpful medical communication assistant. Translate the English clinical letter into clear, "
                        "reassuring, accurate Polish for the patient, explaining medical terms simply."
                    )
                    chosen_model = OLLAMA_MODEL_11B
                else:
                    sys_msg = (
                        "You are an NHS Primary Care Clinical Documentation Assistant. Translate the foreign specialist report "
                        "into concise, objective British English medical terminology suitable for an NHS GP record (EMIS Web / SystmOne). "
                        "Structure strictly into:\n"
                        "1. ORIGIN & SPECIALTY (Country, specialty, date if stated)\n"
                        "2. CLINICAL FINDINGS & SPECIALIST OPINION\n"
                        "3. COMPLETED INVESTIGATIONS / IMAGING / LABS\n"
                        "4. RECOMMENDED FURTHER INVESTIGATIONS & CLINICAL RATIONALE (e.g. CT/MRI/bloods suggested by specialist, "
                        "noting that an NHS GP must evaluate and issue a UK NHS referral if clinically indicated)\n"
                        "End with: '[Translated locally via Phenotype AI Admin — Non-clinical administrative translation aid; requires UK GP clinical review]'"
                    )
                    chosen_model = OLLAMA_MODEL_EN_LARGE

                payload = [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": f"SOURCE MEDICAL DOCUMENT:\n\n{raw_doc[:12000]}"}
                ]
                reply = query_ollama(payload, model_name=chosen_model)
                win.after(0, lambda: _finish_bridge(reply, None))
            except Exception as exc:
                win.after(0, lambda m=str(exc): _finish_bridge("", m))
        def _finish_bridge(reply, err):
            btn_convert.configure(state=tk.NORMAL)
            if err:
                lbl_bridge_status.configure(text=f"Error: {err}")
                messagebox.showerror("Ollama Error", err, parent=win)
            else:
                lbl_bridge_status.configure(text="Completed locally (Zero cloud data transfer).")
                txt_gp_note.delete("1.0", tk.END)
                txt_gp_note.insert("1.0", reply)
        threading.Thread(target=_worker, daemon=True).start()
    btn_convert.configure(command=run_bridge_translation)
    # =========================================================================
    # ZAKŁADKA 2: NHS PATIENT SMS AUDITOR & GENERATOR
    # =========================================================================
    tab_sms = tk.Frame(notebook, bg=t["bg_main"], padx=12, pady=10)
    notebook.add(
        tab_sms,
        text="📱 NHS Patient SMS Auditor" if is_en else "📱 Audytor i Generator SMS NHS"
    )
    sms_top = tk.Frame(tab_sms, bg=t["bg_main"])
    sms_top.pack(fill=tk.X, pady=(0, 8))
    tk.Label(
        sms_top, text="NHS Template:" if is_en else "Szablon SMS NHS:",
        font=("Segoe UI", 9, "bold"), bg=t["bg_main"], fg=t["fg_text"]
    ).pack(side=tk.LEFT)
    tpl_var = tk.StringVar(value=list(SMS_TEMPLATES.keys())[0])
    opt_tpl = tk.OptionMenu(sms_top, tpl_var, *SMS_TEMPLATES.keys())
    opt_tpl.config(font=("Segoe UI", 8), bg=t["bg_input"], fg=t["fg_text"], relief=tk.FLAT, highlightthickness=0)
    opt_tpl.pack(side=tk.LEFT, padx=8)
    txt_sms = tk.Text(
        tab_sms, height=6, wrap=tk.WORD, font=("Segoe UI", 10),
        bg=t["bg_input"], fg=t["fg_text"], insertbackground=t["fg_text"],
        relief=tk.FLAT, highlightthickness=1, highlightbackground=t["border"], padx=10, pady=8
    )
    txt_sms.pack(fill=tk.X, pady=(0, 8))
    txt_sms.insert("1.0", SMS_TEMPLATES[tpl_var.get()])
    def load_template():
        txt_sms.delete("1.0", tk.END)
        txt_sms.insert("1.0", SMS_TEMPLATES[tpl_var.get()])
        run_sms_audit()
    tk.Button(
        sms_top, text="Insert Template" if is_en else "Wstaw szablon",
        font=("Segoe UI", 8, "bold"), bg=t["bg_panel"], fg=t["fg_text"],
        relief=tk.FLAT, cursor="hand2", padx=8, pady=3, command=load_template
    ).pack(side=tk.LEFT)
    lbl_audit_box = tk.Label(
        tab_sms, text="", font=("Segoe UI", 9), bg=t["bg_panel"], fg=t["fg_text"],
        justify=tk.LEFT, anchor="w", padx=10, pady=10, wraplength=810
    )
    lbl_audit_box.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
    def run_sms_audit(event=None):
        msg = txt_sms.get("1.0", tk.END).strip()
        char_len = len(msg)
        segments = max(1, (char_len + 159) // 160)
        warnings = []
        checks = []
        if "[" in msg or "]" in msg:
            warnings.append("⚠️ Unfilled placeholder brackets [ ... ] detected — fill in details before sending.")
        else:
            checks.append("✅ All placeholders filled.")
        low = msg.lower()
        found_sensitive = [kw for kw in SENSITIVE_KEYWORDS if kw in low]
        if found_sensitive:
            warnings.append(f"🚨 UK GDPR PRIVACY ALERT: Sensitive clinical terms detected ({', '.join(found_sensitive)}). Avoid sending diagnoses via unencrypted SMS.")
        else:
            checks.append("✅ UK GDPR Privacy Check: No sensitive diagnostic terms detected.")
        if any(w in low for w in ("cancel", "call", "nhs app", "0345", "reception")):
            checks.append("✅ Actionability: Clear patient contact / cancellation instructions included.")
        else:
            warnings.append("⚠️ Missing clear callback number or cancellation instructions.")
        if char_len > 320:
            warnings.append(f"⚠️ Length ({char_len} chars / {segments} SMS parts) — consider shortening under 320 chars for clarity.")
        else:
            checks.append(f"✅ Length OK: {char_len} characters ({segments} SMS segment{'s' if segments > 1 else ''}).")
        report = "NHS ACCESSIBLE INFORMATION & GDPR SMS AUDIT:\n\n" + "\n".join(warnings + checks)
        lbl_audit_box.configure(text=report)
    txt_sms.bind("<KeyRelease>", run_sms_audit)
    run_sms_audit()
    def copy_sms():
        msg = txt_sms.get("1.0", tk.END).strip()
        if not msg:
            return
        win.clipboard_clear()
        win.clipboard_append(msg)
        app.append_chat("assistant", f"Audited NHS Patient SMS (Copied to clipboard):\n\n{msg}")
        messagebox.showinfo("Copied", "SMS copied to clipboard.", parent=win)
    tk.Button(
        tab_sms, text="📋 Audit & Copy SMS" if is_en else "📋 Sprawdź i kopiuj SMS",
        font=("Segoe UI", 9, "bold"), bg=t["accent"], fg="#ffffff",
        relief=tk.FLAT, cursor="hand2", padx=12, pady=5, command=copy_sms
    ).pack(side=tk.LEFT)
