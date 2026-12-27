import tkinter as tk

def create_regulatory_banner(parent, mode="research", lang="pl", theme=None):
    if theme is None:
        theme = {"banner_bg": "#3a250b", "banner_fg": "#fcd34d", "banner_border": "#b45309"}

    if mode == "admin":
        text = (
            "⚠️ RESEARCH PROTOTYPE – NOT FOR CLINICAL DIAGNOSIS | "
            "PROTOTYP BADAWCZY – NIE DO DIAGNOZOWANIA KLINICZNEGO (ONLY ADMINISTRATIVE / NHS OPS SUPPORT)"
        )
        bg = "#FFF3CD"
        fg = "#664D03"
        border = "#F59E0B"
    else:
        if lang == "en":
            text = (
                "RESEARCH PROTOTYPE — Experimental scientific assistant for exploratory analysis only. "
                "Verify all outputs and hypotheses independently; not intended for clinical diagnosis."
            )
        else:
            text = (
                "PROTOTYP BADAWCZY — Eksperymentalny asystent naukowy do celów badawczych. "
                "Weryfikuj wyniki i hipotezy niezależnie; nie służy do diagnozy klinicznej."
            )
        bg = theme.get("banner_bg", "#3a250b")
        fg = theme.get("banner_fg", "#fcd34d")
        border = theme.get("banner_border", "#b45309")

    outer = tk.Frame(parent, bg=border, bd=0)
    outer.pack(side="bottom", fill="x")

    inner = tk.Frame(outer, bg=bg, bd=0)
    inner.pack(fill="x", padx=1, pady=(1, 0))

    label = tk.Label(
        inner,
        text=text,
        bg=bg,
        fg=fg,
        font=("Segoe UI", 9, "bold"),
        pady=5
    )
    label.pack()

    return outer, label
