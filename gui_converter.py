"""
gui_converter.py
----------------
Supervisely JSON → YOLO dönüştürücüsünün Tkinter tabanlı grafiksel arayüzü.
Çekirdek dönüşüm mantığı için `converter.core` modülünü kullanır.
"""

import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

from converter.core import scan_dataset, convert_supervisely_to_yolo

# ─── Renk Paleti ─────────────────────────────────────────────
BG      = "#0f1117"
PANEL   = "#1a1d27"
CARD    = "#22263a"
ACCENT  = "#4f8ef7"
ACCENT2 = "#7c3aed"
GREEN   = "#22c55e"
RED     = "#ef4444"
YELLOW  = "#f59e0b"
FG      = "#e2e8f0"
FG2     = "#94a3b8"
BORDER  = "#2d3148"
FONT    = "SF Pro Display"


# ─── Özel Buton (macOS'ta tk.Button renkleri çalışmadığı için) ──────────────
class FlatButton(tk.Label):
    """macOS uyumlu, tamamen özelleştirilebilir buton."""

    def __init__(self, parent, text, command=None,
                 bg="#4f8ef7", fg="white",
                 hover_bg=None, hover_fg="white",
                 font=None, padx=12, pady=6, **kwargs):
        self._bg  = bg
        self._fg  = fg
        self._hbg = hover_bg or self._darken(bg)
        self._hfg = hover_fg
        self._cmd = command
        _font = font or (FONT, 9, "bold")
        super().__init__(parent, text=text, bg=bg, fg=fg,
                         font=_font, padx=padx, pady=pady,
                         cursor="hand2", **kwargs)
        self.bind("<Enter>",           self._on_enter)
        self.bind("<Leave>",           self._on_leave)
        self.bind("<ButtonPress-1>",   self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    @staticmethod
    def _darken(hex_color: str) -> str:
        hex_color = hex_color.lstrip("#")
        r, g, b = (int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        r, g, b = max(0, r - 30), max(0, g - 30), max(0, b - 30)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _on_enter(self, _=None):   self.config(bg=self._hbg, fg=self._hfg)
    def _on_leave(self, _=None):   self.config(bg=self._bg,  fg=self._fg)
    def _on_press(self, _=None):   self.config(bg=self._darken(self._hbg))
    def _on_release(self, _=None):
        self.config(bg=self._hbg)
        if self._cmd:
            self._cmd()

    def config(self, **kw):
        if "state" in kw:
            state = kw.pop("state")
            if state == "disabled":
                super().config(fg="#666", bg=self._darken(self._bg))
                self.unbind("<Enter>"); self.unbind("<Leave>")
                self.unbind("<ButtonPress-1>"); self.unbind("<ButtonRelease-1>")
            elif state == "normal":
                super().config(fg=self._fg, bg=self._bg)
                self.bind("<Enter>",           self._on_enter)
                self.bind("<Leave>",           self._on_leave)
                self.bind("<ButtonPress-1>",   self._on_press)
                self.bind("<ButtonRelease-1>", self._on_release)
        if kw:
            super().config(**kw)


# ─── Ana Uygulama ─────────────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("JSON → YOLOv11 Dönüştürücü")
        self.geometry("1000x700")
        self.minsize(880, 620)
        self.configure(bg=BG)

        self.src_var    = tk.StringVar()
        self.dst_var    = tk.StringVar()
        self.class_vars: dict[str, tk.BooleanVar] = {}
        self.class_map:  dict[str, list]          = {}
        self.unlabeled:  list[Path]               = []

        self._build_ui()

    # ─── UI İnşası ──────────────────────────────────────────
    def _build_ui(self):
        # Başlık
        hdr = tk.Frame(self, bg=PANEL, pady=14)
        hdr.pack(fill="x")
        tk.Label(hdr, text="⚡  JSON → YOLOv11 Dönüştürücü", font=(FONT, 16, "bold"),
                 bg=PANEL, fg=FG).pack(side="left", padx=24)
        tk.Label(hdr, text="Supervisely formatından YOLO formatına", font=(FONT, 10),
                 bg=PANEL, fg=FG2).pack(side="left")

        # Ana container
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=16)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        body.grid_rowconfigure(1, weight=1)

        # Sol panel
        left = tk.Frame(body, bg=BG)
        left.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 10))
        left.grid_rowconfigure(2, weight=1)
        left.grid_columnconfigure(0, weight=1)

        self._build_path_card(left)    # row 0
        self._build_filter_card(left)  # row 1
        self._build_log_card(left)     # row 2

        # Sağ panel
        right = tk.Frame(body, bg=BG)
        right.grid(row=0, column=1, rowspan=2, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        self._build_preview_card(right)
        self._build_action_card(right)

    def _card(self, parent, title, row, col=0, rowspan=1, colspan=1,
              padx=0, pady=(0, 12)):
        outer = tk.Frame(parent, bg=CARD, bd=0,
                         highlightthickness=1, highlightbackground=BORDER)
        outer.grid(row=row, column=col, rowspan=rowspan, columnspan=colspan,
                   sticky="nsew", padx=padx, pady=pady)
        outer.grid_columnconfigure(0, weight=1)
        tk.Label(outer, text=title, font=(FONT, 10, "bold"),
                 bg=CARD, fg=ACCENT, anchor="w", padx=14, pady=8
                 ).grid(row=0, column=0, sticky="w")
        tk.Frame(outer, bg=BORDER, height=1).grid(row=1, column=0, sticky="ew")
        content = tk.Frame(outer, bg=CARD, padx=14, pady=10)
        content.grid(row=2, column=0, sticky="nsew")
        outer.grid_rowconfigure(2, weight=1)
        content.grid_columnconfigure(0, weight=1)
        return content

    def _build_path_card(self, parent):
        c = self._card(parent, "📁  Klasör Seçimi", row=0, pady=(0, 8))
        self._path_row(c, "Kaynak (ann + img dizini):", self.src_var, self._pick_src, 0)
        self._path_row(c, "Hedef klasör:", self.dst_var, self._pick_dst, 2)

    def _path_row(self, parent, label, var, cmd, row):
        tk.Label(parent, text=label, font=(FONT, 9), bg=CARD, fg=FG2, anchor="w"
                 ).grid(row=row, column=0, columnspan=2, sticky="w", pady=(4, 2))
        tk.Entry(parent, textvariable=var, bg="#12152b", fg=FG,
                 insertbackground=FG, relief="flat", font=(FONT, 9), bd=6
                 ).grid(row=row + 1, column=0, sticky="ew", pady=(0, 6))
        parent.grid_columnconfigure(0, weight=1)
        FlatButton(parent, text="Seç", command=cmd,
                   bg=ACCENT, fg="white", hover_bg="#3a7be0",
                   font=(FONT, 9, "bold"), padx=12, pady=4
                   ).grid(row=row + 1, column=1, padx=(6, 0), pady=(0, 6))

    def _build_filter_card(self, parent):
        self.filter_card = self._card(parent, "🔍  Sınıf Filtresi", row=1, pady=(0, 8))
        self.filter_card.grid_rowconfigure(2, weight=1)

        # Tarama butonu
        scan_row = tk.Frame(self.filter_card, bg=CARD)
        scan_row.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        scan_row.grid_columnconfigure(0, weight=1)
        FlatButton(scan_row, text="🔎  Veri Setini Tara", command=self._scan,
                   bg=ACCENT2, fg="white", hover_bg="#6d28d9",
                   font=(FONT, 9, "bold"), padx=14, pady=6
                   ).grid(row=0, column=0, sticky="w")
        self.scan_info = tk.Label(scan_row, text="", font=(FONT, 9), bg=CARD, fg=FG2)
        self.scan_info.grid(row=0, column=1, padx=8)

        # Filtre kısa yol butonları
        fb = tk.Frame(self.filter_card, bg=CARD)
        fb.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        for txt, cmd in [("Tümünü Seç",        self._sel_all),
                         ("Hiçbirini Seçme",    self._sel_none),
                         ("Etiketsizleri Göster", self._show_unlabeled)]:
            FlatButton(fb, text=txt, command=cmd,
                       bg=CARD, fg=FG, hover_bg=ACCENT, hover_fg="white",
                       font=(FONT, 8, "bold"), padx=10, pady=4
                       ).pack(side="left", padx=(0, 6))

        # Sınıf listesi (kaydırılabilir checkboxlar)
        list_frame = tk.Frame(self.filter_card, bg=CARD)
        list_frame.grid(row=2, column=0, sticky="nsew")
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(0, weight=1)

        canvas = tk.Canvas(list_frame, bg=CARD, highlightthickness=0)
        scrollbar = tk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        self.cls_frame = tk.Frame(canvas, bg=CARD)
        self.cls_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=self.cls_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        tk.Label(self.cls_frame,
                 text="Kaynak klasörü seçip 'Veri Setini Tara' butonuna basın.",
                 font=(FONT, 9), bg=CARD, fg=FG2, wraplength=260, justify="left"
                 ).pack(anchor="w", pady=8)

    def _build_log_card(self, parent):
        c = self._card(parent, "📋  İşlem Logu", row=2, pady=(0, 0))
        c.grid_rowconfigure(0, weight=1)
        self.log_box = tk.Text(c, bg="#0b0e1a", fg=FG, font=("Courier", 9),
                               relief="flat", bd=0, state="disabled",
                               wrap="word", height=10)
        self.log_box.grid(row=0, column=0, sticky="nsew")
        sb = tk.Scrollbar(c, command=self.log_box.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.log_box.configure(yscrollcommand=sb.set)
        self.log_box.tag_config("ok",   foreground=GREEN)
        self.log_box.tag_config("err",  foreground=RED)
        self.log_box.tag_config("warn", foreground=YELLOW)
        self.log_box.tag_config("info", foreground=ACCENT)

    def _build_preview_card(self, parent):
        c = self._card(parent, "📊  Veri Seti Önizleme", row=0, pady=(0, 8))
        c.grid_rowconfigure(1, weight=1)
        c.grid_columnconfigure(0, weight=1)

        self.stat_total   = self._stat_row(c, "Toplam Görüntü", "—", 0)
        self.stat_labeled = self._stat_row(c, "Etiketli",        "—", 1, GREEN)
        self.stat_unlabel = self._stat_row(c, "Etiketsiz",       "—", 2, YELLOW)
        self.stat_classes = self._stat_row(c, "Sınıf Sayısı",    "—", 3, ACCENT)

        tk.Frame(c, bg=BORDER, height=1).grid(
            row=4, column=0, columnspan=2, sticky="ew", pady=8)

        tk.Label(c, text="Seçili Sınıfa Ait Dosyalar", font=(FONT, 9, "bold"),
                 bg=CARD, fg=FG2).grid(row=5, column=0, columnspan=2, sticky="w")

        lf = tk.Frame(c, bg=CARD)
        lf.grid(row=6, column=0, columnspan=2, sticky="nsew", pady=(4, 0))
        c.grid_rowconfigure(6, weight=1)
        lf.grid_rowconfigure(0, weight=1)
        lf.grid_columnconfigure(0, weight=1)

        self.file_list = tk.Listbox(lf, bg="#0b0e1a", fg=FG, font=("Courier", 9),
                                    relief="flat", bd=0,
                                    selectbackground=ACCENT2, activestyle="none")
        self.file_list.grid(row=0, column=0, sticky="nsew")
        sb2 = tk.Scrollbar(lf, command=self.file_list.yview)
        sb2.grid(row=0, column=1, sticky="ns")
        self.file_list.configure(yscrollcommand=sb2.set)

    def _stat_row(self, parent, label, val, row, color=FG):
        tk.Label(parent, text=label, font=(FONT, 9), bg=CARD, fg=FG2, anchor="w"
                 ).grid(row=row, column=0, sticky="w", pady=2)
        lbl = tk.Label(parent, text=val, font=(FONT, 10, "bold"), bg=CARD, fg=color)
        lbl.grid(row=row, column=1, sticky="e", pady=2)
        parent.grid_columnconfigure(1, weight=1)
        return lbl

    def _build_action_card(self, parent):
        c = self._card(parent, "⚙️  Dönüştürme", row=1, pady=(0, 0))
        self.btn_convert = FlatButton(c, text="▶  Dönüştürmeyi Başlat",
                                      command=self._start_convert,
                                      bg=GREEN, fg="white", hover_bg="#16a34a",
                                      font=(FONT, 11, "bold"), padx=0, pady=12)
        self.btn_convert.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.progress = ttk.Progressbar(c, mode="indeterminate")
        self.progress.grid(row=1, column=0, sticky="ew")
        c.grid_columnconfigure(0, weight=1)

    # ─── Aksiyonlar ─────────────────────────────────────────
    def _pick_src(self):
        folder = filedialog.askdirectory(title="Kaynak klasörü seçin")
        if folder:
            self.src_var.set(folder)
            if not self.dst_var.get():
                self.dst_var.set(folder)

    def _pick_dst(self):
        folder = filedialog.askdirectory(title="Hedef klasörü seçin")
        if folder:
            self.dst_var.set(folder)

    def _scan(self):
        src = self.src_var.get()
        if not src:
            messagebox.showwarning("Uyarı", "Önce kaynak klasörü seçin.")
            return
        ann_dir = Path(src) / "ann"
        img_dir = Path(src) / "img"
        if not ann_dir.exists() or not img_dir.exists():
            messagebox.showerror("Hata", "'ann' veya 'img' alt dizini bulunamadı.")
            return

        self._log("Veri seti taranıyor...\n", "info")
        self.scan_info.config(text="Taranıyor...")

        def _run():
            cm, ul = scan_dataset(ann_dir)
            self.class_map = cm
            self.unlabeled = ul
            self.after(0, self._populate_filter)

        threading.Thread(target=_run, daemon=True).start()

    def _populate_filter(self):
        for w in self.cls_frame.winfo_children():
            w.destroy()
        self.class_vars.clear()

        cm = self.class_map
        total_img = len(list((Path(self.src_var.get()) / "ann").glob("*.json")))
        labeled   = total_img - len(self.unlabeled)

        self.stat_total.config(text=str(total_img))
        self.stat_labeled.config(text=str(labeled))
        self.stat_unlabel.config(text=str(len(self.unlabeled)))
        self.stat_classes.config(text=str(len(cm)))
        self.scan_info.config(text=f"{len(cm)} sınıf bulundu")

        for cls, files in sorted(cm.items(), key=lambda x: -len(x[1])):
            var = tk.BooleanVar(value=True)
            self.class_vars[cls] = var
            row = tk.Frame(self.cls_frame, bg=CARD)
            row.pack(fill="x", pady=1)
            tk.Checkbutton(row, text="", variable=var, bg=CARD,
                           fg=FG, selectcolor=ACCENT2, relief="flat",
                           activebackground=CARD, cursor="hand2",
                           command=lambda c=cls: self._on_cls_toggle(c)
                           ).pack(side="left")
            name_lbl = tk.Label(row, text=cls, font=(FONT, 9, "bold"),
                                bg=CARD, fg=FG, cursor="hand2")
            name_lbl.pack(side="left")
            name_lbl.bind("<Button-1>", lambda e, c=cls: self._show_class_files(c))
            tk.Label(row, text=f"  {len(files)} görüntü",
                     font=(FONT, 8), bg=CARD, fg=FG2).pack(side="left")

        self._log(
            f"Tarama tamamlandı. {len(cm)} sınıf, {len(self.unlabeled)} etiketsiz görüntü.\n",
            "ok"
        )

    def _on_cls_toggle(self, cls):
        pass  # ileride toplu seçim mantığı eklenebilir

    def _show_class_files(self, cls):
        self.file_list.delete(0, "end")
        for f in sorted(self.class_map.get(cls, [])):
            self.file_list.insert("end", f.stem)

    def _show_unlabeled(self):
        self.file_list.delete(0, "end")
        if not self.unlabeled:
            self.file_list.insert("end", "(Etiketsiz görüntü yok)")
            return
        for f in sorted(self.unlabeled):
            self.file_list.insert("end", f.stem)

    def _sel_all(self):
        for v in self.class_vars.values():
            v.set(True)

    def _sel_none(self):
        for v in self.class_vars.values():
            v.set(False)

    def _start_convert(self):
        src = self.src_var.get()
        dst = self.dst_var.get()
        if not src or not dst:
            messagebox.showwarning("Eksik Bilgi", "Kaynak ve hedef klasörleri seçin.")
            return

        included = [c for c, v in self.class_vars.items() if v.get()] or None
        if included is not None and len(included) == 0:
            messagebox.showwarning("Sınıf Yok", "En az bir sınıf seçin.")
            return

        self.btn_convert.config(state="disabled")
        self.progress.start(12)
        self.log_box.config(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.config(state="disabled")

        def _run():
            ok = convert_supervisely_to_yolo(src, dst, self._log, included)
            self.after(0, self.progress.stop)
            self.after(0, lambda: self.btn_convert.config(state="normal"))
            if ok:
                self.after(0, lambda: messagebox.showinfo(
                    "Tamamlandı", "Dönüştürme başarıyla tamamlandı!"))

        threading.Thread(target=_run, daemon=True).start()

    def _log(self, msg: str, tag: str = ""):
        self.log_box.config(state="normal")
        if not tag:
            if "HATA" in msg:
                tag = "err"
            elif "Başarı" in msg or "tamamlandı" in msg.lower():
                tag = "ok"
            elif "UYARI" in msg:
                tag = "warn"
        self.log_box.insert("end", msg, tag if tag else ())
        self.log_box.see("end")
        self.log_box.config(state="disabled")


if __name__ == "__main__":
    app = App()
    app.mainloop()
