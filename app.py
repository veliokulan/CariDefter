from __future__ import annotations

import csv
import sys
import tkinter as tk
from datetime import date, datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from store import Store, money_to_cents


ROOT = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
DB_PATH = ROOT / "CariDefter.sqlite3"
BACKUP_DIR = ROOT / "Yedekler"
INK = "#172B3A"
SLATE = "#607482"
TEAL = "#0C9F91"
BG = "#F3F6F8"
WHITE = "#FFFFFF"
LINE = "#E1E8EC"
RED = "#C84646"
GREEN = "#15836F"


def money(cents: int | float | None) -> str:
    number = (int(cents or 0) / 100)
    raw = f"{number:,.2f}"
    return raw.replace(",", "X").replace(".", ",").replace("X", ".") + " ₺"


def parse_money(text: str) -> int:
    value = text.strip().replace("₺", "").replace(" ", "")
    if not value:
        return 0
    if "," in value:
        value = value.replace(".", "").replace(",", ".")
    elif value.count(".") > 1 or (value.count(".") == 1 and len(value.rsplit(".", 1)[1]) == 3):
        value = value.replace(".", "")
    return money_to_cents(value)


class CariDefterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.store = Store(DB_PATH)
        self.company = self.store.company()
        self.title(f"CariDefter  •  {self.company['name']}")
        self.geometry("1280x800")
        self.minsize(1024, 680)
        self.configure(bg=BG)
        self.current_page = "Genel Bakış"
        self.selected_customer_id: int | None = None
        self._setup_style()
        self._menu()
        self._layout()
        self.show_page("Genel Bakış")

    def _setup_style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=INK,
                        rowheight=34, font=("Segoe UI", 10), borderwidth=0)
        style.configure("Treeview.Heading", background="#EAF0F3", foreground=SLATE,
                        font=("Segoe UI Semibold", 9), relief="flat", padding=(8, 9))
        style.map("Treeview", background=[("selected", "#D9F1ED")],
                  foreground=[("selected", INK)])
        style.configure("TCombobox", padding=6)
        style.configure("TEntry", padding=7)

    def _menu(self) -> None:
        bar = tk.Menu(self)
        firm = tk.Menu(bar, tearoff=False)
        firm.add_command(label="Firma Bilgileri", command=self.company_dialog)
        firm.add_command(label="Yıl Sonu Devir Listesi", command=self.carryforward_preview)
        bar.add_cascade(label="Firma", menu=firm)
        actions = tk.Menu(bar, tearoff=False)
        actions.add_command(label="Hareketler", command=lambda: self.show_page("Hareketler"))
        actions.add_command(label="Yeni Hareket", command=self.movement_dialog)
        bar.add_cascade(label="İşlemler", menu=actions)
        backups = tk.Menu(bar, tearoff=False)
        backups.add_command(label="Yedek Al", command=self.backup_db)
        backups.add_command(label="Geri Yükle", command=self.restore_db)
        bar.add_cascade(label="Yedek", menu=backups)
        tools = tk.Menu(bar, tearoff=False)
        tools.add_command(label="Açıklama Listesi", command=self.description_dialog)
        tools.add_command(label="Genel Ayarlar", command=self.settings_dialog)
        bar.add_cascade(label="Araçlar", menu=tools)
        help_menu = tk.Menu(bar, tearoff=False)
        help_menu.add_command(label="Program Hakkında", command=self.about)
        bar.add_cascade(label="Yardım", menu=help_menu)
        self.config(menu=bar)

    def _layout(self) -> None:
        self.shell = tk.Frame(self, bg=BG)
        self.shell.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(self.shell, bg=INK, width=226)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        brand = tk.Frame(self.sidebar, bg=INK)
        brand.pack(fill="x", padx=22, pady=(24, 26))
        tk.Label(brand, text="◆", fg="#57D7C5", bg=INK,
                 font=("Segoe UI", 22, "bold")).pack(side="left", padx=(0, 9))
        tk.Label(brand, text="CariDefter", fg=WHITE, bg=INK,
                 font=("Segoe UI Semibold", 17)).pack(side="left")
        tk.Label(self.sidebar, text="FİNANSAL TAKİP", fg="#91A6B3", bg=INK,
                 font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", padx=23, pady=(0, 9))
        self.nav_buttons: dict[str, tk.Button] = {}
        for label, glyph in (("Genel Bakış", "⌂"), ("Firmalar", "▤"),
                             ("Hareketler", "↕"), ("Raporlar", "▥")):
            b = tk.Button(self.sidebar, text=f"  {glyph}     {label}", anchor="w",
                          command=lambda name=label: self.show_page(name),
                          bg=INK, fg="#D9E2E7", activebackground="#254454",
                          activeforeground=WHITE, relief="flat", bd=0,
                          font=("Segoe UI", 10), padx=15, pady=12, cursor="hand2")
            b.pack(fill="x", padx=11, pady=2)
            self.nav_buttons[label] = b
        tk.Frame(self.sidebar, bg="#314653", height=1).pack(fill="x", padx=20, pady=(18, 14))
        tk.Button(self.sidebar, text="  ⚙     Firma ve Ayarlar", anchor="w",
                  command=self.company_dialog, bg=INK, fg="#D9E2E7",
                  activebackground="#254454", activeforeground=WHITE,
                  relief="flat", bd=0, font=("Segoe UI", 10), padx=15, pady=12,
                  cursor="hand2").pack(fill="x", padx=11)
        self.sidebar_footer = tk.Label(self.sidebar, text="", bg=INK, fg="#91A6B3",
                                       justify="left", anchor="w", font=("Segoe UI", 9),
                                       wraplength=175)
        self.sidebar_footer.pack(side="bottom", fill="x", padx=22, pady=22)
        self.main = tk.Frame(self.shell, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)

    def _clear_main(self) -> None:
        for widget in self.main.winfo_children():
            widget.destroy()

    def show_page(self, page: str, customer_id: int | None = None) -> None:
        self.current_page = page
        if customer_id is not None:
            self.selected_customer_id = customer_id
        self._clear_main()
        for label, button in self.nav_buttons.items():
            button.configure(bg="#254454" if label == page else INK,
                             fg=WHITE if label == page else "#D9E2E7")
        self.company = self.store.company()
        self.sidebar_footer.configure(text=f"{self.company['name']}\nDönem {self.company['period']}")
        if page == "Genel Bakış":
            self._dashboard()
        elif page == "Firmalar":
            self._customers_page()
        elif page == "Hareketler":
            self._movements_page()
        elif page == "Raporlar":
            self._reports_page()
        else:
            self._dashboard()

    def _page_header(self, title: str, subtitle: str = "", actions: list | None = None) -> None:
        header = tk.Frame(self.main, bg=WHITE, height=82, highlightbackground=LINE, highlightthickness=1)
        header.pack(fill="x")
        left = tk.Frame(header, bg=WHITE)
        left.pack(side="left", padx=28, pady=16)
        tk.Label(left, text=title, bg=WHITE, fg=INK, font=("Segoe UI Semibold", 19)).pack(anchor="w")
        if subtitle:
            tk.Label(left, text=subtitle, bg=WHITE, fg=SLATE, font=("Segoe UI", 9)).pack(anchor="w", pady=(1, 0))
        for label, command, color in reversed(actions or []):
            tk.Button(header, text=label, command=command, bg=color, fg=WHITE,
                      activebackground=color, activeforeground=WHITE, relief="flat",
                      font=("Segoe UI Semibold", 9), padx=14, pady=9,
                      cursor="hand2").pack(side="right", padx=(0, 24), pady=22)

    def _content(self) -> tk.Frame:
        frame = tk.Frame(self.main, bg=BG)
        frame.pack(fill="both", expand=True, padx=26, pady=22)
        return frame

    def _card(self, parent: tk.Widget, title: str, value: str, detail: str, color: str = TEAL) -> tk.Frame:
        card = tk.Frame(parent, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        tk.Frame(card, bg=color, width=4).pack(side="left", fill="y")
        body = tk.Frame(card, bg=WHITE)
        body.pack(side="left", fill="both", expand=True, padx=16, pady=14)
        tk.Label(body, text=title.upper(), bg=WHITE, fg=SLATE,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(body, text=value, bg=WHITE, fg=INK,
                 font=("Segoe UI Semibold", 17)).pack(anchor="w", pady=(7, 2))
        tk.Label(body, text=detail, bg=WHITE, fg=SLATE,
                 font=("Segoe UI", 9)).pack(anchor="w")
        return card

    def _tree(self, parent: tk.Widget, columns: list[tuple[str, str, int, str]]) -> ttk.Treeview:
        tree = ttk.Treeview(parent, columns=[c[0] for c in columns], show="headings", selectmode="browse")
        for key, title, width, anchor in columns:
            tree.heading(key, text=title)
            tree.column(key, width=width, minwidth=60, anchor=anchor, stretch=True)
        ybar = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        xbar = ttk.Scrollbar(parent, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(0, weight=1)
        tree.tag_configure("positive", foreground=GREEN)
        tree.tag_configure("negative", foreground=RED)
        return tree

    def _dashboard(self) -> None:
        self._page_header("Genel Bakış", "Firmaların ve son işlemlerin özeti.",
                          [("+ Yeni Hareket", self.movement_dialog, TEAL),
                           ("+ Yeni Firma Kaydı", lambda: self.customer_dialog(), INK)])
        content = self._content()
        stats = self.store.dashboard()
        cards = tk.Frame(content, bg=BG)
        cards.pack(fill="x")
        card_data = [
            ("Aktif Firma", str(stats["customers"]), "Hesap kartı", TEAL),
            ("İş / Borç Ödeme", money(stats["debit_cents"]), f"{stats['movement_count']} hareket", "#567CDB"),
            ("Tahsilat / Borç Alma", money(stats["credit_cents"]), "Alınan ödemeler", "#D69B36"),
            ("Kalan Alacak", money(stats["balance_cents"]), self.company["currency"], GREEN if stats["balance_cents"] >= 0 else RED),
        ]
        for idx, data in enumerate(card_data):
            card = self._card(cards, *data)
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 10, 0))
            cards.grid_columnconfigure(idx, weight=1, uniform="cards")
        row = tk.Frame(content, bg=BG)
        row.pack(fill="both", expand=True, pady=(20, 0))
        left = tk.Frame(row, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        top = tk.Frame(left, bg=WHITE)
        top.pack(fill="x", padx=18, pady=(15, 10))
        tk.Label(top, text="Bakiyeye Göre Firmalar", bg=WHITE, fg=INK,
                 font=("Segoe UI Semibold", 11)).pack(side="left")
        tk.Button(top, text="Tümünü Gör", command=lambda: self.show_page("Firmalar"),
                  bg=WHITE, fg=TEAL, relief="flat", cursor="hand2").pack(side="right")
        table_frame = tk.Frame(left, bg=WHITE)
        table_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        tree = self._tree(table_frame, [("code","Kod",90,"w"),("name","Firma Ünvanı",220,"w"),
                                        ("balance","Bakiye",130,"e")])
        rows = sorted(self.store.customers(status="Tümü"), key=lambda c: abs(c["balance_cents"]), reverse=True)[:10]
        for c in rows:
            tag = "positive" if c["balance_cents"] > 0 else ("negative" if c["balance_cents"] < 0 else "")
            tree.insert("", "end", iid=str(c["id"]), values=(c["code"], c["name"], money(c["balance_cents"])), tags=(tag,))
        tree.bind("<Double-1>", lambda _e: self._open_selected_customer(tree))
        right = tk.Frame(row, bg=WHITE, width=390, highlightbackground=LINE, highlightthickness=1)
        right.pack(side="left", fill="both", padx=(10, 0))
        right.pack_propagate(False)
        tk.Label(right, text="Son Hareketler", bg=WHITE, fg=INK,
                 font=("Segoe UI Semibold", 11)).pack(anchor="w", padx=18, pady=(17, 12))
        for move in stats["recent"]:
            box = tk.Frame(right, bg=WHITE)
            box.pack(fill="x", padx=18, pady=7)
            main = tk.Frame(box, bg=WHITE)
            main.pack(side="left", fill="x", expand=True)
            tk.Label(main, text=move["customer_name"], bg=WHITE, fg=INK,
                     font=("Segoe UI Semibold", 9), anchor="w").pack(fill="x")
            tk.Label(main, text=f"{self._date_display(move['movement_date'])}  ·  {move['kind']}",
                     bg=WHITE, fg=SLATE, font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(2, 0))
            amount = move["debit_cents"] or move["credit_cents"]
            tk.Label(box, text=money(amount), bg=WHITE, fg=INK,
                     font=("Segoe UI Semibold", 9)).pack(side="right", padx=(8, 0))
            tk.Frame(right, bg=LINE, height=1).pack(fill="x", padx=18, pady=(5, 0))

    def _customers_page(self) -> None:
        self._page_header("Firmalar", "Firma kayıtları ve güncel bakiyeler.",
                          [("+ Yeni Firma Kaydı", lambda: self.customer_dialog(), TEAL)])
        content = self._content()
        toolbar = tk.Frame(content, bg=BG)
        toolbar.pack(fill="x", pady=(0, 12))
        search = ttk.Entry(toolbar, width=34)
        search.pack(side="left", ipady=4)
        tk.Label(toolbar, text="Kod, ünvan, yetkili veya telefon ara", bg=BG, fg=SLATE,
                 font=("Segoe UI", 9)).pack(side="left", padx=10)
        status = ttk.Combobox(toolbar, values=("Aktif", "Kapalı", "Kara Liste", "Tümü"),
                              state="readonly", width=15)
        status.set("Aktif")
        status.pack(side="right")
        tk.Label(toolbar, text="Hesap durumu", bg=BG, fg=SLATE, font=("Segoe UI", 9)).pack(side="right", padx=9)
        panel = tk.Frame(content, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        panel.pack(fill="both", expand=True)
        table_frame = tk.Frame(panel, bg=WHITE)
        table_frame.pack(fill="both", expand=True, padx=10, pady=10)
        tree = self._tree(table_frame, [("code","Cari Kod",95,"w"),("name","Firma Ünvanı",260,"w"),
                                        ("phone","Telefon",120,"w"),("last","Son İşlem",110,"center"),
                                        ("debit","İş / Borç Ödeme",145,"e"),("credit","Tahsilat / Borç Alma",160,"e"),
                                        ("balance","Bakiye",130,"e")])
        bottom = tk.Frame(panel, bg=WHITE)
        bottom.pack(fill="x", padx=16, pady=(0, 12))
        count_label = tk.Label(bottom, text="", bg=WHITE, fg=SLATE, font=("Segoe UI", 9))
        count_label.pack(side="left")
        for label, cmd, color in (("Hesap Hareketleri", lambda: self._open_selected_customer(tree), INK),
                                  ("Düzenle", lambda: self._edit_selected_customer(tree), "#506B7A"),
                                  ("Sil", lambda: self._delete_selected_customer(tree), RED)):
            tk.Button(bottom, text=label, command=cmd, bg=color, fg=WHITE, relief="flat",
                      font=("Segoe UI", 9), padx=12, pady=8, cursor="hand2").pack(side="right", padx=(8,0))

        def refresh(*_args: object) -> None:
            tree.delete(*tree.get_children())
            values = self.store.customers(search.get(), status.get())
            for c in values:
                last = self._date_display(c["last_activity"]) if c["last_activity"] else "—"
                tag = "positive" if c["balance_cents"] > 0 else ("negative" if c["balance_cents"] < 0 else "")
                tree.insert("", "end", iid=str(c["id"]), values=(
                    c["code"], c["name"], c["phone"] or c["mobile"] or "—", last,
                    money(c["debit_total"]), money(c["credit_total"]), money(c["balance_cents"])
                ), tags=(tag,))
            count_label.configure(text=f"{len(values)} firma listeleniyor")
        search.bind("<KeyRelease>", refresh)
        status.bind("<<ComboboxSelected>>", refresh)
        tree.bind("<Double-1>", lambda _e: self._open_selected_customer(tree))
        refresh()

    def _movements_page(self) -> None:
        self._page_header("Hareketler", "İş, tahsilat ve borç hareketleri.",
                          [("+ Yeni Hareket", self.movement_dialog, TEAL)])
        content = self._content()
        toolbar = tk.Frame(content, bg=BG)
        toolbar.pack(fill="x", pady=(0, 12))
        search = ttk.Entry(toolbar, width=28)
        search.pack(side="left", ipady=4)
        tk.Label(toolbar, text="Açıklama veya firma ara", bg=BG, fg=SLATE,
                 font=("Segoe UI", 9)).pack(side="left", padx=9)
        kind = ttk.Combobox(toolbar, values=("Tümü", "İş Ekle", "Tahsilat", "Borç Alma", "Borç Ödeme"),
                            state="readonly", width=18)
        kind.set("Tümü")
        kind.pack(side="right")
        tk.Label(toolbar, text="İşlem türü", bg=BG, fg=SLATE,
                 font=("Segoe UI", 9)).pack(side="right", padx=9)
        from_entry, to_entry = ttk.Entry(toolbar, width=12), ttk.Entry(toolbar, width=12)
        to_entry.pack(side="right", ipady=4, padx=(4, 0))
        tk.Label(toolbar, text="—", bg=BG, fg=SLATE).pack(side="right", padx=3)
        from_entry.pack(side="right", ipady=4)
        tk.Label(toolbar, text="Tarih aralığı", bg=BG, fg=SLATE,
                 font=("Segoe UI", 9)).pack(side="right", padx=9)
        panel = tk.Frame(content, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        panel.pack(fill="both", expand=True)
        table_frame = tk.Frame(panel, bg=WHITE)
        table_frame.pack(fill="both", expand=True, padx=10, pady=10)
        tree = self._tree(table_frame, [("date","Tarih",100,"center"),("time","Saat",75,"center"),
                                        ("code","Cari Kod",90,"w"),("name","Firma Ünvanı",190,"w"),
                                        ("kind","İşlem",140,"w"),("description","Açıklama",300,"w"),
                                        ("debit","İş / Borç Ödeme",145,"e"),("credit","Tahsilat / Borç Alma",160,"e")])
        totals_bar = tk.Frame(panel, bg="#F8FAFB")
        totals_bar.pack(fill="x", padx=10, pady=(0, 10))
        total_label = tk.Label(totals_bar, bg="#F8FAFB", fg=INK,
                               font=("Segoe UI Semibold", 10), anchor="e")
        total_label.pack(fill="x", padx=12, pady=12)
        bottom = tk.Frame(panel, bg=WHITE)
        bottom.pack(fill="x", padx=16, pady=(0, 12))
        tk.Button(bottom, text="Ekstreyi CSV Aktar", command=lambda: self._export_tree_movements(tree),
                  bg=INK, fg=WHITE, relief="flat", padx=12, pady=8, cursor="hand2").pack(side="left")
        tk.Button(bottom, text="Düzenle", command=lambda: self._edit_selected_movement(tree),
                  bg="#506B7A", fg=WHITE, relief="flat", padx=12, pady=8, cursor="hand2").pack(side="right", padx=8)
        tk.Button(bottom, text="Sil", command=lambda: self._delete_selected_movement(tree),
                  bg=RED, fg=WHITE, relief="flat", padx=12, pady=8, cursor="hand2").pack(side="right")

        def refresh(*_args: object) -> None:
            tree.delete(*tree.get_children())
            date_from, date_to = self._date_iso(from_entry.get()), self._date_iso(to_entry.get())
            if from_entry.get().strip() and not date_from:
                return
            if to_entry.get().strip() and not date_to:
                return
            rows = self.store.movements(date_from=date_from, date_to=date_to, kind=kind.get(), search=search.get())
            for m in rows:
                tag = "positive" if m["debit_cents"] else "negative"
                tree.insert("", "end", iid=str(m["id"]), values=(
                    self._date_display(m["movement_date"]), m["movement_time"], m["code"],
                    m["customer_name"], m["kind"], m["description"],
                    money(m["debit_cents"]) if m["debit_cents"] else "",
                    money(m["credit_cents"]) if m["credit_cents"] else ""
                ), tags=(tag,))
            debit = sum(m["debit_cents"] for m in rows)
            credit = sum(m["credit_cents"] for m in rows)
            total_label.configure(text=f"{len(rows)} hareket     •     İş / Borç Ödeme  {money(debit)}"
                                       f"     •     Tahsilat / Borç Alma  {money(credit)}"
                                       f"     •     Kalan alacak  {money(debit-credit)}")
        search.bind("<KeyRelease>", refresh)
        kind.bind("<<ComboboxSelected>>", refresh)
        from_entry.bind("<Return>", refresh)
        to_entry.bind("<Return>", refresh)
        tree.bind("<Double-1>", lambda _e: self._edit_selected_movement(tree))
        refresh()

    def _reports_page(self) -> None:
        self._page_header("Raporlar", "Dönemsel toplamlar ve firma bazında kalan alacak görünümü.",
                          [("CSV Dışa Aktar", self.export_report, INK)])
        content = self._content()
        bar = tk.Frame(content, bg=BG)
        bar.pack(fill="x", pady=(0, 12))
        year = ttk.Combobox(bar, values=[str(y) for y in range(2020, date.today().year + 2)],
                            state="readonly", width=10)
        year.set(str(date.today().year))
        year.pack(side="left")
        tk.Label(bar, text="Rapor yılı", bg=BG, fg=SLATE).pack(side="left", padx=9)
        panel = tk.Frame(content, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        panel.pack(fill="both", expand=True)
        tk.Label(panel, text="Aylık Hareket Özeti", bg=WHITE, fg=INK,
                 font=("Segoe UI Semibold", 12)).pack(anchor="w", padx=18, pady=(16, 10))
        frame = tk.Frame(panel, bg=WHITE)
        frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        tree = self._tree(frame, [("month","Ay",160,"w"),("count","Hareket Sayısı",150,"e"),
                                  ("debit","İş / Borç Ödeme",180,"e"),("credit","Tahsilat / Borç Alma",180,"e"),
                                  ("net","Net Fark",180,"e")])
        footer = tk.Label(panel, text="", bg="#F8FAFB", fg=INK,
                          font=("Segoe UI Semibold", 10), anchor="e", padx=14, pady=12)
        footer.pack(fill="x", padx=12, pady=(0, 12))

        def refresh(*_args: object) -> None:
            tree.delete(*tree.get_children())
            rows = self.store.monthly_summary(int(year.get()))
            total_debit = total_credit = 0
            for r in rows:
                total_debit += r["debit_cents"]
                total_credit += r["credit_cents"]
                tree.insert("", "end", values=(self._month_display(r["month"]), r["count"],
                    money(r["debit_cents"]), money(r["credit_cents"]),
                    money(r["debit_cents"]-r["credit_cents"])))
            footer.configure(text=f"Yıl toplamı    İş / Borç Ödeme {money(total_debit)}    •    "
                                  f"Tahsilat / Borç Alma {money(total_credit)}    •    Kalan alacak {money(total_debit-total_credit)}")
        year.bind("<<ComboboxSelected>>", refresh)
        self.report_year = year
        refresh()

    def customer_dialog(self, customer_id: int | None = None) -> None:
        existing = self.store.customer(customer_id) if customer_id else None
        win = tk.Toplevel(self)
        win.title("Firma Kaydını Düzenle" if existing else "Yeni Firma Kaydı")
        win.geometry("760x700")
        win.minsize(680, 600)
        win.transient(self)
        win.grab_set()
        win.configure(bg=BG)
        top = tk.Frame(win, bg=INK)
        top.pack(fill="x")
        tk.Label(top, text="Firma Kaydını Düzenle" if existing else "Yeni Firma Kaydı",
                 bg=INK, fg=WHITE, font=("Segoe UI Semibold", 15)).pack(anchor="w", padx=22, pady=16)
        actions = tk.Frame(win, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        actions.pack(side="bottom", fill="x", padx=18, pady=(0,16))
        body = tk.Frame(win, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        body.pack(side="top", fill="both", expand=True, padx=18, pady=18)
        fields = [
            ("Kod","code"),("Unvan","name"),("Yetkili","contact"),("GSM","mobile"),
            ("Telefon","phone"),("Telefon 2 / Faks","fax"),("Adres","address"),
            ("İl","province"),("İlçe","district"),("Vergi Dairesi","tax_office"),
            ("Vergi No","tax_number"),("E-posta","email"),("Web","website"),
            ("Alacak Limiti","credit_limit"),("Kayıt Tarihi","created_date"),("Hesap Durumu","status")
        ]
        entries: dict[str, tk.Widget] = {}
        for idx, (label, key) in enumerate(fields):
            col, row = (0 if idx % 2 == 0 else 1), idx // 2
            cell = tk.Frame(body, bg=WHITE)
            cell.grid(row=row, column=col, sticky="ew", padx=(18, 10) if col == 0 else (10, 18), pady=(14 if row == 0 else 5, 4))
            tk.Label(cell, text=label, bg=WHITE, fg=SLATE, font=("Segoe UI", 9)).pack(anchor="w", pady=(0,4))
            if key == "status":
                w = ttk.Combobox(cell, values=("Aktif","Kapalı","Kara Liste"), state="readonly")
                w.set(existing.get(key,"Aktif") if existing else "Aktif")
            else:
                w = ttk.Entry(cell)
                value = existing.get(key, "") if existing else ""
                if key == "code" and not existing:
                    value = self.store.next_code()
                if key == "created_date" and not value:
                    value = date.today().isoformat()
                if key == "credit_limit":
                    value = self._money_input(existing.get("credit_limit_cents", 0)) if existing else ""
                if value:
                    w.insert(0, str(value))
                if key == "code" and existing:
                    w.configure(state="readonly")
            w.pack(fill="x", ipady=4)
            entries[key] = w
            body.grid_columnconfigure(col, weight=1)
        note = tk.Frame(body, bg=WHITE)
        note.grid(row=8, column=0, columnspan=2, sticky="nsew", padx=18, pady=(8,12))
        body.grid_rowconfigure(8, weight=1)
        tk.Label(note, text="Özel Not", bg=WHITE, fg=SLATE,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(0,4))
        notes = tk.Text(note, height=4, wrap="word", font=("Segoe UI", 10),
                        relief="solid", bd=1, highlightthickness=0)
        notes.pack(fill="both", expand=True)
        if existing and existing.get("notes"):
            notes.insert("1.0", existing["notes"])
        def save() -> None:
            name = entries["name"].get().strip()
            if not name:
                messagebox.showwarning("Eksik bilgi", "Firma ünvanı boş bırakılamaz.", parent=win)
                return
            try:
                values = {key: widget.get().strip() for key, widget in entries.items()}
                values["notes"] = notes.get("1.0", "end").strip()
                values["credit_limit_cents"] = parse_money(values.pop("credit_limit"))
                values["created_date"] = self._date_iso(values["created_date"]) or date.today().isoformat()
                self.store.save_customer(values, customer_id)
                win.destroy()
                self.show_page("Firmalar")
            except Exception as exc:
                messagebox.showerror("Kaydedilemedi", str(exc), parent=win)

        tk.Button(actions, text="Vazgeç", command=win.destroy, bg="#DDE5E9", fg=INK,
                  relief="flat", padx=16, pady=9).pack(side="right", padx=(8,0))
        tk.Button(actions, text="Firma Kaydını Kaydet", command=save, bg=TEAL, fg=WHITE,
                  relief="flat", padx=22, pady=10, font=("Segoe UI Semibold", 10)).pack(side="right")
        win.bind("<Control-Return>", lambda _event: save())
        win.update_idletasks()
        x = max(0, (win.winfo_screenwidth() - 760) // 2)
        y = max(0, (win.winfo_screenheight() - 700) // 2)
        win.geometry(f"760x700+{x}+{y}")

    def movement_dialog(self, movement_id: int | None = None, customer_id: int | None = None) -> None:
        existing = self.store.movement(movement_id) if movement_id else None
        customers = self.store.customers(status="Tümü")
        if not customers:
            messagebox.showinfo("Firma gerekli", "Hareket eklemeden önce bir firma kaydı oluşturun.", parent=self)
            self.customer_dialog()
            return
        win = tk.Toplevel(self)
        win.title("Hareketi Düzenle" if existing else "Yeni Hareket")
        win.geometry("600x690")
        win.minsize(560, 640)
        win.transient(self)
        win.grab_set()
        win.configure(bg=BG)
        top = tk.Frame(win, bg=INK)
        top.pack(fill="x")
        tk.Label(top, text="Hareketi Düzenle" if existing else "Yeni Hareket",
                 bg=INK, fg=WHITE, font=("Segoe UI Semibold", 15)).pack(anchor="w", padx=22, pady=12)
        body = tk.Frame(win, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        body.pack(fill="both", expand=True, padx=18, pady=(12, 10))
        labels = [f"{c['code']}  ·  {c['name']}" for c in customers]
        ids = {label: c["id"] for label, c in zip(labels, customers)}
        current_cid = existing["customer_id"] if existing else customer_id
        current_label = next((label for label, cid in ids.items() if cid == current_cid), labels[0])
        widgets: dict[str, tk.Widget] = {}
        for row, (caption, key) in enumerate((("Firma","customer"),("İşlem Türü","kind"),
                                               ("Tarih","movement_date"),("Saat","movement_time"))):
            cell = tk.Frame(body, bg=WHITE)
            cell.pack(fill="x", padx=18, pady=(9 if row == 0 else 3, 2))
            tk.Label(cell, text=caption, bg=WHITE, fg=SLATE, font=("Segoe UI",9)).pack(anchor="w", pady=(0,2))
            if key == "customer":
                widget = ttk.Combobox(cell, values=labels, state="readonly")
                widget.set(current_label)
            elif key == "kind":
                widget = ttk.Combobox(cell, values=("İş Ekle","Tahsilat","Borç Alma","Borç Ödeme"), state="readonly")
                widget.set(existing["kind"] if existing else "İş Ekle")
            else:
                widget = ttk.Entry(cell)
                if key == "movement_date":
                    value = existing["movement_date"] if existing else date.today().isoformat()
                elif key == "movement_time":
                    value = existing["movement_time"] if existing else datetime.now().strftime("%H:%M:%S")
                widget.insert(0, value)
            widget.pack(fill="x", ipady=2)
            widgets[key] = widget
        tk.Label(body, text="İş Ekle ve Borç Ödeme alacağını artırır; Tahsilat ve Borç Alma azaltır. Açıklama ekstrede görünür.",
                 bg=WHITE, fg=SLATE, font=("Segoe UI", 8)).pack(anchor="w", padx=18, pady=(2,4))
        desc_cell = tk.Frame(body, bg=WHITE)
        desc_cell.pack(fill="both", expand=True, padx=18, pady=(4,8))
        tk.Label(desc_cell, text="Açıklama", bg=WHITE, fg=SLATE, font=("Segoe UI",9)).pack(anchor="w", pady=(0,2))
        description = ttk.Combobox(desc_cell, values=self.store.descriptions())
        description.pack(fill="x", ipady=4)
        if existing:
            description.set(existing["description"])
        widgets["description"] = description
        amount_cell = tk.Frame(body, bg=WHITE)
        amount_cell.pack(fill="x", padx=18, pady=(0,10))
        tk.Label(amount_cell, text="Tutar", bg=WHITE, fg=SLATE, font=("Segoe UI",9)).pack(anchor="w", pady=(0,2))
        amount_entry = ttk.Entry(amount_cell)
        if existing:
            amount_entry.insert(0, self._money_input(existing["debit_cents"] or existing["credit_cents"]))
        amount_entry.pack(fill="x", ipady=2)
        widgets["amount"] = amount_entry
        actions = tk.Frame(win, bg=BG)
        actions.pack(fill="x", padx=18, pady=(0,12))

        def save() -> None:
            try:
                amount = parse_money(widgets["amount"].get())
                if amount <= 0:
                    raise ValueError("Tutar sıfırdan büyük olmalı.")
                iso = self._date_iso(widgets["movement_date"].get())
                if not iso:
                    raise ValueError("Tarihi gg.aa.yyyy veya yyyy-aa-gg biçiminde girin.")
                kind = widgets["kind"].get()
                target_customer_id = ids[widgets["customer"].get()]
                debit = amount if kind in ("İş Ekle", "Borç Ödeme") else 0
                credit = amount if not debit else 0
                values = {
                    "customer_id": target_customer_id,
                    "movement_date": iso,
                    "movement_time": widgets["movement_time"].get().strip() or datetime.now().strftime("%H:%M:%S"),
                    "kind": kind, "description": widgets["description"].get().strip(),
                    "debit_cents": debit, "credit_cents": credit,
                }
                self.store.save_movement(values, movement_id)
                win.destroy()
                self.show_page("Hareketler")
            except Exception as exc:
                messagebox.showerror("Kaydedilemedi", str(exc), parent=win)

        tk.Button(actions, text="Vazgeç", command=win.destroy, bg="#DDE5E9", fg=INK,
                  relief="flat", padx=16, pady=9).pack(side="right", padx=(8,0))
        tk.Button(actions, text="Kaydet", command=save, bg=TEAL, fg=WHITE,
                  relief="flat", padx=18, pady=8, font=("Segoe UI Semibold",9)).pack(side="right")
        win.update_idletasks()
        x = max(0, (win.winfo_screenwidth() - 600) // 2)
        y = max(0, (win.winfo_screenheight() - 690) // 2)
        win.geometry(f"600x690+{x}+{y}")

    def _open_selected_customer(self, tree: ttk.Treeview) -> None:
        selected = tree.selection()
        if selected:
            self.customer_detail(int(selected[0]))

    def _edit_selected_customer(self, tree: ttk.Treeview) -> None:
        selected = tree.selection()
        if selected:
            self.customer_dialog(int(selected[0]))
        else:
            messagebox.showinfo("Firma seçin", "Düzenlemek için listeden bir firma seçin.", parent=self)

    def _delete_selected_customer(self, tree: ttk.Treeview) -> None:
        selected = tree.selection()
        if not selected:
            messagebox.showinfo("Firma seçin", "Silmek için listeden bir firma seçin.", parent=self)
            return
        if not messagebox.askyesno("Firma kaydını sil", "Seçilen firma kaydını silmek istiyor musunuz?", parent=self):
            return
        try:
            self.store.delete_customer(int(selected[0]))
            self.show_page("Firmalar")
        except Exception as exc:
            messagebox.showerror("Silinemedi", str(exc), parent=self)

    def customer_detail(self, customer_id: int) -> None:
        customer = self.store.customer(customer_id)
        if not customer:
            return
        win = tk.Toplevel(self)
        win.title(f"Firma Ekstresi · {customer['name']}")
        win.geometry("1100x700")
        win.transient(self)
        win.configure(bg=BG)
        top = tk.Frame(win, bg=INK)
        top.pack(fill="x")
        left = tk.Frame(top, bg=INK)
        left.pack(side="left", padx=22, pady=16)
        tk.Label(left, text=customer["name"], bg=INK, fg=WHITE,
                 font=("Segoe UI Semibold", 17)).pack(anchor="w")
        tk.Label(left, text=f"Firma kodu {customer['code']}  ·  {customer['status']}",
                 bg=INK, fg="#B9CBD4", font=("Segoe UI", 9)).pack(anchor="w", pady=(3,0))
        tk.Button(top, text="Düzenle", command=lambda: (win.destroy(), self.customer_dialog(customer_id)),
                  bg="#254454", fg=WHITE, relief="flat", padx=12, pady=8).pack(side="right", padx=20, pady=20)
        content = tk.Frame(win, bg=BG)
        content.pack(fill="both", expand=True, padx=18, pady=18)
        totals = self.store.totals(customer_id)
        cards = tk.Frame(content, bg=BG)
        cards.pack(fill="x", pady=(0,14))
        for i, item in enumerate((("İş / Borç Ödeme",money(totals["debit_cents"]),TEAL),
                                  ("Tahsilat / Borç Alma",money(totals["credit_cents"]),"#567CDB"),
                                  ("Kalan Alacak",money(totals["balance_cents"]),GREEN if totals["balance_cents"] >= 0 else RED))):
            c = self._card(cards, item[0], item[1], customer["phone"] or customer["mobile"] or " ", item[2])
            c.pack(side="left", fill="x", expand=True, padx=(0 if i==0 else 10,0))
        actions = tk.Frame(content, bg=BG)
        actions.pack(fill="x", pady=(0,10))
        tk.Button(actions, text="+ Hareket Ekle", command=lambda: self.movement_dialog(customer_id=customer_id),
                  bg=TEAL, fg=WHITE, relief="flat", padx=14, pady=8).pack(side="left")
        tk.Button(actions, text="Ekstre CSV Aktar", command=lambda: self.export_customer(customer_id),
                  bg=INK, fg=WHITE, relief="flat", padx=14, pady=8).pack(side="left", padx=8)
        panel = tk.Frame(content, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        panel.pack(fill="both", expand=True)
        table_frame = tk.Frame(panel, bg=WHITE)
        table_frame.pack(fill="both", expand=True, padx=10, pady=10)
        tree = self._tree(table_frame, [("date","Tarih",100,"center"),("time","Saat",80,"center"),
                                        ("kind","İşlem",150,"w"),("description","Açıklama",420,"w"),
                                        ("debit","İş / Borç Ödeme",145,"e"),("credit","Tahsilat / Borç Alma",160,"e")])
        rows = self.store.movements(customer_id=customer_id)
        for m in rows:
            tree.insert("", "end", iid=str(m["id"]), values=(self._date_display(m["movement_date"]),
                m["movement_time"],m["kind"],m["description"],
                money(m["debit_cents"]) if m["debit_cents"] else "",
                money(m["credit_cents"]) if m["credit_cents"] else ""),
                tags=("positive" if m["debit_cents"] else "negative",))
        tree.bind("<Double-1>", lambda _e: self._edit_selected_movement(tree, refresh_window=win, customer_id=customer_id))

    def _edit_selected_movement(self, tree: ttk.Treeview, refresh_window: tk.Toplevel | None = None,
                                customer_id: int | None = None) -> None:
        selected = tree.selection()
        if selected:
            if refresh_window:
                refresh_window.destroy()
            self.movement_dialog(int(selected[0]), customer_id)
        else:
            messagebox.showinfo("Hareket seçin", "Düzenlemek için listeden bir hareket seçin.", parent=self)

    def _delete_selected_movement(self, tree: ttk.Treeview) -> None:
        selected = tree.selection()
        if not selected:
            messagebox.showinfo("Hareket seçin", "Silmek için listeden bir hareket seçin.", parent=self)
            return
        if messagebox.askyesno("Hareketi sil", "Seçilen hareketi kalıcı olarak silmek istiyor musunuz?", parent=self):
            self.store.delete_movement(int(selected[0]))
            self.show_page("Hareketler")

    def _date_iso(self, value: str) -> str:
        value = value.strip()
        if not value:
            return ""
        for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(value, fmt).date().isoformat()
            except ValueError:
                pass
        return ""

    def _date_display(self, value: str | None) -> str:
        if not value:
            return "—"
        try:
            return datetime.strptime(value[:10], "%Y-%m-%d").strftime("%d.%m.%Y")
        except ValueError:
            return str(value)

    def _month_display(self, value: str) -> str:
        names = ("Ocak","Şubat","Mart","Nisan","Mayıs","Haziran",
                 "Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık")
        try:
            year, month = value.split("-")
            return f"{names[int(month)-1]} {year}"
        except (ValueError, IndexError):
            return value

    def _money_input(self, cents: int | None) -> str:
        raw = f"{int(cents or 0)/100:,.2f}"
        return raw.replace(",", "X").replace(".", ",").replace("X", ".")

    def _export_tree_movements(self, tree: ttk.Treeview) -> None:
        rows = [self.store.movement(int(iid)) for iid in tree.get_children()]
        rows = [row for row in rows if row]
        self._write_csv(rows, "cari_hareketleri.csv")

    def export_customer(self, customer_id: int) -> None:
        self._write_csv(self.store.movements(customer_id=customer_id), "cari_ekstresi.csv")

    def export_report(self) -> None:
        if not hasattr(self, "report_year"):
            return
        year = int(self.report_year.get())
        rows = self.store.monthly_summary(year)
        self._write_csv(rows, f"cari_raporu_{year}.csv")

    def _write_csv(self, rows: list[dict] | None, default_name: str) -> None:
        if not rows:
            messagebox.showinfo("Dışa aktar", "Aktarılacak kayıt bulunamadı.", parent=self)
            return
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv",
                    initialfile=default_name, filetypes=[("CSV dosyası","*.csv")])
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()), extrasaction="ignore", delimiter=";")
            writer.writeheader()
            writer.writerows(rows)
        messagebox.showinfo("Dışa aktarıldı", f"Dosya kaydedildi:\n{path}", parent=self)

    def backup_db(self) -> None:
        BACKUP_DIR.mkdir(exist_ok=True)
        default = f"CariDefter_{datetime.now():%Y-%m-%d_%H-%M-%S}.sqlite3"
        path = filedialog.asksaveasfilename(parent=self, initialdir=BACKUP_DIR,
                    initialfile=default, defaultextension=".sqlite3",
                    filetypes=[("CariDefter yedeği","*.sqlite3")])
        if path:
            try:
                self.store.backup(Path(path))
                messagebox.showinfo("Yedek alındı", f"Yedek kaydedildi:\n{path}", parent=self)
            except Exception as exc:
                messagebox.showerror("Yedek alınamadı", str(exc), parent=self)

    def restore_db(self) -> None:
        path = filedialog.askopenfilename(parent=self, filetypes=[("CariDefter yedeği","*.sqlite3")])
        if not path:
            return
        if not messagebox.askyesno("Yedeği geri yükle",
                "Mevcut CariDefter verileri seçilen yedekle değiştirilecek. Devam edilsin?", parent=self):
            return
        try:
            safety = BACKUP_DIR / f"geri_yukleme_oncesi_{datetime.now():%Y-%m-%d_%H-%M-%S}.sqlite3"
            self.store.backup(safety)
            self.store.restore(Path(path))
            messagebox.showinfo("Geri yüklendi", "Yedek geri yüklendi.", parent=self)
            self.show_page("Genel Bakış")
        except Exception as exc:
            messagebox.showerror("Geri yüklenemedi", str(exc), parent=self)

    def company_dialog(self) -> None:
        company = self.store.company()
        win = tk.Toplevel(self)
        win.title("Firma Bilgileri")
        win.geometry("620x560")
        win.transient(self)
        win.grab_set()
        win.configure(bg=BG)
        tk.Label(win, text="Firma Bilgileri", bg=INK, fg=WHITE,
                 font=("Segoe UI Semibold", 15), anchor="w", padx=22, pady=16).pack(fill="x")
        form = tk.Frame(win, bg=WHITE, padx=22, pady=18)
        form.pack(fill="both", expand=True, padx=18, pady=18)
        fields = [("Firma Ünvanı","name"),("Dönem","period"),("Telefon","phone"),("Faks","fax"),
                  ("Adres","address"),("İl","province"),("İlçe","district"),
                  ("Vergi Dairesi","tax_office"),("Vergi No","tax_number"),("Para Birimi","currency")]
        entries = {}
        for row, (label,key) in enumerate(fields):
            tk.Label(form,text=label,bg=WHITE,fg=SLATE,font=("Segoe UI",9)).grid(row=row,column=0,sticky="w",pady=6)
            w=ttk.Entry(form)
            w.insert(0,str(company.get(key,"") or ""))
            w.grid(row=row,column=1,sticky="ew",pady=6,padx=(18,0),ipady=3)
            entries[key]=w
        form.grid_columnconfigure(1,weight=1)
        def save() -> None:
            values={k:w.get().strip() for k,w in entries.items()}
            if not values["name"]:
                messagebox.showwarning("Eksik bilgi","Firma ünvanı boş bırakılamaz.",parent=win); return
            self.store.save_company(values)
            win.destroy()
            self.show_page(self.current_page)
            self.title(f"CariDefter  •  {values['name']}")
        buttons=tk.Frame(win,bg=BG)
        buttons.pack(fill="x",padx=18,pady=(0,16))
        tk.Button(buttons,text="Vazgeç",command=win.destroy,bg="#DDE5E9",fg=INK,relief="flat",padx=16,pady=9).pack(side="right",padx=(8,0))
        tk.Button(buttons,text="Kaydet",command=save,bg=TEAL,fg=WHITE,relief="flat",padx=18,pady=9).pack(side="right")

    def settings_dialog(self) -> None:
        win=tk.Toplevel(self); win.title("Genel Ayarlar"); win.geometry("540x360")
        win.transient(self); win.grab_set(); win.configure(bg=BG)
        tk.Label(win,text="Genel Ayarlar",bg=INK,fg=WHITE,font=("Segoe UI Semibold",15),
                 anchor="w",padx=22,pady=16).pack(fill="x")
        body=tk.Frame(win,bg=WHITE,padx=22,pady=18)
        body.pack(fill="both",expand=True,padx=18,pady=18)
        current=self.store.preference("autocomplete","1")
        enabled=tk.BooleanVar(value=current!="0")
        tk.Checkbutton(body,text="Açıklamalarda otomatik tamamlama kullan",
                       variable=enabled,bg=WHITE,fg=INK,activebackground=WHITE,
                       font=("Segoe UI",10)).pack(anchor="w",pady=8)
        tk.Label(body,text="Varsayılan para birimi ve firma bilgileri, Firma Bilgileri bölümünden düzenlenir.",
                 bg=WHITE,fg=SLATE,wraplength=450,justify="left",font=("Segoe UI",9)).pack(anchor="w",pady=(12,0))
        tk.Label(body,text="Eski programın sorgu, arama ve hesap filtresi tercihleri içe aktarıldı. "
                 "Menülerin kendisi veritabanında tutulmadığı için bu ekranda güvenli varsayılanlar kullanılır.",
                 bg=WHITE,fg=SLATE,wraplength=450,justify="left",font=("Segoe UI",9)).pack(anchor="w",pady=(14,0))
        def save() -> None:
            self.store.set_preference("autocomplete","1" if enabled.get() else "0")
            win.destroy()
        tk.Button(win,text="Kaydet",command=save,bg=TEAL,fg=WHITE,relief="flat",
                  padx=18,pady=9).pack(anchor="e",padx=18,pady=(0,16))

    def description_dialog(self) -> None:
        win=tk.Toplevel(self); win.title("Açıklama Listesi"); win.geometry("520x580")
        win.transient(self); win.grab_set(); win.configure(bg=BG)
        tk.Label(win,text="Sık Kullanılan Açıklamalar",bg=INK,fg=WHITE,
                 font=("Segoe UI Semibold",15),anchor="w",padx=22,pady=16).pack(fill="x")
        body=tk.Frame(win,bg=WHITE); body.pack(fill="both",expand=True,padx=18,pady=18)
        listbox=tk.Listbox(body,font=("Segoe UI",10),relief="flat",highlightthickness=0,
                           selectbackground="#D9F1ED",selectforeground=INK)
        listbox.pack(fill="both",expand=True,padx=12,pady=12)
        for text in self.store.descriptions():
            listbox.insert("end",text)
        tk.Label(body,text="Eski veritabanındaki açıklama tamamlama listesi içe aktarıldı.",
                 bg=WHITE,fg=SLATE,font=("Segoe UI",9)).pack(anchor="w",padx=12,pady=(0,12))

    def carryforward_preview(self) -> None:
        win=tk.Toplevel(self); win.title("Yıl Sonu Devir Listesi"); win.geometry("760x560")
        win.transient(self); win.configure(bg=BG)
        tk.Label(win,text="Yıl Sonu Devir Önizlemesi",bg=INK,fg=WHITE,
                 font=("Segoe UI Semibold",15),anchor="w",padx=22,pady=16).pack(fill="x")
        tk.Label(win,text="Bu ekran mevcut bakiyeleri listeler. Eski programın devir işlemi dönemi "
                 "nasıl kapattığını açıklayan bir veri veya kural kaydı içermediğinden, burada "
                 "muhasebe kayıtlarına otomatik hareket eklenmez.",
                 bg=BG,fg=SLATE,wraplength=700,justify="left",font=("Segoe UI",9)).pack(anchor="w",padx=22,pady=14)
        panel=tk.Frame(win,bg=WHITE); panel.pack(fill="both",expand=True,padx=18,pady=(0,18))
        tf=tk.Frame(panel,bg=WHITE); tf.pack(fill="both",expand=True,padx=10,pady=10)
        tree=self._tree(tf,[("code","Cari Kod",100,"w"),("name","Firma Ünvanı",300,"w"),
                            ("balance","Devir Bakiyesi",160,"e")])
        rows=[c for c in self.store.customers(status="Tümü") if c["balance_cents"]]
        for c in rows:
            tree.insert("","end",values=(c["code"],c["name"],money(c["balance_cents"])))
        tk.Button(win,text="Kapat",command=win.destroy,bg=TEAL,fg=WHITE,relief="flat",
                  padx=18,pady=9).pack(anchor="e",padx=18,pady=(0,16))

    def about(self) -> None:
        messagebox.showinfo("CariDefter hakkında",
            "CariDefter\nYerel çalışan cari hesap ve veresiye takibi.\n\n"
            "Veriler bu klasördeki CariDefter.sqlite3 dosyasında tutulur.\n"
            "Eski Veresiye dosyaları ilk çalıştırmada salt okunur biçimde içe aktarılır.",
            parent=self)


if __name__ == "__main__":
    CariDefterApp().mainloop()
